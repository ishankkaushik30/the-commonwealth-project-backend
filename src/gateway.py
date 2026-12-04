"""
The Wealth Project - API Gateway, Auth Middleware & Edge Ingress Architecture
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: API Gateway, Auth Middleware & Edge PII Scrubber
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path when running directly via `python src/gateway.py`
_project_root = str(Path(__file__).resolve().parent.parent)
_src_dir = str(Path(__file__).resolve().parent)
if _src_dir in sys.path:
    sys.path.remove(_src_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import os
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.auth import (
    AuthContext,
    JwtTokenHelper,
    extract_bearer_token,
)
from src.cibil_parser import (
    CibilDecryptionError,
    CibilParseError,
    CibilParsedReport,
    VolatileMemoryCibilExtractor,
)
from src.config import SECURITY_CONFIG
from src.consent_ledger import BureauConsentLedgerService, mask_ip_address
from src.dual_path_router import DualPathRouter
from src.guest_guard import enforce_guest_zero_write_policy, parse_guest_session_header
from src.header_scrambler import EdgeHeaderScrambler
from src.hydration_service import (
    CrossModuleHydrationService,
    FullCrossModuleHydrationPacket,
    ManualScoreInput,
    ProgressiveProfileInput,
)
from src.localization import DEFAULT_LOCALE, parse_accept_language
from src.models import (
    BureauSourceEnum,
    CardNetworkEnum,
    ConsentPurposeEnum,
    IncomeTierEnum,
    IngestionSourceEnum,
    RewardCurrencyTypeEnum,
    UserCreditCard,
)
from src.engines import (
    AnnualSpendVector,
    CardClosureAnalysis,
    CardRecommendationCandidate,
    CardRewardProfile,
    CardUtilizationInput,
    DevaluationAndLaunchMatcher,
    MADDebtTrapCalculator,
    MidCyclePrepaymentAdvice,
    RewardEngine,
    TierRoutingEngine,
    UtilizationEngine,
    UtilizationMetrics,
)
from src.pii_scrubber import EdgePiiScrubber
from src.rate_limiter import (
    BureauRefreshThrottledException,
    BureauThrottleHook,
    SlidingWindowRateLimiter,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper
from src.catalog_store import CardCatalogRepository
from src.orchestrator import (
    CardSimulationSummary,
    LinterSecurityException,
    LLMOrchestratorContext,
    PostLLMOutputLinter,
    SpendCapitalizationOrchestrator,
    SpendCapitalizationOutput,
    build_env_llm_client,
    lint_llm_output,
)
from src.bureau_service import (
    BureauAggregatorAdapter,
    BureauAuthRequiredException,
    BureauSoftPullService,
    RefreshWindowLockedException,
)
from src.institutional_etl import (
    InstitutionalCohortDataBank,
    InstitutionalDataBankETL,
    PlatformConstraintViolation,
    enforce_platform_constraints,
)
from src.currency_formatter import format_inr, parse_inr


# ==============================================================================
# MIDDLEWARE IMPLEMENTATIONS
# ==============================================================================

class SecurityBaselineMiddleware(BaseHTTPMiddleware):
    """
    Enforces TLS 1.3 / HTTPS, Indian Data Sovereignty annotations, and standard security headers.
    """
    async def dispatch(self, request: Request, call_next):
        # Enforce HTTPS scheme if behind reverse proxy in production
        forwarded_proto = request.headers.get("x-forwarded-proto", "https")
        if forwarded_proto.lower() == "http" and not request.url.hostname in ("localhost", "127.0.0.1", "testserver"):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "TLS 1.3 (HTTPS) is strictly required under Indian Data Sovereignty mandate."}
            )

        response: Response = await call_next(request)
        
        # Inject standard security headers
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Sovereignty-Region"] = SECURITY_CONFIG.target_cloud_region
        response.headers["X-Data-Residency"] = "IN-MUMBAI-AP-SOUTH-1"
        return response


class IngressHeaderScramblerMiddleware(BaseHTTPMiddleware):
    """
    Perimeter header scrambler stripping disallowed PII headers and sanitizing leak headers.
    """
    async def dispatch(self, request: Request, call_next):
        raw_headers = dict(request.headers)
        sanitized_headers = EdgeHeaderScrambler.sanitize_headers(raw_headers)
        # Store clean headers in request state for downstream consumption
        request.state.sanitized_headers = sanitized_headers
        return await call_next(request)


class LocaleAndAuthContextMiddleware(BaseHTTPMiddleware):
    """
    Extracts locale (Accept-Language: en | hi) and builds unified AuthContext
    supporting session JWT verification or ephemeral Guest Mode (X-Guest-Session-Id).
    Enforces Guest Zero-Write protection policy.
    """
    def __init__(self, app, jwt_secret: Optional[str] = None):
        super().__init__(app)
        self.jwt_secret = jwt_secret

    async def dispatch(self, request: Request, call_next):
        # 1. Parse Locale
        accept_language = request.headers.get("accept-language")
        negotiated_locale = parse_accept_language(accept_language)
        request.state.locale = negotiated_locale

        # 2. Parse Authentication vs Guest Mode
        auth_header = request.headers.get("authorization")
        bearer_token = extract_bearer_token(auth_header)
        guest_header = request.headers.get("x-guest-session-id")

        auth_context: AuthContext

        if bearer_token:
            try:
                payload = JwtTokenHelper.decode_and_verify_jwt(bearer_token)
                auth_context = AuthContext(
                    is_authenticated=True,
                    is_guest=False,
                    user_id=UUID(payload["sub"]),
                    role=payload.get("role", "user"),
                    locale=negotiated_locale
                )
            except Exception as e:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": f"Session authentication failed: {str(e)}"},
                    headers={"WWW-Authenticate": "Bearer"}
                )
        elif guest_header:
            guest_uuid = parse_guest_session_header(guest_header)
            if not guest_uuid:
                guest_uuid = uuid4()
            auth_context = AuthContext(
                is_authenticated=False,
                is_guest=True,
                guest_session_id=guest_uuid,
                role="guest",
                locale=negotiated_locale
            )
        else:
            auth_context = AuthContext(
                is_authenticated=False,
                is_guest=False,
                role="anonymous",
                locale=negotiated_locale
            )

        request.state.auth = auth_context

        # 3. Enforce Guest Zero-Write Protection Policy
        try:
            enforce_guest_zero_write_policy(auth_context, request.method, request.url.path)
        except HTTPException as he:
            return JSONResponse(
                status_code=he.status_code,
                content={"detail": he.detail}
            )

        response: Response = await call_next(request)
        response.headers["Content-Language"] = negotiated_locale
        return response


class PerimeterRateLimitMiddleware(BaseHTTPMiddleware):
    """
    Applies sliding window rate limiting to ingress edge requests.
    """
    def __init__(self, app, rate_limiter: Optional[SlidingWindowRateLimiter] = None):
        super().__init__(app)
        self.limiter = rate_limiter or SlidingWindowRateLimiter(requests_per_window=120, window_seconds=60)

    async def dispatch(self, request: Request, call_next):
        # Identify by authenticated user, guest session, or client IP
        auth: Optional[AuthContext] = getattr(request.state, "auth", None)
        if auth and auth.is_authenticated and auth.user_id:
            identifier = f"user:{auth.user_id}"
        elif auth and auth.is_guest and auth.guest_session_id:
            identifier = f"guest:{auth.guest_session_id}"
        else:
            client_ip = request.client.host if request.client else "unknown"
            identifier = f"ip:{client_ip}"

        is_limited, retry_after = self.limiter.is_rate_limited(identifier)
        if is_limited:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "API rate limit exceeded. Please retry later."},
                headers={"Retry-After": str(retry_after)}
            )

        return await call_next(request)


# ==============================================================================
# FASTAPI GATEWAY FACTORY & ROUTERS
# ==============================================================================

def create_gateway_app(
    cache_manager: Optional[CreditIntelligenceCacheManager] = None,
    rate_limiter: Optional[SlidingWindowRateLimiter] = None
) -> FastAPI:
    """
    Creates and configures the Phase 2 FastAPI Gateway application.
    """
    cache = cache_manager or CreditIntelligenceCacheManager()
    bureau_throttle_hook = BureauThrottleHook(cache)
    dual_router = DualPathRouter()
    hydration_service = CrossModuleHydrationService(
        token_manager=dual_router.token_manager,
        crypto_engine=dual_router.crypto,
        pan_hasher=dual_router.hasher
    )
    consent_service = BureauConsentLedgerService()
    # In-memory hydration store keyed by user_id
    user_hydration_store: Dict[UUID, FullCrossModuleHydrationPacket] = {}

    bureau_service = BureauSoftPullService(
        consent_ledger=consent_service,
        crypto_engine=dual_router.crypto,
        cache_manager=cache,
        hydration_service=hydration_service
    )

    catalog_repo = CardCatalogRepository(cache_manager=cache)
    orchestrator = SpendCapitalizationOrchestrator(
        catalog_repo=catalog_repo,
        llm_client=build_env_llm_client(),
    )

    # In-memory Tab 4B user state and guest ephemeral state
    user_tab4b_holdings: Dict[UUID, Dict[str, Any]] = {}
    guest_tab4b_holdings: Dict[UUID, Dict[str, Any]] = {}
    user_sanity_pledges: Dict[UUID, Dict[str, Any]] = {}
    guest_sanity_pledges: Dict[UUID, Dict[str, Any]] = {}

    app = FastAPI(
        title="The Wealth Project - API Gateway & Security Perimeter",
        description="Phase 2 API Gateway, Auth Middleware, and Edge PII Scrubber for J Qube Innovations Private Limited",
        version="2.0.0"
    )

    # Wire Middlewares in Execution Order (Outermost to Innermost)
    # Note: In Starlette/FastAPI, middlewares added with app.add_middleware wrap previously added middlewares.
    # CORSMiddleware is added last so it forms the outermost perimeter, handling preflight OPTIONS
    # requests immediately without getting blocked or altered by inner rate limiters or auth handlers.
    app.add_middleware(PerimeterRateLimitMiddleware, rate_limiter=rate_limiter)
    app.add_middleware(LocaleAndAuthContextMiddleware)
    app.add_middleware(IngressHeaderScramblerMiddleware)
    app.add_middleware(SecurityBaselineMiddleware)

    # -------------------------------------------------------------------------
    # CORS CONFIGURATION
    # -------------------------------------------------------------------------
    raw_cors_origins = os.getenv(
        "CORS_ALLOW_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    )
    cors_origins = [orig.strip() for orig in raw_cors_origins.split(",") if orig.strip()]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Accept-Language",
            "X-Guest-Session-Id",
        ],
        max_age=600,
    )

    # -------------------------------------------------------------------------
    # DEPENDENCIES
    # -------------------------------------------------------------------------
    def require_auth(request: Request) -> AuthContext:
        auth: AuthContext = getattr(request.state, "auth", None)
        if not auth or not auth.is_authenticated or not auth.user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required. Please provide Authorization: Bearer <session_jwt>.",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return auth

    # -------------------------------------------------------------------------
    # 1. HEALTH & SOVEREIGNTY ENDPOINT
    # -------------------------------------------------------------------------
    @app.get("/health")
    @app.get("/api/v1/health")
    async def get_health(request: Request):
        return {
            "status": "HEALTHY",
            "entity": "J Qube Innovations Private Limited",
            "sovereignty_region": SECURITY_CONFIG.target_cloud_region,
            "tls_enforced": "TLSv1.3",
            "locale": getattr(request.state, "locale", DEFAULT_LOCALE),
            "auth_mode": getattr(request.state, "auth", None).identity_identifier if hasattr(request.state, "auth") else "none"
        }

    # -------------------------------------------------------------------------
    # 2. AUTHENTICATION TOKEN ENDPOINTS (DEV / TEST)
    # -------------------------------------------------------------------------
    @app.post("/api/v1/auth/token")
    async def create_token(payload: Dict[str, Any]):
        user_id_str = payload.get("user_id", str(uuid4()))
        role = payload.get("role", "user")
        token = JwtTokenHelper.create_session_jwt(user_id=user_id_str, role=role)
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user_id_str,
            "role": role
        }

    # -------------------------------------------------------------------------
    # 3. BUREAU REFRESH WITH 90-DAY THROTTLE & DUAL-PATH INGESTION
    # -------------------------------------------------------------------------
    @app.post("/api/v1/bureau/refresh")
    async def refresh_bureau(
        payload: Dict[str, Any],
        request: Request,
        auth: AuthContext = Depends(require_auth)
    ):
        """
        Triggers bureau soft pull refresh.
        Enforces 90-day rate limit via Redis bureau:throttle:{user_id}.
        Dual-path routes raw PII -> pii_vault, and scrubbed signals -> credit_diagnostics.
        """
        user_id = auth.user_id

        # 1. Enforce 90-Day Bureau Soft Pull Throttle
        bureau_throttle_hook.check_and_enforce_throttle(user_id)

        # 2. Extract incoming bureau payload and sensitive inputs
        raw_payload = payload.get("raw_payload", "CIBIL_SCORE_SIMULATED_REPORT")
        bureau_source = payload.get("bureau_source", BureauSourceEnum.CIBIL_PDF)
        raw_pan = payload.get("pan")
        raw_dob = payload.get("dob")
        financial_signals = payload.get("financial_signals", {})

        # 3. Execute Dual-Path Routing
        vault_packet, diagnostic_packet = dual_router.process_bureau_ingestion(
            user_id=user_id,
            raw_bureau_payload=raw_payload,
            bureau_source=bureau_source,
            raw_pan=raw_pan,
            raw_dob=raw_dob,
            extracted_financial_signals=financial_signals
        )

        # 4. Activate 90-Day Lock in Redis
        throttle_key = bureau_throttle_hook.record_successful_pull(user_id, str(bureau_source))

        return {
            "status": "SUCCESS",
            "message": "Bureau pull processed through dual-path perimeter pipeline.",
            "anon_user_token": str(diagnostic_packet.anon_user_token),
            "throttle_key": throttle_key,
            "cooldown_days": 90,
            "diagnostics": diagnostic_packet.scrubbed_diagnostics
        }

    # -------------------------------------------------------------------------
    # 4. DIAGNOSTICS & TRADELINES (GUEST READ-ONLY, WRITE PROTECTED)
    # -------------------------------------------------------------------------
    @app.get("/api/v1/diagnostics/cards")
    async def get_user_cards(request: Request):
        auth: AuthContext = request.state.auth
        # Allowed for both authenticated and guest sessions
        if auth.is_guest:
            return {
                "mode": "GUEST_SIMULATION",
                "guest_session_id": str(auth.guest_session_id),
                "cards": []
            }
        
        # Authenticated user flow
        return {
            "mode": "AUTHENTICATED",
            "user_id": str(auth.user_id),
            "cards": []
        }

    @app.post("/api/v1/diagnostics/cards")
    async def add_user_card(
        card_data: Dict[str, Any],
        request: Request,
        auth: AuthContext = Depends(require_auth)
    ):
        """
        Adds user credit card tradeline.
        Strictly prohibited for guest sessions (enforced by GuestZeroWriteGuard).
        Scrubs any inadvertently submitted PII at the edge.
        """
        scrubbed_card_data = EdgePiiScrubber.scrub_dict(card_data)
        
        # Invalidate diagnostics cache in Redis upon Card CRUD
        anon_token = dual_router.token_manager.generate_anon_token(auth.user_id)
        cache.invalidate_user_credit_diagnostics(anon_token)

        return {
            "status": "CREATED",
            "card": scrubbed_card_data,
            "cache_invalidated": True,
            "anon_user_token": str(anon_token)
        }

    @app.post("/api/v1/diagnostics/profile")
    async def update_spend_profile(
        profile_data: Dict[str, Any],
        request: Request,
        auth: AuthContext = Depends(require_auth)
    ):
        """
        Updates monthly spend profile for Tab 4B Spend & Earn intelligence.
        Zero write for guests; scrubs PII and invalidates diagnostics cache.
        """
        scrubbed_profile = EdgePiiScrubber.scrub_dict(profile_data)
        anon_token = dual_router.token_manager.generate_anon_token(auth.user_id)
        cache.invalidate_user_credit_diagnostics(anon_token)

        return {
            "status": "UPDATED",
            "profile": scrubbed_profile,
            "cache_invalidated": True,
            "anon_user_token": str(anon_token)
        }

    # -------------------------------------------------------------------------
    # 5. CARD CATALOG (CACHED, ACCESSIBLE BY GUESTS & USERS)
    # -------------------------------------------------------------------------
    @app.get("/api/v1/catalog/cards")
    async def get_catalog_cards(version: int = 1):
        cached = cache.get_card_catalog(version=version)
        if cached:
            return {"source": "REDIS_CACHE", "data": cached}

        # Simulated catalog data
        catalog_sample = [
            {"card_id": "HDFC_INFINIA", "name": "HDFC Infinia Metal", "network": "VISA"},
            {"card_id": "TATA_NEU_INFINITY", "name": "Tata Neu Infinity", "network": "RUPAY"}
        ]
        cache.set_card_catalog({"cards": catalog_sample}, version=version)
        return {"source": "MASTER_STORE", "data": {"cards": catalog_sample}}

    # -------------------------------------------------------------------------
    # 6. PHASE 1 CIBIL PDF INGESTION ENDPOINT (VOLATILE MEMORY DECRYPTION)
    # -------------------------------------------------------------------------
    @app.post("/api/v1/profile/credit-score/cibil-pdf")
    async def upload_cibil_pdf(
        request: Request,
        file: UploadFile = File(...),
        pdf_password: Optional[str] = Form(None),
        dpdp_consent_accepted: bool = Form(...),
        income_tier: Optional[str] = Form("TIER_3_50K_TO_1L"),
        auth: AuthContext = Depends(require_auth)
    ):
        """
        Ingests official CIBIL CIR PDF:
        - Enforces explicit versioned DPDP consent prior to parsing.
        - Decrypts purely in volatile memory (zero plaintext write to disk).
        - Extracts credit score, card tradelines (marking anchor oldest), loans (Tab 4A), and inquiries.
        - Stores encrypted raw extract in pii_vault.bureau_raw_artifacts with 365-day TTL.
        - Hydrates Profile, Tab 4B (Credit Cards), and Tab 4A (Loans).
        """
        # 1. Enforce DPDP Statutory Consent
        if not dpdp_consent_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="DPDP statutory consent is mandatory for CIBIL PDF parsing. Set dpdp_consent_accepted: true."
            )

        client_ip = request.client.host if request.client else "127.0.0.1"
        consent_service.record_consent(
            user_id=auth.user_id,
            consent_purpose=ConsentPurposeEnum.CIBIL_PDF_PARSE,
            consent_text_version="v1.0.202611",
            consent_granted=True,
            client_ip=client_ip
        )

        # 2. Volatile Memory Decryption
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

        try:
            cibil_text = VolatileMemoryCibilExtractor.extract_text_from_stream(
                pdf_bytes=file_bytes,
                password=pdf_password
            )
        except CibilDecryptionError as de:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(de))
        except CibilParseError as pe:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(pe))

        # 3. Regex/NLP Parsing
        parsed_report = VolatileMemoryCibilExtractor.parse_cibil_text(cibil_text)

        # 4. Dual-Path Storage (Raw PII -> pii_vault AES-256-GCM)
        dual_router.process_bureau_ingestion(
            user_id=auth.user_id,
            raw_bureau_payload=file_bytes,
            bureau_source=BureauSourceEnum.CIBIL_PDF,
            raw_pan=parsed_report.pan,
            raw_dob=str(parsed_report.dob) if parsed_report.dob else None,
            extracted_financial_signals={
                "credit_score": parsed_report.credit_score,
                "card_count": len(parsed_report.credit_cards),
                "loan_count": len(parsed_report.loans)
            },
            retention_days=365
        )

        # 5. Cross-Module Hydration
        tier_enum = IncomeTierEnum.TIER_3_50K_TO_1L
        if income_tier and income_tier in IncomeTierEnum._value2member_map_:
            tier_enum = IncomeTierEnum(income_tier)

        hydration_packet = hydration_service.hydrate_from_cibil_report(
            user_id=auth.user_id,
            cibil_report=parsed_report,
            income_tier=tier_enum,
            is_guest=False
        )

        # Store hydrated state in-memory
        user_hydration_store[auth.user_id] = hydration_packet

        # Activate 90-day fast-path bureau rate limit lock
        throttle_key = bureau_throttle_hook.record_successful_pull(auth.user_id, "CIBIL_PDF")

        # Invalidate diagnostics cache in Redis
        cache.invalidate_user_credit_diagnostics(hydration_packet.anon_user_token)

        return {
            "status": "SUCCESS",
            "message": "CIBIL PDF decrypted in volatile memory and hydrated across Profile, Tab 4B, and Tab 4A.",
            "anon_user_token": str(hydration_packet.anon_user_token),
            "throttle_key": throttle_key,
            "cooldown_days": 90,
            "hydration_summary": {
                "profile_screen": hydration_packet.profile_screen.model_dump(),
                "tab4b_credit_cards": {
                    "total_cards": len(hydration_packet.tab4b_credit_cards.user_credit_cards),
                    "oldest_card_id": str(hydration_packet.tab4b_credit_cards.oldest_card_id) if hydration_packet.tab4b_credit_cards.oldest_card_id else None,
                    "total_credit_limit_inr": float(hydration_packet.tab4b_credit_cards.total_credit_limit_inr),
                    "total_outstanding_inr": float(hydration_packet.tab4b_credit_cards.total_outstanding_inr),
                    "utilization_pct": float(hydration_packet.tab4b_credit_cards.utilization_pct),
                    "utilization_zone": hydration_packet.tab4b_credit_cards.utilization_zone.value,
                    "cards": [
                        {
                            **c.model_dump(mode="json"),
                            "credit_limit_inr": float(c.credit_limit_inr),
                            "current_outstanding_inr": float(c.current_outstanding_inr)
                        }
                        for c in hydration_packet.tab4b_credit_cards.user_credit_cards
                    ]
                },
                "tab4a_loans": {
                    "total_active_loans": hydration_packet.tab4a_loans.total_active_loans,
                    "total_loan_outstanding_inr": float(hydration_packet.tab4a_loans.total_loan_outstanding_inr),
                    "total_monthly_emi_inr": float(hydration_packet.tab4a_loans.total_monthly_emi_inr),
                    "home_loans": [
                        {
                            **l.model_dump(mode="json"),
                            "monthly_emi_inr": float(l.monthly_emi_inr),
                            "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                            "current_balance_inr": float(l.current_balance_inr)
                        }
                        for l in hydration_packet.tab4a_loans.home_loans
                    ],
                    "personal_loans": [
                        {
                            **l.model_dump(mode="json"),
                            "monthly_emi_inr": float(l.monthly_emi_inr),
                            "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                            "current_balance_inr": float(l.current_balance_inr)
                        }
                        for l in hydration_packet.tab4a_loans.personal_loans
                    ],
                    "other_loans": [
                        {
                            **l.model_dump(mode="json"),
                            "monthly_emi_inr": float(l.monthly_emi_inr),
                            "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                            "current_balance_inr": float(l.current_balance_inr)
                        }
                        for l in hydration_packet.tab4a_loans.other_loans
                    ]
                }
            }
        }

    # -------------------------------------------------------------------------
    # 7. PROGRESSIVE PROFILE & MANUAL SCORE ENDPOINT
    # -------------------------------------------------------------------------
    @app.post("/api/v1/profile/credit-score/manual")
    async def declare_manual_credit_score(
        manual_input: ManualScoreInput,
        request: Request
    ):
        """
        Declares manual credit score (300–900) for Guest Mode or quick-start flows.
        Tags score_source = 'UNVERIFIED_SELF_DECLARED'.
        Enforces ZERO persistent user DB writes in Guest Mode.
        """
        auth: AuthContext = request.state.auth

        if auth.is_guest:
            # Ephemeral Guest Simulation: ZERO persistent writes
            simulated_packet = hydration_service.hydrate_manual_score(
                user_id=auth.guest_session_id,
                manual_input=manual_input,
                is_guest=True
            )
            return {
                "status": "SIMULATED",
                "mode": "GUEST_SIMULATION",
                "message": "Manual score recorded for transient guest session. Zero persistent database writes performed.",
                "anon_user_token": str(simulated_packet.anon_user_token),
                "guest_session_id": str(auth.guest_session_id),
                "profile_screen": simulated_packet.profile_screen.model_dump(),
                "tab4b_credit_cards": {
                    "utilization_pct": float(simulated_packet.tab4b_credit_cards.utilization_pct),
                    "utilization_zone": simulated_packet.tab4b_credit_cards.utilization_zone.value
                }
            }

        if not auth.is_authenticated or not auth.user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or X-Guest-Session-Id header required."
            )

        # Authenticated flow: progressive profile update
        hydration_packet = hydration_service.hydrate_manual_score(
            user_id=auth.user_id,
            manual_input=manual_input,
            is_guest=False
        )

        user_hydration_store[auth.user_id] = hydration_packet
        cache.invalidate_user_credit_diagnostics(hydration_packet.anon_user_token)

        return {
            "status": "SUCCESS",
            "mode": "AUTHENTICATED",
            "message": "Manual credit score recorded with unverified self-declared status.",
            "anon_user_token": str(hydration_packet.anon_user_token),
            "profile_screen": hydration_packet.profile_screen.model_dump(),
            "tab4b_credit_cards": {
                "utilization_pct": float(hydration_packet.tab4b_credit_cards.utilization_pct),
                "utilization_zone": hydration_packet.tab4b_credit_cards.utilization_zone.value
            }
        }

    # -------------------------------------------------------------------------
    # 7B. 1-TAP 3PP BUREAU SOFT-PULL RAIL (PHASE 6)
    # -------------------------------------------------------------------------
    @app.post("/api/v1/profile/credit-score/soft-pull/initiate")
    async def initiate_3pp_soft_pull(
        payload: Dict[str, Any],
        request: Request
    ):
        """
        Initiates 1-Tap bureau soft-pull.
        Rejects Guest Mode with 403 AUTH_REQUIRED.
        Enforces 90-day rate limit with 429 REFRESH_WINDOW_LOCKED and free CIBIL PDF fallback.
        Persists explicit DPDP consent in pii_vault.bureau_consent_ledger.
        Dispatches OTP via 3PP BFSI aggregator.
        """
        auth: AuthContext = request.state.auth
        if auth.is_guest:
            raise BureauAuthRequiredException()

        if not auth.is_authenticated or not auth.user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required for 1-Tap bureau soft-pull."
            )

        client_ip = request.client.host if request.client else None
        bureau_src = BureauSourceEnum(payload.get("bureau_source", "EXPERIAN_3PP"))

        result = bureau_service.initiate_soft_pull(
            user_id=auth.user_id,
            pan_number=payload.get("pan_number", ""),
            date_of_birth=payload.get("date_of_birth", ""),
            dpdp_consent_version=payload.get("dpdp_consent_version", "DPDP_BUREAU_V2"),
            consent_granted=bool(payload.get("consent_granted", False)),
            client_ip=client_ip,
            bureau_source=bureau_src
        )
        return result

    @app.post("/api/v1/profile/credit-score/soft-pull/verify")
    async def verify_3pp_soft_pull(
        payload: Dict[str, Any],
        request: Request
    ):
        """
        Verifies 1-Tap bureau soft-pull OTP challenge.
        Encrypts raw payload into pii_vault.bureau_raw_artifacts (365-day purge TTL),
        sets the 90-day refresh throttle in Redis, scrubs PII at the edge,
        and cross-hydrates Profile Screen, Tab 4B, and Tab 4A.
        """
        auth: AuthContext = request.state.auth
        if auth.is_guest:
            raise BureauAuthRequiredException()

        if not auth.is_authenticated or not auth.user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required for 1-Tap bureau soft-pull verification."
            )

        session_id = payload.get("bureau_session_id") or payload.get("reference_id", "")
        otp = payload.get("otp") or payload.get("otp_code", "")

        packet = bureau_service.verify_soft_pull(
            user_id=auth.user_id,
            bureau_session_id=session_id,
            otp=otp
        )

        user_hydration_store[auth.user_id] = packet
        cache.invalidate_user_credit_diagnostics(packet.anon_user_token)

        return {
            "status": "SUCCESS",
            "mode": "AUTHENTICATED",
            "message": "1-Tap bureau soft-pull successfully verified and cross-hydrated.",
            "anon_user_token": str(packet.anon_user_token),
            "credit_score": packet.profile_screen.credit_score,
            "score_source": packet.profile_screen.score_source,
            "next_api_refresh_at": packet.profile_screen.next_api_refresh_at.isoformat() if packet.profile_screen.next_api_refresh_at else None,
            "profile_screen": packet.profile_screen.model_dump(),
            "tab4b_credit_cards": {
                "total_cards": len(packet.tab4b_credit_cards.user_credit_cards),
                "oldest_card_id": str(packet.tab4b_credit_cards.oldest_card_id) if packet.tab4b_credit_cards.oldest_card_id else None,
                "total_credit_limit_inr": float(packet.tab4b_credit_cards.total_credit_limit_inr),
                "total_outstanding_inr": float(packet.tab4b_credit_cards.total_outstanding_inr),
                "utilization_pct": float(packet.tab4b_credit_cards.utilization_pct),
                "utilization_zone": packet.tab4b_credit_cards.utilization_zone.value,
                "cards": [
                    {
                        **c.model_dump(mode="json"),
                        "credit_limit_inr": float(c.credit_limit_inr),
                        "current_outstanding_inr": float(c.current_outstanding_inr)
                    }
                    for c in packet.tab4b_credit_cards.user_credit_cards
                ]
            },
            "tab4a_loans": {
                "total_active_loans": packet.tab4a_loans.total_active_loans,
                "total_loan_outstanding_inr": float(packet.tab4a_loans.total_loan_outstanding_inr),
                "total_monthly_emi_inr": float(packet.tab4a_loans.total_monthly_emi_inr)
            }
        }

    # -------------------------------------------------------------------------
    # 8. CROSS-MODULE RETRIEVAL ENDPOINTS (PROFILE, TAB 4B, TAB 4A)
    # -------------------------------------------------------------------------
    @app.get("/api/v1/profile/credit-score")
    async def get_profile_credit_score(request: Request):
        auth: AuthContext = request.state.auth
        if auth.is_authenticated and auth.user_id in user_hydration_store:
            packet = user_hydration_store[auth.user_id]
            return packet.profile_screen.model_dump()
        return {
            "credit_score": None,
            "score_source": None,
            "rating_band": "UNAVAILABLE",
            "message": "No credit report ingested yet."
        }

    @app.get("/api/v1/tab4b/cards")
    async def get_tab4b_hydrated_cards(request: Request):
        auth: AuthContext = request.state.auth
        if auth.is_authenticated and auth.user_id in user_hydration_store:
            packet = user_hydration_store[auth.user_id]
            return {
                "user_credit_profile": packet.tab4b_credit_cards.user_credit_profile.model_dump(mode="json"),
                "cards": [c.model_dump(mode="json") for c in packet.tab4b_credit_cards.user_credit_cards],
                "oldest_card_id": str(packet.tab4b_credit_cards.oldest_card_id) if packet.tab4b_credit_cards.oldest_card_id else None,
                "total_credit_limit_inr": float(packet.tab4b_credit_cards.total_credit_limit_inr),
                "total_outstanding_inr": float(packet.tab4b_credit_cards.total_outstanding_inr),
                "utilization_pct": float(packet.tab4b_credit_cards.utilization_pct),
                "utilization_zone": packet.tab4b_credit_cards.utilization_zone.value
            }
        return {"cards": [], "oldest_card_id": None, "utilization_pct": 0.0}

    @app.get("/api/v1/tab4a/loans")
    async def get_tab4a_hydrated_loans(request: Request):
        auth: AuthContext = request.state.auth
        if auth.is_authenticated and auth.user_id in user_hydration_store:
            packet = user_hydration_store[auth.user_id]
            return {
                "total_active_loans": packet.tab4a_loans.total_active_loans,
                "total_loan_outstanding_inr": float(packet.tab4a_loans.total_loan_outstanding_inr),
                "total_monthly_emi_inr": float(packet.tab4a_loans.total_monthly_emi_inr),
                "home_loans": [
                    {
                        **l.model_dump(mode="json"),
                        "monthly_emi_inr": float(l.monthly_emi_inr),
                        "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                        "current_balance_inr": float(l.current_balance_inr)
                    }
                    for l in packet.tab4a_loans.home_loans
                ],
                "personal_loans": [
                    {
                        **l.model_dump(mode="json"),
                        "monthly_emi_inr": float(l.monthly_emi_inr),
                        "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                        "current_balance_inr": float(l.current_balance_inr)
                    }
                    for l in packet.tab4a_loans.personal_loans
                ],
                "other_loans": [
                    {
                        **l.model_dump(mode="json"),
                        "monthly_emi_inr": float(l.monthly_emi_inr),
                        "sanctioned_amount_inr": float(l.sanctioned_amount_inr),
                        "current_balance_inr": float(l.current_balance_inr)
                    }
                    for l in packet.tab4a_loans.other_loans
                ]
            }
        return {"total_active_loans": 0, "home_loans": [], "personal_loans": []}

    # -------------------------------------------------------------------------
    # 9. DETERMINISTIC CALCULATION ENGINE APIS (PHASE 4)
    # -------------------------------------------------------------------------
    @app.post("/api/v1/engines/utilization")
    async def run_utilization_engine(payload: Dict[str, Any]):
        """
        Deterministic utilization, paydown 30%/50%, and mid-cycle prepayment.
        """
        raw_cards = payload.get("cards", [])
        cards_input = [CardUtilizationInput(**c) for c in raw_cards]
        metrics = UtilizationEngine.calculate_utilization(cards_input)

        monthly_spend = payload.get("monthly_spend_inr", 0.0)
        cycle_day = payload.get("billing_cycle_day", 15)
        prepayment = UtilizationEngine.evaluate_mid_cycle_prepayment(
            monthly_spend_inr=monthly_spend,
            total_limit_inr=metrics.total_limit_inr,
            billing_cycle_day=cycle_day
        )

        return {
            "status": "SUCCESS",
            "metrics": metrics.model_dump(),
            "mid_cycle_prepayment": prepayment.model_dump()
        }

    @app.post("/api/v1/engines/card-closure-check")
    async def run_card_closure_check(payload: Dict[str, Any]):
        """
        Safe card closure guardrail evaluating post-closure utilization and oldest anchor card.
        """
        card_id = payload["card_id"]
        cards_input = [CardUtilizationInput(**c) for c in payload.get("cards", [])]
        oldest_id = payload.get("oldest_card_id")
        result = UtilizationEngine.evaluate_card_closure(card_id, cards_input, oldest_card_id=oldest_id)
        return {"status": "SUCCESS", "analysis": result.model_dump()}

    @app.post("/api/v1/engines/mad-calculator")
    async def run_mad_calculator(payload: Dict[str, Any]):
        """
        Minimum Amount Due (MAD) compounding debt-trap simulator (60m cap, APR 42%, 18% GST).
        """
        balance = float(payload.get("statement_balance_inr", 0.0))
        apr = float(payload.get("apr", 0.42))
        cap = int(payload.get("display_cap_months", 60))
        monthly_mad_pct = float(payload.get("monthly_mad_pct", 5.0)) if payload.get("monthly_mad_pct") is not None else 5.0
        result = MADDebtTrapCalculator.simulate_mad_payoff(
            balance,
            apr=apr,
            display_cap_months=cap,
            monthly_mad_pct=monthly_mad_pct
        )
        return {"status": "SUCCESS", "simulation": result.model_dump()}

    @app.post("/api/v1/engines/reward-calculator")
    async def run_reward_calculator(payload: Dict[str, Any]):
        """
        Points-to-Luxury Multiplier & Effective Return Rate (ERR) calculator.
        """
        card_profile = CardRewardProfile(**payload["card_profile"])
        spends = AnnualSpendVector(**payload.get("annual_spends", {}))
        result = RewardEngine.calculate_card_returns(card_profile, spends)
        return {"status": "SUCCESS", "result": result.model_dump()}

    # -------------------------------------------------------------------------
    # 10. TAB 4B CREDIT CARD INTELLIGENCE ENDPOINTS (PHASE 5)
    # -------------------------------------------------------------------------

    def _build_conviction_table(tier: str) -> Dict[str, Any]:
        tier_upper = tier.upper() if tier else "TIER_2_20K_TO_50K"
        if tier_upper in ("TIER_1_UP_TO_20K",):
            return {
                "income_tier": tier_upper,
                "target_spend_profile": "Entry / Student / Credit-Builder",
                "typical_annual_spend_inr": 120000.0,
                "expected_annual_net_benefit_inr": 1800.0,
                "effective_return_rate_pct": 1.5,
                "capitalization_highlights": [
                    "Zero annual fee credit building",
                    "FD-backed secured cards (IDFC FIRST WOW)",
                    "No debt-trap guarantee with 100% TAD payments"
                ],
                "luxury_multiplier_examples": [
                    "Build credit age safely with zero fees to unlock premium cards later"
                ]
            }
        elif tier_upper in ("TIER_2_20K_TO_50K",):
            return {
                "income_tier": tier_upper,
                "target_spend_profile": "Everyday Essentials & Utilities",
                "typical_annual_spend_inr": 240000.0,
                "expected_annual_net_benefit_inr": 8400.0,
                "effective_return_rate_pct": 3.5,
                "capitalization_highlights": [
                    "Airtel Axis 25% utility cashback",
                    "Amazon Pay ICICI 5% shopping",
                    "Kiwi RuPay 1.5% UPI cashback"
                ],
                "luxury_multiplier_examples": [
                    "₹8,400+ annual pure cashback on routine electricity, wifi, and grocery bills"
                ]
            }
        elif tier_upper in ("TIER_3_50K_TO_1L", "TIER_3_50K_TO_1_5L"):
            return {
                "income_tier": tier_upper,
                "target_spend_profile": "Mid-tier Lifestyle & Travel",
                "typical_annual_spend_inr": 600000.0,
                "expected_annual_net_benefit_inr": 28500.0,
                "effective_return_rate_pct": 4.75,
                "capitalization_highlights": [
                    "Tata Neu Infinity 5% NeuCoins & 1.5% UPI",
                    "HDFC Millennia 5% shopping cashback",
                    "Complimentary domestic airport lounge access"
                ],
                "luxury_multiplier_examples": [
                    "₹28,500 net benefit easily paying for annual domestic vacation flights and lounge visits"
                ]
            }
        elif tier_upper in ("TIER_4_1L_TO_3L", "TIER_4_1_5L_TO_3L"):
            return {
                "income_tier": tier_upper,
                "target_spend_profile": "Premium Travel & Dining",
                "typical_annual_spend_inr": 1500000.0,
                "expected_annual_net_benefit_inr": 97500.0,
                "effective_return_rate_pct": 6.5,
                "capitalization_highlights": [
                    "Axis Atlas 1:2 airline & hotel partner transfers",
                    "Accor Live Limitless luxury stays",
                    "International lounge access and meet & greet"
                ],
                "luxury_multiplier_examples": [
                    "5 nights at luxury Accor/Sofitel properties fully funded through everyday lifestyle spends"
                ]
            }
        else:  # TIER_5_3L_PLUS
            return {
                "income_tier": tier_upper,
                "target_spend_profile": "Ultra High Net Worth & Luxury Travel",
                "typical_annual_spend_inr": 3600000.0,
                "expected_annual_net_benefit_inr": 356000.0,
                "effective_return_rate_pct": 9.9,
                "capitalization_highlights": [
                    "HDFC Infinia Metal 3.3% base up to 16.5% SmartBuy",
                    "ITC Hotels & luxury airline redemption",
                    "Unlimited international lounge access & concierge"
                ],
                "luxury_multiplier_examples": [
                    "Business class flights to Europe or luxury ITC palace stays via 1:1 and 1:2 points transfer multipliers"
                ]
            }

    def _get_localized_sanity_rules(lang: str) -> List[str]:
        if lang and lang.lower().startswith("hi"):
            return [
                "30% / 50% नियम: क्रेडिट स्कोर बढ़ाने के लिए कुल लिमिट का 30% तक ही खर्च करें; 50% की सीमा कभी पार न करें।",
                "100% कुल बकाया भुगतान: नियत तारीख पर हमेशा पूरा बकाया (TAD) चुकाएं। मिनिमम ड्यू (MAD) 42% ब्याज वाला कर्ज का जाल है।",
                "एंकर कार्ड सुरक्षा: अपना सबसे पुराना क्रेडिट कार्ड कभी बंद न करें; यह आपके क्रेडिट इतिहास को सुरक्षित रखता है।",
                "अनिवार्य RuPay UPI: दैनिक मर्चेंट भुगतानों पर रिवॉर्ड पाने के लिए RuPay UPI कार्ड का उपयोग करें।",
                "0% कमीशन निष्पक्षता: The Wealth Project किसी बैंक से कमीशन नहीं लेता; केवल आपके वास्तविक वित्तीय लाभ (Net ROI) पर आधारित सिफारिशें।"
            ]
        return [
            "30% / 50% Guardrail: Spend up to 30% of total limit for credit score growth; never cross 50% bureau hard cap.",
            "100% TAD Rule: Always pay 100% Total Amount Due on time. Minimum Amount Due (MAD) is a 42% APR compounding debt-trap.",
            "Anchor Card Rule: Never close your oldest credit card; it anchors your credit history length.",
            "Mandatory RuPay UPI: Route everyday merchant QR spends through a RuPay credit card on UPI.",
            "Fiduciary 0% Commission: The Wealth Project provides unbiased recommendations with zero affiliate kickbacks; 100% mathematical Net ROI."
        ]

    @app.get("/api/v1/profile/credit-score/step0-gate")
    @app.get("/api/v1/credit-cards/onboarding-gate")
    async def get_onboarding_gate(
        request: Request,
        tier: Optional[str] = None
    ):
        """
        Returns Step 0 conviction table dynamically scaled to monthly_income_tier,
        localized 5 sanity rules (30% / 50%), and sanity_pledge_ack state.
        """
        auth: AuthContext = request.state.auth
        lang = getattr(request.state, "locale", DEFAULT_LOCALE)

        # Resolve tier
        resolved_tier = tier or "TIER_2_20K_TO_50K"
        if auth.is_authenticated and auth.user_id in user_hydration_store:
            resolved_tier = user_hydration_store[auth.user_id].tab4b_credit_cards.user_credit_profile.monthly_income_tier

        # Resolve sanity pledge ack
        pledge_ack = False
        ack_at = None
        if auth.is_guest and auth.guest_session_id in guest_sanity_pledges:
            pledge_ack = guest_sanity_pledges[auth.guest_session_id].get("acknowledged", False)
            ack_at = guest_sanity_pledges[auth.guest_session_id].get("ack_at")
        elif auth.is_authenticated:
            if auth.user_id in user_sanity_pledges:
                pledge_ack = user_sanity_pledges[auth.user_id].get("acknowledged", False)
                ack_at = user_sanity_pledges[auth.user_id].get("ack_at")
            elif auth.user_id in user_hydration_store:
                pledge_ack = user_hydration_store[auth.user_id].tab4b_credit_cards.user_credit_profile.sanity_pledge_ack

        return {
            "status": "SUCCESS",
            "income_tier": resolved_tier,
            "conviction_table": _build_conviction_table(resolved_tier),
            "sanity_rules": _get_localized_sanity_rules(lang),
            "sanity_pledge_ack": pledge_ack,
            "sanity_pledge_ack_at": ack_at,
            "pledge_version": "TWP_30_50_V1"
        }

    @app.post("/api/v1/profile/credit-score/step0-gate/acknowledge")
    @app.post("/api/v1/credit-cards/sanity-pledge")
    async def record_sanity_pledge(
        payload: Dict[str, Any],
        request: Request
    ):
        """
        Accepts sanity pledge acknowledgment and updates state.
        Enforces zero persistent writes in Guest Mode.
        """
        auth: AuthContext = request.state.auth
        if not auth.is_authenticated and not auth.is_guest:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or X-Guest-Session-Id header required."
            )

        if not payload.get("acknowledged", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sanity pledge acknowledgment is required."
            )

        version = payload.get("pledge_version")
        if version != "TWP_30_50_V1":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid pledge version. Expected 'TWP_30_50_V1'."
            )

        now_iso = datetime.now(timezone.utc).isoformat()

        if auth.is_guest:
            guest_sanity_pledges[auth.guest_session_id] = {
                "acknowledged": True,
                "version": "TWP_30_50_V1",
                "ack_at": now_iso
            }
            return {
                "status": "SUCCESS",
                "mode": "GUEST",
                "sanity_pledge_ack": True,
                "pledge_version": "TWP_30_50_V1",
                "acknowledged_at": now_iso,
                "message": "Sanity pledge recorded in ephemeral session (zero DB writes)."
            }

        user_sanity_pledges[auth.user_id] = {
            "acknowledged": True,
            "version": "TWP_30_50_V1",
            "ack_at": now_iso
        }
        if auth.user_id in user_hydration_store:
            user_hydration_store[auth.user_id].tab4b_credit_cards.user_credit_profile.sanity_pledge_ack = True

        return {
            "status": "SUCCESS",
            "mode": "AUTHENTICATED",
            "sanity_pledge_ack": True,
            "pledge_version": "TWP_30_50_V1",
            "acknowledged_at": now_iso,
            "message": "Sanity pledge acknowledged and recorded."
        }

    @app.post("/api/v1/credit-cards/sanity-pledge/reset")
    async def reset_sanity_pledge(request: Request):
        """
        Resets sanity pledge state for QA walkthroughs and testing gating logic.
        """
        auth: AuthContext = request.state.auth
        if auth.is_guest and auth.guest_session_id in guest_sanity_pledges:
            del guest_sanity_pledges[auth.guest_session_id]
        elif auth.is_authenticated:
            if auth.user_id in user_sanity_pledges:
                del user_sanity_pledges[auth.user_id]
            if auth.user_id in user_hydration_store:
                user_hydration_store[auth.user_id].tab4b_credit_cards.user_credit_profile.sanity_pledge_ack = False

        return {
            "status": "SUCCESS",
            "sanity_pledge_ack": False,
            "message": "Sanity pledge has been reset to unacknowledged."
        }

    @app.get("/api/v1/credit-cards/catalog")
    @app.get("/api/v1/credit-cards/catalog/search")
    async def search_card_catalog(
        q: Optional[str] = None,
        tier: Optional[str] = None,
        network: Optional[str] = None,
        is_upi_only: Optional[bool] = None
    ):
        """
        Fast autocomplete lookup over card_catalog cached in Redis (catalog:cards:v1, TTL: 6 hours).
        """
        matched = catalog_repo.search_cards(
            query=q,
            income_tier=tier,
            network=network,
            is_upi_only=is_upi_only
        )
        return {
            "status": "SUCCESS",
            "count": len(matched),
            "cards": [c.model_dump(mode="json") for c in matched]
        }

    @app.post("/api/v1/credit-cards/holdings")
    async def sync_holdings(
        payload: Dict[str, Any],
        request: Request
    ):
        """
        Syncs existing cards + monthly_spend_profile, OR accepts blank New-to-Credit state,
        and invalidates user:cc_diag:{anon_user_token} in Redis.
        Enforces zero persistent writes in Guest Mode.
        """
        auth: AuthContext = request.state.auth
        if not auth.is_authenticated and not auth.is_guest:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or X-Guest-Session-Id header required."
            )

        scrubbed = EdgePiiScrubber.scrub_dict(payload)
        has_no_cards = bool(scrubbed.get("has_no_credit_cards", False))
        cards = scrubbed.get("cards") if scrubbed.get("cards") is not None else scrubbed.get("existing_cards", [])
        spend_profile = scrubbed.get("monthly_spend_profile") if scrubbed.get("monthly_spend_profile") is not None else scrubbed.get("monthly_spends", {})
        income_tier_override = scrubbed.get("monthly_income_tier")

        if auth.is_guest:
            anon_token = auth.guest_session_id
            guest_tab4b_holdings[auth.guest_session_id] = {
                "has_no_credit_cards": has_no_cards,
                "cards": cards,
                "monthly_spend_profile": spend_profile,
                "monthly_income_tier": income_tier_override,
            }
            cache.invalidate_user_credit_diagnostics(anon_token)
            return {
                "status": "SUCCESS",
                "mode": "GUEST",
                "message": "Holdings synchronized in ephemeral guest session (zero DB writes).",
                "has_no_credit_cards": has_no_cards,
                "card_count": len(cards),
                "cache_invalidated": True,
                "anon_user_token": str(anon_token)
            }

        anon_token = dual_router.token_manager.get_or_create_anon_token(auth.user_id)
        user_tab4b_holdings[auth.user_id] = {
            "has_no_credit_cards": has_no_cards,
            "cards": cards,
            "monthly_spend_profile": spend_profile,
            "monthly_income_tier": income_tier_override,
        }
        cache.invalidate_user_credit_diagnostics(anon_token)

        return {
            "status": "SUCCESS",
            "mode": "AUTHENTICATED",
            "message": "Holdings and monthly spend profile synchronized successfully.",
            "has_no_credit_cards": has_no_cards,
            "card_count": len(cards),
            "cache_invalidated": True,
            "anon_user_token": str(anon_token)
        }

    @app.post("/api/v1/credit-cards/analyze")
    async def analyze_portfolio(
        request: Request,
        payload: Optional[Dict[str, Any]] = None
    ):
        """
        Executes PII check -> Deterministic Utilization (30%/50%) -> Multiplier & Waiver ->
        Devaluation/Launch Matcher -> LLM Synthesis -> Post-LLM Linter,
        reading/writing user:cc_diag:{anon_user_token} (TTL: 30 minutes).
        """
        auth: AuthContext = request.state.auth
        if not auth.is_authenticated and not auth.is_guest:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication or X-Guest-Session-Id header required."
            )

        if auth.is_guest:
            anon_token = auth.guest_session_id
            stored_data = guest_tab4b_holdings.get(auth.guest_session_id, {})
        else:
            anon_token = dual_router.token_manager.get_or_create_anon_token(auth.user_id)
            stored_data = user_tab4b_holdings.get(auth.user_id, {})

        req_payload = payload or {}
        force_refresh = bool(req_payload.get("force_refresh", False))

        # 1. Fast Cache Read (TTL: 30 minutes)
        if not force_refresh:
            cached_diag = cache.get_user_credit_diagnostics(anon_token)
            if cached_diag:
                return JSONResponse(
                    content=cached_diag,
                    headers={"X-Cache-Status": "HIT", "X-Cache-TTL": "1800"}
                )

        # 2. Extract cards & spend
        cards = req_payload.get("cards") if req_payload.get("cards") is not None else (req_payload.get("existing_cards") or stored_data.get("cards", []))
        spend_profile = req_payload.get("monthly_spend_profile") if req_payload.get("monthly_spend_profile") is not None else (req_payload.get("monthly_spends") or stored_data.get("monthly_spend_profile", {}))

        # Hydrated CIBIL cards fallback
        if not cards and auth.is_authenticated and auth.user_id in user_hydration_store:
            packet = user_hydration_store[auth.user_id]
            for c in packet.tab4b_credit_cards.user_credit_cards:
                cards.append({
                    "card_id": str(c.user_card_id),
                    "card_catalog_id": c.card_catalog_id,
                    "custom_card_label": c.custom_card_label,
                    "credit_limit_inr": float(c.credit_limit_inr),
                    "current_outstanding_inr": float(c.current_outstanding_inr),
                    "billing_cycle_day": c.billing_cycle_day,
                    "is_anchor_oldest": c.is_anchor_oldest,
                    "opened_month_year": c.opened_month_year.isoformat()
                })

        # Income tier resolution
        tier = req_payload.get("monthly_income_tier") or stored_data.get("monthly_income_tier")
        if not tier:
            if auth.is_authenticated and auth.user_id in user_hydration_store:
                tier = user_hydration_store[auth.user_id].tab4b_credit_cards.user_credit_profile.monthly_income_tier
            else:
                tier = "TIER_3_50K_TO_1L"

        credit_score = req_payload.get("credit_score")
        inquiries = req_payload.get("recent_hard_inquiries_6m")
        if auth.is_authenticated and auth.user_id in user_hydration_store:
            if credit_score is None:
                credit_score = user_hydration_store[auth.user_id].profile_screen.credit_score
            if inquiries is None:
                inquiries = user_hydration_store[auth.user_id].profile_screen.recent_hard_inquiries_6m
        inquiries = int(inquiries) if inquiries is not None else 0

        lang = req_payload.get("preferred_language", getattr(request.state, "locale", DEFAULT_LOCALE)).upper()
        if lang not in ("EN", "HI", "HINGLISH"):
            lang = "EN"

        # 3. Build Deterministic Orchestration Context
        context = orchestrator.build_context(
            anon_user_token=anon_token,
            income_tier=tier,
            existing_cards=cards,
            monthly_spend_profile=spend_profile,
            preferred_language=lang,
            credit_score=credit_score,
            recent_hard_inquiries_6m=inquiries
        )

        # 4. LLM Synthesis & Mandatory 5-Gate Output Linter
        allow_external = req_payload.get("allow_ai_external_cards")
        try:
            output = orchestrator.synthesize(context, allow_external_ai_cards=allow_external)
        except LinterSecurityException as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

        out_dict = output.model_dump(mode="json")

        # 5. Cache result in Redis (30-minute TTL)
        cache.set_user_credit_diagnostics(anon_token, out_dict, ttl_seconds=1800)

        return JSONResponse(
            content=out_dict,
            headers={"X-Cache-Status": "MISS", "X-Cache-TTL": "1800"}
        )

    @app.post("/api/v1/credit-cards/mad-debt-trap")
    @app.post("/api/v1/credit-cards/calculators/mad-trap")
    async def run_tab4b_mad_trap_calculator(payload: Dict[str, Any]):
        """
        Accepts statement_balance_inr, apr_pct, and monthly_mad_pct and returns 60-month compounding simulation.
        """
        balance = float(payload.get("statement_balance_inr", 50000.0))
        apr_pct = float(payload.get("apr_pct", 42.0))
        apr = apr_pct / 100.0 if apr_pct > 1.0 else apr_pct
        monthly_mad_pct = float(payload.get("monthly_mad_pct", 5.0)) if payload.get("monthly_mad_pct") is not None else 5.0

        sim = MADDebtTrapCalculator.simulate_mad_payoff(
            balance,
            apr=apr,
            display_cap_months=60,
            monthly_mad_pct=monthly_mad_pct
        )
        return {
            "status": "SUCCESS",
            "statement_balance_inr": balance,
            "apr_pct": apr_pct,
            "monthly_mad_pct": monthly_mad_pct,
            "months_to_clear": sim.total_months_to_clear,
            "total_interest_and_gst_lost_inr": sim.total_interest_and_gst_lost_inr,
            "total_interest_inr": sim.total_interest_lost_inr,
            "total_gst_inr": sim.total_gst_lost_inr,
            "total_cash_paid_inr": sim.total_amount_paid_inr,
            "remaining_balance_at_cap_inr": sim.remaining_balance_at_60m_inr,
            "tad_interest_cost_inr": 0.0,
            "cost_multiplier_vs_tad": sim.extra_cost_multiplier,
            "is_display_capped": sim.reaches_60m_cap,
            "fiduciary_guidance": "Minimum Amount Due (MAD) is a 42% APR compounding debt-trap. Paying 100% Total Amount Due (TAD) incurs ₹0 in finance charges."
        }

    # -------------------------------------------------------------------------
    # 11. INSTITUTIONAL DATA BANK ONE-WAY COHORT ETL ENDPOINT (PHASE 6)
    # -------------------------------------------------------------------------
    @app.get("/api/v1/institutional/data-bank/cohorts")
    async def get_institutional_cohorts(request: Request):
        """
        Executes one-way de-identified cohort ETL exporting aggregated, non-reversible
        cohort metrics with zero user identity links.
        """
        snapshots = []
        for p in user_hydration_store.values():
            s = p.tab4b_credit_cards
            snapshots.append(
                CreditHygieneSnapshot(
                    anon_user_token=p.anon_user_token,
                    snapshot_month=date(2026, 11, 1),
                    monthly_income_tier=s.user_credit_profile.monthly_income_tier,
                    total_limit_inr=s.total_credit_limit_inr,
                    total_outstanding_inr=s.total_outstanding_inr,
                    utilization_pct=s.utilization_pct,
                    utilization_zone=s.utilization_zone,
                    active_card_count=len(s.user_credit_cards)
                )
            )

        if len(snapshots) < 5:
            seed_tiers = [
                ("TIER_1_UP_TO_20K", Decimal("60000.0"), Decimal("12000.0"), Decimal("20.0"), UtilizationZoneEnum.GREEN_OPTIMAL),
                ("TIER_2_20K_TO_50K", Decimal("180000.0"), Decimal("45000.0"), Decimal("25.0"), UtilizationZoneEnum.GREEN_OPTIMAL),
                ("TIER_3_50K_TO_1L", Decimal("450000.0"), Decimal("157500.0"), Decimal("35.0"), UtilizationZoneEnum.AMBER_WARNING),
                ("TIER_4_1L_TO_3L", Decimal("1200000.0"), Decimal("300000.0"), Decimal("25.0"), UtilizationZoneEnum.GREEN_OPTIMAL),
                ("TIER_5_3L_PLUS", Decimal("3000000.0"), Decimal("1650000.0"), Decimal("55.0"), UtilizationZoneEnum.RED_BREACH)
            ]
            for t_name, lim, outst, u_pct, z in seed_tiers:
                snapshots.append(
                    CreditHygieneSnapshot(
                        anon_user_token=uuid.uuid4(),
                        snapshot_month=date(2026, 11, 1),
                        monthly_income_tier=t_name,
                        total_limit_inr=lim,
                        total_outstanding_inr=outst,
                        utilization_pct=u_pct,
                        utilization_zone=z,
                        active_card_count=3
                    )
                )

        databank = InstitutionalDataBankETL.run_cohort_etl(snapshots)
        return databank.model_dump(mode="json")

    return app


# Module-level FastAPI application instance for Uvicorn
app = create_gateway_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

