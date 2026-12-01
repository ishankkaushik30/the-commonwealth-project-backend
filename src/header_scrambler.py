"""
The Wealth Project - Edge Header Scrambler & PII Ingress Sanitizer
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Edge PII Scrubber, Header Scrambler & Dual-Path Routing (Sections 3.2 & 5.1)
"""

import re
from typing import Dict, List, Set, Tuple
from src.pii_scrubber import EdgePiiScrubber

# Headers that explicitly carry user identity or communication payloads and must be stripped/scrambled
DISALLOWED_PII_HEADERS: Set[str] = {
    "x-user-name",
    "x-full-name",
    "x-customer-name",
    "x-user-pan",
    "x-pan-number",
    "x-user-dob",
    "x-date-of-birth",
    "x-user-phone",
    "x-user-mobile",
    "x-user-email",
    "x-card-number",
    "x-card-digits",
    "x-account-number",
    "x-raw-sms",
    "x-sms-text",
    "x-raw-email",
    "x-email-body"
}

# Headers that may accidentally leak PII in URL parameters or query strings
POTENTIAL_LEAK_HEADERS: Set[str] = {
    "referer",
    "user-agent",
    "x-client-data",
    "x-device-info",
    "x-debug-user"
}


class EdgeHeaderScrambler:
    """
    Ingress header scrubber and scrambler executing at the API gateway perimeter.
    Ensures zero PII leakage via HTTP request headers.
    """

    @classmethod
    def sanitize_headers(cls, raw_headers: Dict[str, str]) -> Dict[str, str]:
        """
        Processes incoming HTTP headers:
        1. Strips all blacklisted PII header keys entirely.
        2. Deep-scrubs any values in diagnostic/telemetry headers containing PAN, phone, email, card digits, etc.
        """
        clean_headers: Dict[str, str] = {}

        for key, value in raw_headers.items():
            lower_key = key.lower().strip()

            # 1. Strip explicit PII headers completely
            if lower_key in DISALLOWED_PII_HEADERS:
                continue

            # 2. Inspect and scramble potential leak headers
            if lower_key in POTENTIAL_LEAK_HEADERS:
                clean_headers[key] = EdgePiiScrubber.scrub_text(value)
            else:
                clean_headers[key] = value

        return clean_headers

    @classmethod
    def contains_pii_headers(cls, raw_headers: Dict[str, str]) -> bool:
        """Checks if incoming headers contain disallowed PII keys."""
        for key in raw_headers.keys():
            if key.lower().strip() in DISALLOWED_PII_HEADERS:
                return True
        return False
