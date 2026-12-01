"""
Phase 2 Unit Tests: Edge PII Scrubber & Header Scrambler
Parent Legal Entity: J Qube Innovations Private Limited
"""

from src.header_scrambler import EdgeHeaderScrambler
from src.pii_scrubber import EdgePiiScrubber


def test_edge_scrubber_pan_variants():
    pan_cases = [
        ("My PAN is ABCDE1234F verified", "[REDACTED_PAN]"),
        ("PAN:BKZPK9876Q submitted", "[REDACTED_PAN]"),
        ("Lower case abcde1234f should scrub", "[REDACTED_PAN]")
    ]
    for text, expected_token in pan_cases:
        scrubbed = EdgePiiScrubber.scrub_text(text)
        assert expected_token in scrubbed
        assert "ABCDE1234F" not in scrubbed
        assert "BKZPK9876Q" not in scrubbed


def test_edge_scrubber_mobile_numbers():
    mobile_cases = [
        "Primary mobile is 9876543210 for OTP",
        "Call +91-9123456789 today",
        "SMS alert dispatched to 08987654321"
    ]
    for case in mobile_cases:
        scrubbed = EdgePiiScrubber.scrub_text(case)
        assert "[REDACTED_PHONE]" in scrubbed
        assert "9876543210" not in scrubbed
        assert "9123456789" not in scrubbed
        assert "8987654321" not in scrubbed


def test_edge_scrubber_email_addresses():
    emails = [
        "user.primary+credit@domain.co.in",
        "statement@hdfcbank.com",
        "alerts_in@icicibank.net"
    ]
    for email in emails:
        text = f"Notification forwarded to {email} successfully."
        scrubbed = EdgePiiScrubber.scrub_text(text)
        assert "[REDACTED_EMAIL]" in scrubbed
        assert email not in scrubbed


def test_edge_scrubber_card_numbers_and_accounts():
    # 16-digit card number with Luhn check
    card_text = "Transaction of INR 10,000 on card 4532-0151-1283-0366 at Croma."
    scrubbed_card = EdgePiiScrubber.scrub_text(card_text)
    assert "[REDACTED_CARD_NUMBER]" in scrubbed_card
    assert "4532" not in scrubbed_card

    # Bank Account numbers
    acc_text = "Funds debited from A/C No: 102938475612 at SBI."
    scrubbed_acc = EdgePiiScrubber.scrub_text(acc_text)
    assert "[REDACTED_ACCOUNT_NUMBER]" in scrubbed_acc
    assert "102938475612" not in scrubbed_acc


def test_edge_scrubber_dates_of_birth():
    dob_samples = [
        "DOB: 1988-12-05 verified",
        "Date of birth 24/07/1992 in records",
        "Born on 14 Jan 1985 in Mumbai"
    ]
    for sample in dob_samples:
        scrubbed = EdgePiiScrubber.scrub_text(sample)
        assert "[REDACTED_DOB]" in scrubbed
        assert "1988-12-05" not in scrubbed
        assert "24/07/1992" not in scrubbed


def test_edge_scrubber_raw_communication_purge():
    raw_sms = "Dear Customer, INR 5,499.00 spent on Card 4012 at AMAZON on 23-Nov-2026. Available limit: 1,45,000."
    diagnostics_input = {
        "merchant": "AMAZON",
        "amount": 5499.00,
        "raw_text": raw_sms,
        "sms_body": raw_sms,
        "account_holder": "Rajesh Sharma",
        "pan": "ABCDE1234F"
    }

    clean_telemetry = EdgePiiScrubber.sanitize_raw_communication(raw_sms, diagnostics_input)
    assert "raw_text" not in clean_telemetry
    assert "sms_body" not in clean_telemetry
    assert "account_holder" not in clean_telemetry
    assert "pan" not in clean_telemetry
    assert clean_telemetry["merchant"] == "AMAZON"
    assert clean_telemetry["amount"] == 5499.00


def test_header_scrambler_disallowed_headers():
    raw_headers = {
        "Host": "api.wealthproject.in",
        "User-Agent": "Mozilla/5.0",
        "X-User-Name": "Rajesh Kumar",
        "X-User-PAN": "ABCDE1234F",
        "X-User-Phone": "9876543210",
        "X-User-Email": "rajesh@example.com",
        "X-Raw-SMS": "Dear Rajesh, card spent 500",
        "X-Device-Id": "DEV_123456"
    }

    sanitized = EdgeHeaderScrambler.sanitize_headers(raw_headers)

    # Disallowed PII headers stripped
    assert "X-User-Name" not in sanitized
    assert "X-User-PAN" not in sanitized
    assert "X-User-Phone" not in sanitized
    assert "X-User-Email" not in sanitized
    assert "X-Raw-SMS" not in sanitized

    # Allowed technical headers retained
    assert sanitized["Host"] == "api.wealthproject.in"
    assert sanitized["X-Device-Id"] == "DEV_123456"


def test_header_scrambler_leak_headers():
    raw_headers = {
        "Referer": "https://wealthproject.in/onboarding?pan=ABCDE1234F&phone=9876543210",
        "User-Agent": "ClientApp/1.0 User:JohnDoe",
        "Host": "api.wealthproject.in"
    }

    sanitized = EdgeHeaderScrambler.sanitize_headers(raw_headers)

    # PII in Referer scrambled
    assert "ABCDE1234F" not in sanitized["Referer"]
    assert "9876543210" not in sanitized["Referer"]
    assert "[REDACTED_PAN]" in sanitized["Referer"]
    assert "[REDACTED_PHONE]" in sanitized["Referer"]
