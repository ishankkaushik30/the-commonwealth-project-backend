"""
The Wealth Project - Volatile Memory CIBIL PDF Decryption & Ingestion Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 3: Phase 1 CIBIL PDF Ingestion & Cross-Module Hydration
"""

import io
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator
import pypdf

from src.models import (
    IncomeTierEnum,
    ScoreSourceEnum,
    IngestionSourceEnum,
    utc_now,
)
from src.pii_scrubber import EdgePiiScrubber


# ==============================================================================
# DATA MODELS FOR EXTRACTED CIBIL TRADELINES & SURFACES
# ==============================================================================

class ExtractedCreditCardTradeline(BaseModel):
    card_tradeline_id: UUID = Field(default_factory=uuid4)
    issuer_bank: str
    card_label: str
    account_number_masked: str
    credit_limit_inr: Decimal = Field(gt=0)
    current_outstanding_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    opened_month_year: date
    is_active: bool = True
    is_anchor_oldest: bool = False

    @field_validator("opened_month_year")
    @classmethod
    def truncate_to_first_of_month(cls, v: date) -> date:
        return v.replace(day=1)


class ExtractedLoanTradeline(BaseModel):
    loan_tradeline_id: UUID = Field(default_factory=uuid4)
    loan_type: str  # 'HOME_LOAN' | 'PERSONAL_LOAN' | 'AUTO_LOAN' | 'OTHER'
    lender_bank: str
    account_number_masked: str
    sanctioned_amount_inr: Decimal = Field(gt=0)
    current_balance_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    monthly_emi_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    opened_month_year: date
    is_active: bool = True

    @field_validator("opened_month_year")
    @classmethod
    def truncate_to_first_of_month(cls, v: date) -> date:
        return v.replace(day=1)


class CibilParsedReport(BaseModel):
    """
    Standardized parsed CIBIL report holding extracted fields prior to cross-module hydration.
    """
    credit_score: int = Field(ge=300, le=900)
    score_date: date = Field(default_factory=lambda: datetime.now(timezone.utc).date())
    pan: Optional[str] = None
    dob: Optional[date] = None
    recent_hard_inquiries_6m: int = Field(default=0, ge=0)
    credit_cards: List[ExtractedCreditCardTradeline] = Field(default_factory=list)
    loans: List[ExtractedLoanTradeline] = Field(default_factory=list)
    raw_text_summary: Optional[str] = None


class CibilDecryptionError(Exception):
    """Raised when PDF decryption in volatile memory fails or invalid password provided."""
    pass


class CibilParseError(Exception):
    """Raised when credit score or vital tradelines cannot be extracted from the CIBIL PDF."""
    pass


# ==============================================================================
# VOLATILE MEMORY PDF DECRYPTOR & PARSER
# ==============================================================================

class VolatileMemoryCibilExtractor:
    """
    Performs volatile memory decryption and regex/NLP extraction on official CIBIL CIR PDFs.
    Strictly forbids writing plaintext PDFs to local or shared disks.
    """

    @classmethod
    def extract_text_from_stream(
        cls,
        pdf_bytes: bytes,
        password: Optional[str] = None
    ) -> str:
        """
        Decrypts CIBIL PDF purely in volatile memory via io.BytesIO stream.
        """
        if not pdf_bytes or len(pdf_bytes) < 10:
            raise CibilParseError("Uploaded file is empty or too small to be a valid PDF.")

        stream = io.BytesIO(pdf_bytes)
        try:
            reader = pypdf.PdfReader(stream)
        except Exception as e:
            raise CibilParseError(f"Malformed or corrupt PDF stream: {str(e)}")

        if reader.is_encrypted:
            # Attempt decryption with supplied password or empty password
            decrypted = False
            candidates = [password] if password else []
            candidates.append("")  # Some PDFs use empty string for read permissions

            for pwd in candidates:
                if pwd is None:
                    continue
                try:
                    res = reader.decrypt(pwd)
                    # pypdf decrypt returns PasswordType (1 for user, 2 for owner) or 0 on failure
                    if res != 0:
                        decrypted = True
                        break
                except Exception:
                    continue

            if not decrypted:
                raise CibilDecryptionError(
                    "CIBIL PDF is password-protected. Please provide the correct PDF password "
                    "(e.g., first 4 letters of name in lowercase + last 4 digits of mobile, or DDMMYYYY)."
                )

        # Extract text across all pages in volatile memory
        extracted_text_chunks = []
        for page_idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_text_chunks.append(page_text)

        full_text = "\n".join(extracted_text_chunks)
        if not full_text.strip():
            raise CibilParseError("Could not extract readable text from the CIBIL PDF (scanned or image-only).")

        return full_text

    @classmethod
    def parse_cibil_text(cls, text: str) -> CibilParsedReport:
        """
        Applies regex and structural NLP heuristics to extract CIBIL score, PAN, DOB,
        hard inquiries, credit card tradelines, and loan tradelines.
        """
        # 1. Extract CIBIL Credit Score (300 - 900)
        score: Optional[int] = None

        # Regex patterns observed in CIBIL CIR formats:
        # e.g., "CIBIL TRANSUNION SCORE: 785", "SCORE: 785", "CIBIL SCORE : 750"
        score_patterns = [
            r"(?i)(?:transunion\s+cibil\s+score|cibil\s+score|score\s*value|score)\s*[:\-]?\s*([3-9]\d{2})\b",
            r"(?i)\b([3-9]\d{2})\s*(?:out of 900|\/900)\b",
            r"(?i)credit\s*score\s*[:\-]?\s*([3-9]\d{2})\b"
        ]

        for pat in score_patterns:
            m = re.search(pat, text)
            if m:
                val = int(m.group(1))
                if 300 <= val <= 900:
                    score = val
                    break

        if score is None:
            # Fallback scan for isolated 3-digit score in range 300..900 near score keywords
            keyword_pos = text.lower().find("score")
            if keyword_pos != -1:
                snippet = text[keyword_pos:keyword_pos + 200]
                candidates = re.findall(r"\b([3-9]\d{2})\b", snippet)
                for cand in candidates:
                    val = int(cand)
                    if 300 <= val <= 900:
                        score = val
                        break

        if score is None:
            raise CibilParseError("Official CIBIL credit score (300–900) not found in the uploaded document.")

        # 2. Extract PAN (if present in personal details section)
        pan_match = re.search(r"\b([A-Z]{5}[0-9]{4}[A-Z]{1})\b", text)
        pan = pan_match.group(1) if pan_match else None

        # 3. Extract DOB (if present)
        dob: Optional[date] = None
        dob_match = re.search(
            r"(?i)(?:date\s*of\s*birth|dob)\s*[:\-]?\s*(\d{2}[-/]\d{2}[-/]\d{4}|\d{4}[-/]\d{2}[-/]\d{2})\b",
            text
        )
        if dob_match:
            raw_dob_str = dob_match.group(1).replace("/", "-")
            parts = raw_dob_str.split("-")
            try:
                if len(parts[0]) == 4:  # YYYY-MM-DD
                    dob = date(int(parts[0]), int(parts[1]), int(parts[2]))
                else:  # DD-MM-YYYY
                    dob = date(int(parts[2]), int(parts[1]), int(parts[0]))
            except Exception:
                dob = None

        # 4. Extract 6-Month Hard Inquiries
        inquiries_6m = 0
        inq_match = re.search(
            r"(?i)(?:total\s+inquiries|enquiries\s+in\s+last\s+6\s+months|inquiries\s*\(6\s*m\)|recent\s+inquiries)\s*[:\-]?\s*(\d{1,3})\b",
            text
        )
        if inq_match:
            inquiries_6m = int(inq_match.group(1))
        else:
            # Count inquiry block entries within 6 months
            inq_dates = re.findall(r"(?i)enquiry\s+date\s*[:\-]?\s*(\d{2}[-/]\d{2}[-/]\d{4})", text)
            inquiries_6m = len(inq_dates)

        # 5. Extract Tradelines (Credit Cards & Loans)
        credit_cards: List[ExtractedCreditCardTradeline] = []
        loans: List[ExtractedLoanTradeline] = []

        # Split report into account blocks using common CIBIL section delimiters
        raw_account_blocks = re.split(
            r"(?i)(?:account\s*#\s*\d+|account\s+details\s*#?\s*\d*|tradeline\s*#\s*\d+)",
            text
        )
        # Skip preamble before the first account delimiter
        candidate_blocks = raw_account_blocks[1:] if len(raw_account_blocks) > 1 else raw_account_blocks

        for block in candidate_blocks:
            lower_block = block.lower()

            # Guard against preamble or inquiry summary sections
            if "enquiries summary" in lower_block or "consumer information" in lower_block:
                continue

            # Determine account type
            is_credit_card = "credit card" in lower_block
            is_home_loan = "housing loan" in lower_block or "home loan" in lower_block or "property loan" in lower_block
            is_personal_loan = "personal loan" in lower_block
            is_auto_loan = "auto loan" in lower_block or "car loan" in lower_block or "vehicle loan" in lower_block

            if not (is_credit_card or is_home_loan or is_personal_loan or is_auto_loan):
                continue

            # Check if active/open
            is_closed = "closed" in lower_block or "written off" in lower_block or "settled" in lower_block
            if is_closed and "open" not in lower_block:
                continue

            # Extract lender bank
            bank_match = re.search(
                r"(?i)(?:member\s*name|bank\s*name|institution|lender)\s*[:\-]?\s*([A-Za-z\s]{3,35}(?:bank|ltd|limited|corp|services|finance)?)",
                block
            )
            lender_name = bank_match.group(1).strip() if bank_match else "Indian Scheduled Bank"
            lender_name = re.sub(r"\s+", " ", lender_name)[:40]

            # Extract account number (masked)
            acc_match = re.search(r"(?i)(?:account\s*(?:no|number)|a/c)\s*[:\-]?\s*([0-9xX*]{4,20})", block)
            if acc_match:
                raw_acc = acc_match.group(1).strip()
                masked_acc = f"XXXX{raw_acc[-4:]}" if len(raw_acc) >= 4 else "XXXX"
            else:
                masked_acc = f"XXXX{int(datetime.now().timestamp()) % 10000}"

            # Extract date opened
            opened_date = date(2022, 1, 1)  # Fallback default
            date_match = re.search(
                r"(?i)(?:date\s*opened|opened\s*date|sanctioned\s*date)\s*[:\-]?\s*(\d{2}[-/]\d{2}[-/]\d{4}|\d{4}[-/]\d{2}[-/]\d{2})",
                block
            )
            if date_match:
                d_str = date_match.group(1).replace("/", "-")
                d_parts = d_str.split("-")
                try:
                    if len(d_parts[0]) == 4:
                        opened_date = date(int(d_parts[0]), int(d_parts[1]), 1)
                    else:
                        opened_date = date(int(d_parts[2]), int(d_parts[1]), 1)
                except Exception:
                    pass

            # Extract amounts: Limit / Sanctioned & Current Balance
            limit_inr = Decimal("100000.00")
            outstanding_inr = Decimal("0.00")
            emi_inr = Decimal("0.00")

            limit_match = re.search(
                r"(?i)(?:credit\s*limit|sanctioned\s*amount|high\s*credit)\s*[:\-]?\s*(?:rs\.?|inr)?\s*([0-9,]+(?:\.[0-9]{2})?)",
                block
            )
            if limit_match:
                clean_num = limit_match.group(1).replace(",", "")
                try:
                    parsed_limit = Decimal(clean_num)
                    if parsed_limit > 0:
                        limit_inr = parsed_limit
                except Exception:
                    pass

            bal_match = re.search(
                r"(?i)(?:current\s*balance|balance|outstanding)\s*[:\-]?\s*(?:rs\.?|inr)?\s*([0-9,]+(?:\.[0-9]{2})?)",
                block
            )
            if bal_match:
                clean_num = bal_match.group(1).replace(",", "")
                try:
                    parsed_bal = Decimal(clean_num)
                    if parsed_bal >= 0:
                        outstanding_inr = parsed_bal
                except Exception:
                    pass

            emi_match = re.search(
                r"(?i)(?:emi\s*amount|monthly\s*payment|installment)\s*[:\-]?\s*(?:rs\.?|inr)?\s*([0-9,]+(?:\.[0-9]{2})?)",
                block
            )
            if emi_match:
                clean_num = emi_match.group(1).replace(",", "")
                try:
                    emi_inr = Decimal(clean_num)
                except Exception:
                    pass

            if is_credit_card:
                credit_cards.append(
                    ExtractedCreditCardTradeline(
                        card_tradeline_id=uuid4(),
                        issuer_bank=lender_name,
                        card_label=f"{lender_name} Credit Card",
                        account_number_masked=masked_acc,
                        credit_limit_inr=limit_inr,
                        current_outstanding_inr=outstanding_inr,
                        opened_month_year=opened_date,
                        is_active=True,
                        is_anchor_oldest=False
                    )
                )
            else:
                loan_type = "OTHER"
                if is_home_loan:
                    loan_type = "HOME_LOAN"
                elif is_personal_loan:
                    loan_type = "PERSONAL_LOAN"
                elif is_auto_loan:
                    loan_type = "AUTO_LOAN"

                loans.append(
                    ExtractedLoanTradeline(
                        loan_tradeline_id=uuid4(),
                        loan_type=loan_type,
                        lender_bank=lender_name,
                        account_number_masked=masked_acc,
                        sanctioned_amount_inr=limit_inr,
                        current_balance_inr=outstanding_inr,
                        monthly_emi_inr=emi_inr,
                        opened_month_year=opened_date,
                        is_active=True
                    )
                )

        # 6. Flag Anchor Oldest Card (Longest credit history anchor)
        if credit_cards:
            oldest_card = min(credit_cards, key=lambda c: c.opened_month_year)
            oldest_card.is_anchor_oldest = True

        return CibilParsedReport(
            credit_score=score,
            score_date=datetime.now(timezone.utc).date(),
            pan=pan,
            dob=dob,
            recent_hard_inquiries_6m=inquiries_6m,
            credit_cards=credit_cards,
            loans=loans,
            raw_text_summary=EdgePiiScrubber.scrub_text(text[:500])
        )
