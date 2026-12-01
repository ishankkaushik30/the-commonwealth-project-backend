"""
The Wealth Project - Locale Negotiation Engine (Accept-Language: en | hi)
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Authentication, Locale & Guest Mode Middleware (Section 8)
"""

from typing import Optional, Set

SUPPORTED_LOCALES: Set[str] = {"en", "hi"}
DEFAULT_LOCALE: str = "en"


def parse_accept_language(header_value: Optional[str]) -> str:
    """
    Parses and validates the Accept-Language HTTP header against supported Indian locales ('en' | 'hi').
    Handles RFC 9110 language tags, q-factors, and regional subtags (e.g., 'hi-IN', 'en-GB').
    Falls back to 'en' when absent, invalid, or unsupported.
    """
    if not header_value or not header_value.strip():
        return DEFAULT_LOCALE

    # Clean and split comma-separated language ranges
    raw_ranges = header_value.strip().split(",")
    parsed_preferences = []

    for item in raw_ranges:
        item = item.strip()
        if not item:
            continue
        parts = item.split(";")
        tag = parts[0].strip().lower()
        q_value = 1.0
        if len(parts) > 1:
            for param in parts[1:]:
                param = param.strip()
                if param.startswith("q="):
                    try:
                        q_value = float(param[2:])
                    except ValueError:
                        q_value = 0.0
        # Extract primary language subtag (e.g. 'hi-in' -> 'hi', 'en-us' -> 'en')
        primary_lang = tag.split("-")[0].strip()
        parsed_preferences.append((primary_lang, q_value))

    # Sort by quality factor descending
    parsed_preferences.sort(key=lambda x: x[1], reverse=True)

    for lang, q in parsed_preferences:
        if q > 0 and lang in SUPPORTED_LOCALES:
            return lang

    return DEFAULT_LOCALE
