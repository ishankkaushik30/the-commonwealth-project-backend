"""
The Wealth Project - Edge PII Scrubber Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & Edge PII Pipeline
"""

import re
from typing import Any, Dict, List, Optional, Tuple, Union


# ==============================================================================
# PII REGULAR EXPRESSION PATTERNS (INDIA SPECIFIC)
# ==============================================================================

# Indian Income Tax Permanent Account Number (PAN): 5 letters, 4 digits, 1 letter
PAN_PATTERN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b", re.IGNORECASE)

# Standard Email Addresses (RFC 5322 compatible regex)
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b"
)

# Indian Mobile Phone Numbers: +91 / 91 / 0 prefix optional, followed by 10 digits starting 6,7,8,9
INDIAN_PHONE_PATTERN = re.compile(
    r"(?:(?:\+91|91|0)[\s\-]?)?[6789]\d{9}\b"
)

# Card Numbers (13 to 19 digits, with optional spaces or dashes)
CARD_PATTERN = re.compile(
    r"\b(?:\d{4}[\s\-]?){3}\d{4}\b|\b\d{15,19}\b"
)

# Bank Account Numbers: typically 9 to 18 digits preceded by common bank identifiers
BANK_ACCOUNT_PATTERN = re.compile(
    r"(?i)\b(?:a/c(?:\s*no\.?)?|acct(?:\s*no\.?)?|account(?:\s*number|\s*no\.?)?|ac\s*no\.?)\s*[:#\-]?\s*([0-9]{9,18})\b"
)

# Standalone 11-18 digit numbers that resemble full account numbers (non-phone)
STANDALONE_ACCOUNT_PATTERN = re.compile(
    r"\b(?<!\+)(?<!91)(?!000000)\d{11,18}\b"
)

# Date of Birth patterns: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, or textual forms like "15 Jan 1990"
DOB_PATTERN = re.compile(
    r"\b(?:(?:19|20)\d{2}[-/](?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12]\d|3[01]))\b|"
    r"\b(?:(?:0[1-9]|[12]\d|3[01])[-/.](?:0[1-9]|1[0-2])[-/.](?:19|20)\d{2})\b|"
    r"\b(?:(?:0[1-9]|[12]\d|3[01])\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+(?:19|20)\d{2})\b",
    re.IGNORECASE
)

# Explicit Name labeling patterns: "Name: John Doe", "Dear Rajesh Sharma", "Cardholder: Jane Doe"
NAME_LABEL_PATTERN = re.compile(
    r"(?i)\b(?:dear|name\s*[:\-]|cardholder(?:\s*name)?\s*[:\-]|customer\s*name\s*[:\-])\s+([A-Za-z]{2,25}(?:\s+[A-Za-z]{2,25}){1,3})\b"
)

# Blacklisted PII field keys in dictionaries/JSON
DISALLOWED_PII_KEYS = {
    "name", "full_name", "first_name", "last_name", "customer_name", "cardholder_name",
    "account_holder", "account_holder_name", "holder_name",
    "pan", "pan_number", "pan_no", "dob", "date_of_birth", "birth_date",
    "mobile", "phone", "phone_number", "mobile_no", "email", "email_address",
    "card_number", "card_no", "cvv", "expiry", "account_number", "acc_no",
    "raw_sms", "raw_email", "sms_body", "email_body", "raw_text", "message_body"
}


def luhn_checksum(card_number_str: str) -> bool:
    """Verifies Luhn (mod 10) checksum for payment card validation."""
    digits = [int(c) for c in card_number_str if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    checksum = sum(odd_digits)
    for d in even_digits:
        checksum += sum(divmod(d * 2, 10))
    return checksum % 10 == 0


class EdgePiiScrubber:
    """
    Edge PII Scrubber strictly executing before any data reaches credit_diagnostics or AI/LLMs.
    Strips names, PANs, DOBs, mobile numbers, emails, card numbers, accounts, and raw texts.
    """

    REPLACEMENT_PAN = "[REDACTED_PAN]"
    REPLACEMENT_PHONE = "[REDACTED_PHONE]"
    REPLACEMENT_EMAIL = "[REDACTED_EMAIL]"
    REPLACEMENT_CARD = "[REDACTED_CARD_NUMBER]"
    REPLACEMENT_ACCOUNT = "[REDACTED_ACCOUNT_NUMBER]"
    REPLACEMENT_DOB = "[REDACTED_DOB]"
    REPLACEMENT_NAME = "[REDACTED_NAME]"
    REPLACEMENT_RAW = "[REDACTED_RAW_CONTENT]"

    @classmethod
    def scrub_text(cls, text: str) -> str:
        """
        Deep regex scrub of a raw text string, replacing all PII occurrences.
        """
        if not text or not isinstance(text, str):
            return text

        scrubbed = text

        # 1. Redact Explicit Name labels
        scrubbed = NAME_LABEL_PATTERN.sub(
            lambda m: m.group(0).replace(m.group(1), cls.REPLACEMENT_NAME),
            scrubbed
        )

        # 2. Redact Email Addresses
        scrubbed = EMAIL_PATTERN.sub(cls.REPLACEMENT_EMAIL, scrubbed)

        # 3. Redact PAN numbers
        scrubbed = PAN_PATTERN.sub(cls.REPLACEMENT_PAN, scrubbed)

        # 4. Redact Credit Card Numbers (validating Luhn or formatted pattern)
        def _card_replacer(match):
            matched_str = match.group(0)
            clean_digits = re.sub(r"\D", "", matched_str)
            # If passes Luhn or matches 16-digit structure, redact as card
            if luhn_checksum(clean_digits) or len(clean_digits) == 16:
                return cls.REPLACEMENT_CARD
            return matched_str

        scrubbed = CARD_PATTERN.sub(_card_replacer, scrubbed)

        # 5. Redact Bank Account Numbers with context
        scrubbed = BANK_ACCOUNT_PATTERN.sub(
            lambda m: m.group(0).replace(m.group(1), cls.REPLACEMENT_ACCOUNT),
            scrubbed
        )

        # 6. Redact Indian Mobile Numbers
        scrubbed = INDIAN_PHONE_PATTERN.sub(cls.REPLACEMENT_PHONE, scrubbed)

        # 7. Redact Dates of Birth
        scrubbed = DOB_PATTERN.sub(cls.REPLACEMENT_DOB, scrubbed)

        # 8. Redact remaining standalone long account digits
        scrubbed = STANDALONE_ACCOUNT_PATTERN.sub(cls.REPLACEMENT_ACCOUNT, scrubbed)

        return scrubbed

    SAFE_FIELD_KEYS = {
        "opened_month_year", "generated_at", "created_at", "updated_at",
        "fetched_at", "expires_at", "next_api_refresh_at", "sanctioned_date",
        "snapshot_month", "billing_cycle_day"
    }

    @classmethod
    def scrub_dict(cls, data: Any, parent_key: Optional[str] = None) -> Any:
        """
        Recursively scrubs dictionaries, lists, and nested objects.
        Drops prohibited PII keys and scrubs string values (preserving safe non-PII dates).
        """
        if isinstance(data, dict):
            scrubbed_dict: Dict[str, Any] = {}
            for k, v in data.items():
                lower_k = str(k).lower().strip()
                if lower_k in DISALLOWED_PII_KEYS:
                    # Drop or sanitize blacklisted PII fields completely
                    continue
                scrubbed_dict[k] = cls.scrub_dict(v, parent_key=lower_k)
            return scrubbed_dict
        elif isinstance(data, list):
            return [cls.scrub_dict(item, parent_key=parent_key) for item in data]
        elif isinstance(data, str):
            if parent_key in cls.SAFE_FIELD_KEYS:
                return data
            return cls.scrub_text(data)
        else:
            return data

    @classmethod
    def sanitize_raw_communication(
        cls,
        raw_text: str,
        extracted_diagnostics: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Sanitizes raw SMS or email artifacts.
        Completely strips the raw message body and retains only safe, structured
        financial telemetry (e.g., amount, merchant, txn_type) for credit_diagnostics.
        """
        safe_payload = cls.scrub_dict(extracted_diagnostics or {})
        # Ensure raw text is never forwarded to credit_diagnostics or AI models
        safe_payload.pop("raw_text", None)
        safe_payload.pop("sms_body", None)
        safe_payload.pop("email_body", None)
        return safe_payload
