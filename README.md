# The Wealth Project (Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 & Phase 6)
**Parent Legal Entity:** J Qube Innovations Private Limited  
**Modules:** Profile Credit Score (CIBIL) Extension, Tab 4B: Credit Card Intelligence ("Spend & Earn"), Tab 4A (Loans), and Institutional Data Bank Cohort ETL

---

## Architecture Overview

```
                                      [ INGRESS CLIENT TRAFFIC ]
                                                  |
                                                  v (TLS 1.3 / HTTPS - ap-south-1)
                          +-----------------------------------------------+
                          |          API GATEWAY SECURITY PERIMETER       |
                          |  - SecurityBaselineMiddleware (HSTS/Region)   |
                          |  - IngressHeaderScramblerMiddleware           |
                          |  - LocaleAndAuthContextMiddleware (en | hi)   |
                          |  - GuestZeroWriteGuard (X-Guest-Session-Id)   |
                          |  - PerimeterRateLimitMiddleware               |
                          +-----------------------------------------------+
                                                  |
                                                  v
                              [ Volatile Memory Decryption & Ingestion ]
                              (₹0 variable cost, zero plaintext on disk)
                                                  |
                                                  v
                                      [ Edge PII Scrubber Engine ]
                                    (Strips PAN, Names, Mobile, Email,
                                     Card Digits, Accounts, Raw SMS)
                                                  |
                          +-----------------------+-----------------------+
                          |                                               |
                          v                                               v
              [ PATH 1: Encrypted Vault ]                   [ PATH 2: Diagnostics & LLM ]
                  Schema: pii_vault                            Schema: credit_diagnostics
                (ZERO AI / LLM Access)                          (Safe for AI & Analytics)
            +--------------------------------+              +--------------------------------+
            | - user_identity_ext            |              | - user_credit_profile          |
            |   (AES-256-GCM PAN/DOB,        |              |   (anon_user_token one-way     |
            |    Salted SHA-256 PAN hash)    |              |    deterministic derivation)   |
            | - bureau_consent_ledger        |              | - user_credit_cards            |
            |   (DPDP versioned audit log)   |              |   (Tradelines, limits, billing)|
            | - bureau_raw_artifacts         |              | - credit_hygiene_snapshots     |
            |   (Encrypted raw payloads)     |              |   (RANGE partitioned by month) |
            +--------------------------------+              +--------------------------------+
                                                  |
                                                  v
                                      [ CROSS-MODULE HYDRATION ]
                      +---------------------------+---------------------------+
                      |                           |                           |
                      v                           v                           v
              [ 1. Profile Screen ]      [ 2. Tab 4B (Cards) ]      [ 3. Tab 4A (Loans) ]
              - Credit Score (300-900)   - user_credit_cards        - Home Loans
              - score_source = CIBIL_PDF - is_anchor_oldest = true  - Personal Loans
              - 6M Hard Inquiries        - Oldest card ID           - EMI Dissection
              - Rating Band (EXCELLENT)  - Credit Utilization %     - Total EMI & Outstanding
                                                  |
                                                  v
                    +-----------------------------------------------------------+
                    |        PHASE 4: DETERMINISTIC CALCULATION ENGINES         |
                    |           (Zero Mathematical Hallucination, SLA < 2,500ms)|
                    +-----------------------------------------------------------+
                    | 1. Utilization & 30%/50% Guardrail Engine                 |
                    |    - Boundaries: GREEN (<=30%), AMBER (30-50%), RED (>50%)|
                    |    - Mid-cycle prepayment: cycle - 3 days                 |
                    |    - Safe card closure & anchor oldest card preservation  |
                    | 2. MAD Compounding Debt-Trap Calculator                   |
                    |    - 42% APR + 18% GST on interest, 5% MAD (min ₹200)     |
                    |    - 60-month simulation cap & cost multiplier vs TAD     |
                    | 3. Points-to-Luxury Multiplier & Effective Return Rate    |
                    |    - Category caps, transfer ratios, ₹ point valuation    |
                    | 4. 5-Tier Income Routing & RuPay UPI Engine               |
                    |    - Mandatory RuPay UPI recommendation                   |
                    |    - Kiwi LTF (1.5%) vs Kiwi Neon (5% @ ₹999 breakeven)   |
                    |    - Fee waivers (Relationship vs Spend)                  |
                    |    - Hard suppression rule: NetROI <= 0                   |
                    | 5. Devaluation Matcher & Launch Filter                    |
                    |    - Match active devaluations to held cards              |
                    |    - Hard inquiries < 2 & NetROI > 0 gate for new launches|
                    +-----------------------------------------------------------+
                                                  |
                                                  v
                    +-----------------------------------------------------------+
                    |        PHASE 5: LLM ORCHESTRATOR & POST-LLM LINTER        |
                    |         (Fiduciary Coach Persona, Zero Math, Zero PII)    |
                    +-----------------------------------------------------------+
                    | - Spend-Capitalization Coach (EN / HI / HINGLISH)         |
                    | - 0% Commission / Unbiased Fiduciary Posture              |
                    | - Pre-computed Context (anon_user_token only)             |
                    | - Strict Output Contract (SpendCapitalizationOutput)      |
                    | - Mandatory 5-Gate Compliance & Security Linter:          |
                    |    * Gate 1: 30%/50% Utilization Guardrail & S2 Alert     |
                    |    * Gate 2: Mandatory RuPay UPI Presence & Validation    |
                    |    * Gate 3: Catalog Grounding (Zero Hallucinated Cards)  |
                    |    * Gate 4: Anchor Card Safe-Closure Lock (Never Close)  |
                    |    * Gate 5: PII & Brand Leak Kill-Switch (S1 Alert)      |
                    | - Tab 4B Endpoints with Redis Caching (30m / 6h TTL)      |
                    +-----------------------------------------------------------+
```

---

## Phase 4 Calculation Engines & Catalog Logic

All calculations run deterministically in pure Python code **before** any LLM invocation, ensuring **zero mathematical hallucinations** and satisfying the `< 2,500ms` diagnostic latency SLA.

### 1. Utilization & 30% / 50% Guardrail Engine (`src/engines/utilization_engine.py`)
- **Constants:** `RECOMMENDED_UTIL_PCT = 30.0` and `GUARDRAIL_UTIL_PCT = 50.0`.
- **Formulas:**
  - $L_{\text{total}} = \sum L_i$, $B_{\text{total}} = \sum B_i$
  - $U_{\%} = \text{round}((B_{\text{total}} / L_{\text{total}}) \times 100, 2)$
  - $\text{Paydown}_{30\%} = \max(0, B_{\text{total}} - 0.30 \times L_{\text{total}})$
  - $\text{Paydown}_{50\%} = \max(0, B_{\text{total}} - 0.50 \times L_{\text{total}})$
- **Strict Boundary Zones:**
  - `GREEN_OPTIMAL` if $U_{\%} \le 30.00\%$
  - `AMBER_WARNING` if $30.00\% < U_{\%} \le 50.00\%$
  - `RED_BREACH` if $U_{\%} > 50.00\%$
- **Mid-Cycle Prepayment:** Triggered whenever monthly spend $S_{\text{month}} > 0.30 \times L_{\text{total}}$. Prepayment date is calculated at `billing_cycle_day - 3 days` for amount $\max(0, S_{\text{month}} - 0.30 \times L_{\text{total}})$.
- **Safe Card Closure Guardrail:** Blocks closure (`can_close = false`) if:
  1. Card is the oldest credit card (`is_anchor_oldest = true` or `card_id == oldest_card_id`).
  2. Remaining total limit becomes $\le 0$.
  3. Post-closure utilization $U_{\text{post-close}} = (B_{\text{total}} / (L_{\text{total}} - L_k)) \times 100 > 50.00\%$.
  - Flags an advisory warning if $30.00\% < U_{\text{post-close}} \le 50.00\%$.

### 2. Minimum Amount Due (MAD) Debt-Trap Calculator (`src/engines/debt_trap_calculator.py`)
- **Interest Rate:** Monthly rate $r = \frac{\text{APR}}{12} = \frac{0.42}{12} = 0.035$ ($42\%$ nominal annual rate).
- **Statutory Tax:** $18\%$ Goods and Services Tax (GST) applied on accrued finance charges: $I_{\text{total}, t} = (B_{t-1} \times r) \times (1 + 0.18)$.
- **Payment Formula:** $\text{MAD}_t = \max(200.0, 0.05 \times \text{Balance})$.
- **Simulation Horizon:** Month-by-month compounding simulation up to a maximum display cap of $60$ months. Reports total interest paid, total GST paid, total cash paid, remaining balance at 60 months, and the cost multiplier relative to paying $100\%$ Total Amount Due (TAD).

### 3. Points-to-Luxury Multiplier & Effective Return Rate (`src/engines/reward_engine.py`)
- **Category Caps & Accelerators:** Evaluates 10 spend categories (`dining_entertainment`, `flights_hotels`, `fuel`, `groceries_supermarket`, `online_shopping`, `utility_bills`, `rent_education_government`, `international_forex`, `upispend`, `other_general`).
- **Valuation Formula:**
  $$\text{Effective Point Value (INR)} = \text{partner\_transfer\_ratio} \times \text{partner\_inr\_valuation}$$
  $$\text{Annual Benefit (INR)} = \sum_{\text{cat}} (\text{spend}_{\text{cat}} \times \text{earn\_rate}_{\text{cat}} \times \text{point\_value}) + \text{milestone\_benefits} + \text{lounge\_perks}$$
  $$\text{ERR}_{\%} = \frac{\text{Annual Gross Benefit (INR)}}{\text{Total Annual Spend (INR)}} \times 100$$

### 4. 5-Tier Income Routing & Mandatory RuPay UPI (`src/engines/tier_routing_engine.py`)
- **Income Tiers:**
  - `TIER_1_UP_TO_20K`: Starter Secured / FD-backed cards.
  - `TIER_2_20K_TO_50K`: Entry Cashback / Fuel / Utility cards.
  - `TIER_3_50K_TO_1L` / `TIER_3_50K_TO_1_5L`: Mid-tier Lifestyle / Online shopping cards.
  - `TIER_4_1L_TO_3L` / `TIER_4_1_5L_TO_3L`: Premium Travel / Dining cards.
  - `TIER_5_3L_PLUS`: Super-Premium / Luxury Travel cards.
- **Mandatory RuPay UPI:** Every card recommendation must include at least one RuPay UPI credit card for everyday QR payments.
- **Kiwi RuPay vs Kiwi Neon Breakeven:**
  - Base Kiwi RuPay Virtual Card: $1.5\%$ cashback, Lifetime Free (LTF).
  - Kiwi Neon Subscription: ₹999/yr annual fee, boosts UPI earn rate to $5.0\%$ ($3.5\%$ incremental).
  - Mathematical breakeven spend is $₹999 / 0.035 = \text{₹}28,543$. LLD Section 2.2 enforces recommendation ONLY when annual UPI spend $\ge \text{₹}1,50,000$ (where incremental return ₹5,250 > ₹999).
- **Fee Waiver Evaluation:** Supports Relationship Banking waiver (`has_preferred_banking = true` or `has_salary_account = true`) and Spend-Based waiver ($\text{Total Annual Spend} \ge \text{spend\_waiver\_threshold}$).
- **Net ROI Suppression Rule:**
  $$\text{Net ROI (INR)} = \text{Gross Benefit (INR)} - \text{Effective Annual Fee (INR)}$$
  If $\text{Net ROI} \le 0$, the card recommendation is **strictly suppressed** from user-facing suggestions.

### 5. Devaluation Matcher & Launch Filter (`src/engines/devaluation_matcher.py`)
- Matches real-time devaluation alerts against user-held cards (`card_catalog_id`).
- Filters new card launches: surfaces new products ONLY when:
  1. $\text{recent\_hard\_inquiries\_6m} < 2$ (protects user credit score from inquiry penalties).
  2. $\text{Net ROI} > 0$ (must deliver positive financial value).

---

## Phase 4 API Endpoints

1. **`POST /api/v1/engines/utilization`**
   - Inputs: List of credit cards (`card_id`, `credit_limit`, `current_balance`, `billing_cycle_day`), optional `monthly_spend`.
   - Returns: Total limit, total balance, utilization %, zone, 30%/50% paydown amounts, mid-cycle prepayment recommendations.
2. **`POST /api/v1/engines/card-closure-check`**
   - Inputs: List of cards, `card_to_close_id`, `oldest_card_id`.
   - Returns: `can_close` boolean, `reason`, post-closure utilization %, advisory warning flags.
3. **`POST /api/v1/engines/mad-calculator`**
   - Inputs: `statement_balance`, optional `apr` (default 42%), `mad_percentage` (5%), `min_mad_floor` (₹200).
   - Returns: Month-by-month amortization schedule (capped at 60m), total interest, total GST, total cost, cost multiplier vs TAD.
4. **`POST /api/v1/engines/reward-calculator`**
   - Inputs: Card reward profile, annual spend vector across 10 categories.
   - Returns: Category-by-category reward points, gross benefit INR, ERR%, and effective point valuation.

---

## Phase 5: LLM Orchestrator, Post-LLM Linter & Tab 4B REST APIs

### 1. Fiduciary Spend-Capitalization Coach Orchestrator (`src/orchestrator/orchestrator.py`)
- **Fiduciary Posture:** Anti-swipe-picker, 0% commission, zero affiliate kickbacks, 100% unbiased fiduciary advice.
- **Languages Supported:** English (`EN`), Hindi (`HI`), and Hinglish (`HINGLISH`) negotiated via `Accept-Language: en | hi` or request payload.
- **Zero Raw Math & Zero PII Mandate:** Pre-computes all quantitative metrics deterministically in code (`deterministic_flags`, `deterministic_card_simulations`, `oldest_card_id`, `has_rupay_upi_card`, `inquiry_cooldown_active`). Operates strictly on `anon_user_token` with zero access to raw PII (no names, PANs, phone numbers, or emails).
- **Strict Structured JSON Schema (`SpendCapitalizationOutput`):**
  - `monthly_income_tier`: Tier 1 through Tier 5
  - `headline_summary`: High-level strategic takeaway
  - `credit_hygiene_audit`: Utilization %, zone, localized guidance enforcing 30% / 50% rules, credit score assessment
  - `mid_cycle_prepayment_advice`: Prepayment trigger, recommended date (`billing_cycle - 3 days`), amount, guidance
  - `anchor_card_protection`: Identifies oldest card, provides preservation guidance, warns against closure
  - `sanity_reminders`: Localized 5 sanity rules
  - `how_your_spends_capitalize`: Category breakdown, earn rates, and annual benefits
  - `redemption_wisdom`: Transfer partner recommendations (Accor, ITC, airline miles) and low-value catalog warnings
  - `recommended_card_mix`:
    - `mandatory_rupay_upi_card`: Active RuPay UPI card capturing everyday QR merchant spends
    - `core_and_luxury_cards`: Income-grounded core cards with positive Net ROI
  - `existing_portfolio_diagnostics`:
    - `is_blank_portfolio`: Flags New-to-Credit state
    - `overlap_and_fee_leakage`: Actionable fee reduction advice
    - `keep_downgrade_close_matrix`: Specific actions (`KEEP`, `DOWNGRADE`, `CONSIDER_CLOSE`) with safe closure flags

### 2. Mandatory 5-Gate Post-LLM Compliance & Output Linter (`src/orchestrator/linter.py`)
Every structured LLM payload passes through all 5 sequential compliance and security gates prior to client emission:
1. **Gate 1 — 30% / 50% Utilization Guardrail Check:**
   - Verifies `utilization_zone` matches `deterministic_flags.utilization_zone`.
   - Confirms `utilization_guidance` never endorses spending $> 50.0\%$ and does not drift into legacy numbers (`3%`/`5%`).
   - Ensures explicit communication of the 30% TWP recommendation and 50% bureau ceiling.
   - On mismatch, logs an `S2` alert and auto-patches from deterministic templates.
2. **Gate 2 — Mandatory RuPay UPI Presence:**
   - Verifies `mandatory_rupay_upi_card` is present and maps to an active record in `card_catalog` with `is_upi_enabled == true`.
   - On mismatch, auto-patches with a qualified RuPay UPI card from catalog or simulations.
3. **Gate 3 — Catalog Grounding Check:**
   - Confirms all emitted `card_catalog_id`s exist in `existing_cards` or `eligible_catalog_subset` (zero hallucinated cards).
   - Purges or rejects ungrounded IDs and logs an `S2` compliance alert.
4. **Gate 4 — Anchor Card & Safe-Closure Lock:**
   - Verifies `oldest_card_id` is never assigned action `"CONSIDER_CLOSE"`.
   - Verifies no card with `can_close == false` (or simulated post-closure utilization $> 50\%$) is advised for closure.
   - Automatically overrides unsafe closures to `"KEEP"`.
5. **Gate 5 — PII & Legacy Brand Leak Check (Kill-Switch):**
   - Regex-scans the complete output for PAN patterns (`[A-Z]{5}[0-9]{4}[A-Z]`), 10-digit Indian mobile numbers, email addresses, 16-digit card numbers, or retired brand strings (`CreditSeva`, `BankBazaar`, etc.).
   - On any match, immediately blocks emission and raises an `S1` critical security/governance alert.

### 3. Tab 4B REST API Endpoints & Redis Caching
- **`GET /api/v1/credit-cards/onboarding-gate`**: Returns Step 0 conviction table scaled to `monthly_income_tier`, localized 5 sanity rules, and `sanity_pledge_ack` state.
- **`POST /api/v1/credit-cards/sanity-pledge`**: Accepts `{ "acknowledged": true, "pledge_version": "TWP_30_50_V1" }`. Enforces zero persistent DB writes in Guest Mode (`X-Guest-Session-Id`).
- **`GET /api/v1/credit-cards/catalog/search`**: Autocomplete lookup over `card_catalog` cached via Redis `catalog:cards:v1` (TTL: 6 hours = 21,600s).
- **`POST /api/v1/credit-cards/holdings`**: Syncs existing cards + `monthly_spend_profile`, OR accepts blank portfolio (`has_no_credit_cards: true`). Invalidates `user:cc_diag:{anon_user_token}` in Redis.
- **`POST /api/v1/credit-cards/analyze`**: Executes the complete Tab 4B pipeline: PII check -> Deterministic math -> Synthesis -> 5-Gate Linter -> Redis caching under `user:cc_diag:{anon_user_token}` (TTL: 30 minutes = 1,800s).
- **`POST /api/v1/credit-cards/calculators/mad-trap`**: Accepts `{ "statement_balance_inr": 50000, "apr_pct": 42.0 }` and returns `{ months_to_clear: 60, total_interest_and_gst_lost_inr, tad_interest_cost_inr: 0 }`.

---

## Phase 6: Phase 2 3PP Bureau Soft-Pull Rail, Institutional Data Bank ETL & QA Matrix

### 1. Phase 2 1-Tap 3PP Bureau Soft-Pull Rail (`src/bureau_service.py`)
- **Initiate Soft-Pull (`POST /api/v1/profile/credit-score/soft-pull/initiate`)**:
  - Validates PAN (`^[A-Z]{5}[0-9]{4}[A-Z]{1}$`) and Date of Birth (`YYYY-MM-DD`).
  - Rejects Guest Mode requests with `403 AUTH_REQUIRED`.
  - Checks 90-day rate limit (`bureau:throttle:{user_id}` in Redis):
    * If throttled, returns `429 REFRESH_WINDOW_LOCKED` containing `next_api_refresh_at`, remaining days, and the `CIBIL_PDF_UPLOAD` free fallback with ₹0 variable cost.
  - Persists explicit, versioned DPDP statutory consent (`consent_purpose = 'BUREAU_SOFT_PULL'`) in `pii_vault.bureau_consent_ledger`.
  - Triggers 1-Tap OTP dispatch through BFSI 3PP Aggregator Adapter (Setu / Experian / CRIF).
- **Verify Soft-Pull & Hydrate (`POST /api/v1/profile/credit-score/soft-pull/verify`)**:
  - Verifies 6-digit OTP challenge against aggregator session.
  - Encrypts raw bureau extract in volatile RAM with **AES-256-GCM** and stores in `pii_vault.bureau_raw_artifacts` with 365-day TTL.
  - Engages 90-day refresh lock in Redis under `bureau:throttle:{user_id}`.
  - Deep-scrubs all incoming fields at the edge via `EdgePiiScrubber`.
  - Hydrates:
    * **Profile Screen**: Official score (300-900), rating band, inquiries, `next_api_refresh_at`.
    * **Tab 4B (Credit Cards)**: Limits, balances, anchor oldest card flag, utilization zone.
    * **Tab 4A (Loans)**: EMI dissection across home, personal, and auto loans.

### 2. Institutional Data Bank One-Way Cohort ETL (`src/institutional_etl.py`)
- Executes non-reversible batch aggregation from `credit_hygiene_snapshots`:
  - Income tier distribution (sample size, mean/median utilization, green/amber/red percentages, RuPay adoption rate, fee leakage rate).
  - Overall credit rating band breakdown (Excellent, Good, Fair, Poor).
- **Zero User Identity Links**:
  - Completely strips `user_id`, `anon_user_token`, PAN, email, mobile, and IP addresses.
  - Generates verifiable `fiduciary_audit_statement`.
  - Accessible via `GET /api/v1/institutional/data-bank/cohorts`.

### 3. Statutory Platform Constraints & Currency Formatting
- **iOS SMS Inbox Sandbox**: Prohibits background SMS reading on iOS devices (`PlatformConstraintViolation` 403). Recommends Phase 1 PDF ingestion or Phase 2 1-Tap soft pull.
- **DPDP Opt-In Requirement**: SMS or Email parsing strictly requires affirmative opt-in consent.
- **Indian Data Sovereignty**: Restricts operations to Indian cloud regions (`ap-south-1` / Azure Central India).
- **Indian Comma Currency Formatter (`src/currency_formatter.py`)**:
  - `₹20,000` (thousands)
  - `₹1,50,000` (lakhs)
  - `₹12,00,000` (tens of lakhs)
  - `₹1,00,00,000` (crores)

---

## Automated Test Suite (Phases 1 through 6)

All 98 unit, integration, and release-gate criteria tests pass cleanly in ~1.5 seconds:

```bash
python -m pytest tests/ -v
```

```
tests/test_auth_and_guest_middleware.py (7 passed)
tests/test_consent_ledger.py (3 passed)
tests/test_crypto.py (5 passed)
tests/test_dual_path_and_throttle.py (5 passed)
tests/test_edge_pii_and_header_scrambler.py (8 passed)
tests/test_models_and_schema.py (5 passed)
tests/test_phase3_cibil_ingestion.py (6 passed)
  - TC-PROF-CIB-01: Official CIBIL PDF Upload, Volatile Decryption, Anchor Oldest Card & Cross-Module Hydration
  - TC-PROF-CIB-03: DPDP Consent, Password Handling, Progressive Fields & Guest Manual Score Zero-Write
tests/test_phase4_calculation_engines.py (12 passed)
  - Utilization Boundary Tests (30.00%, 30.01%, 50.00%, 50.01%) & Zone Transitions
  - Mid-Cycle Prepayment Trigger (Spend > 30% Limit, Cycle Day - 3)
  - Safe Card Closure Guardrail & Oldest Anchor Card Preservation
  - MAD Compounding Simulation (42% APR + 18% GST), 60-Month Cap & Cost Multiplier vs TAD
  - Points-to-Luxury Multiplier & Effective Return Rate (ERR%)
  - Kiwi Neon Breakeven Verification (₹999 fee vs ₹1.5L UPI spend threshold)
  - Relationship vs Spend-Based Fee Waiver Evaluation
  - Net ROI Suppression Rule (NetROI <= 0 blocked)
  - Devaluation Event Matcher against Held Cards
  - New Card Launch Inquiry Guardrail (recent_hard_inquiries_6m < 2 & NetROI > 0)
  - Diagnostic SLA Latency Verification (< 2,500ms execution)
tests/test_phase5_tab4b_orchestrator.py (14 passed)
  - TC-CC-001: Onboarding Gate & Conviction Table Dynamic Scaling (Tier 1-5, English & Hindi Sanity Rules)
  - TC-CC-001: Guest Mode Zero-Write Sanity Pledge Acknowledgment
  - TC-CC-001: Invalid Pledge Version Rejection (400 Bad Request)
  - TC-CC-002: Holdings Sync & Redis Cache Invalidation (user:cc_diag purge)
  - TC-CC-002: Catalog Search Autocomplete & 6-Hour Cache Lookup
  - TC-CC-003: MAD Debt-Trap Calculator (50,000 INR, 42% APR, 60m Cap, TAD Cost: 0)
  - TC-CC-004: Full Tab 4B Analyze Pipeline (PII Check, Deterministic Math, Synthesis, 30m Redis Cache)
  - TC-CC-004: Guest Mode Analyze Zero Persistent Writes
  - TC-CC-009: Gate 1 Utilization Guardrail & Zone Mismatch Auto-Repair (S2 Alert)
  - TC-CC-009: Gate 2 Mandatory RuPay UPI Card Presence & Verification
  - TC-CC-009: Gate 3 Catalog Grounding (Purge Hallucinated Card IDs)
  - TC-CC-009: Gate 4 Anchor Card & Safe-Closure Lock (oldest card CONSIDER_CLOSE blocked)
  - TC-CC-009: Gate 5 PII & Retired Brand Leak Kill-Switch (PAN, Phone, Email, 16-Digit Card, Retired Brands -> S1 Alert)
  - Diagnostic SLA Latency Verification (< 2,500ms execution)
tests/test_phase6_qa_verification_matrix.py (19 passed)
  - Indian Comma Currency Formatter (₹20,000, ₹1,50,000, ₹12,00,000)
  - Platform Constraints: iOS SMS Sandbox Protection, Opt-in DPDP Consent & Indian Cloud Sovereignty
  - Institutional Data Bank One-Way Cohort ETL (Zero Identity Links Verification)
  - TC-PROF-CIB-01: Official CIBIL PDF Upload Ingestion & Cross-Module Hydration
  - TC-PROF-CIB-02: 1-Tap 3PP Bureau Soft-Pull Rail, OTP Verification & 90-Day Rate Limit Throttle
  - TC-PROF-CIB-03: Progressive Profiling & Manual Score Input (Guest Zero-Write)
  - TC-CC-001: Onboarding Gate, Conviction Table & 5 Sanity Rules in EN and HI
  - TC-CC-002: Holdings Sync & Mandatory RuPay UPI Recommendation
  - TC-CC-003: Utilization Guardrails & MAD Debt-Trap Calculator
  - TC-CC-004: Mid-Cycle Prepayment Advice Trigger
  - TC-CC-005: Exact Utilization Boundaries (30.00%, 30.01%, 50.00%, 50.01%)
  - TC-CC-006: Blank Portfolio (New-to-Credit) State & Secured Starter Card
  - TC-CC-007: Kiwi RuPay UPI Breakeven Math (Boosted Neon vs LTF)
  - TC-CC-008: Fee Waiver Engine & Spend Milestones
  - TC-CC-009: Mandatory 5-Gate Post-LLM Compliance & Output Linter (S1 & S2 Alerts)
  - TC-CC-010: Tier 4 HNI & Tier 5 UHNI Luxury Points Transfer Math
  - TC-CC-011: Safe Closure & Anchor Card Protection Guardrails
  - EN / HI Localization Parity Verification
  - Sub-2,500ms Diagnostic SLA Verification
tests/test_pii_scrubber.py (10 passed)
tests/test_redis_cache.py (4 passed)

======================== 98 passed, 1 warning in 1.45s ========================

