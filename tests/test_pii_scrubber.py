"""
Unit tests for Edge PII Scrubber Engine.
Phase 1: Foundation, Indian Data Sovereignty & Edge PII Pipeline
Parent Legal Entity: J Qube Innovations Private Limited
"""

from src.pii_scrubber import EdgePiiScrubber, luhn_checksum


def test_luhn_checksum():
    # Valid test card numbers
    assert luhn_checksum("4532015112830366") is True
    assert luhn_checksum("4532-0151-1283-0366") is True
    # Invalid card number
    assert luhn_checksum("4532015112830367") is False


def test_edge_scrubber_pan_numbers():
    text = "User submitted PAN ABCDE1234F for bureau verification."
    scrubbed = EdgePiiScrubber.scrub_text(text)
    assert "ABCDE1234F" not in scrubbed
    assert "[REDACTED_PAN]" in scrubbed


def test_edge_scrubber_indian_mobile():
    phone_samples = [
        "Reach me at +91 9876543210 immediately.",
        "Mobile: 919876543210 or 09876543210",
        "Direct line 8123456789."
    ]
    for sample in phone_samples:
        scrubbed = EdgePiiScrubber.scrub_text(sample)
        assert "[REDACTED_PHONE]" in scrubbed
        assert "9876543210" not in scrubbed
        assert "8123456789" not in scrubbed


def test_edge_scrubber_emails():
    text = "Send statement to ishan.sharma@example.com or support@bank.in"
    scrubbed = EdgePiiScrubber.scrub_text(text)
    assert "ishan.sharma@example.com" not in scrubbed
    assert "support@bank.in" not in scrubbed
    assert "[REDACTED_EMAIL]" in scrubbed


def test_edge_scrubber_credit_card_numbers():
    text = "Charged INR 4500 to card 4532 0151 1283 0366 at Amazon India."
    scrubbed = EdgePiiScrubber.scrub_text(text)
    assert "4532 0151 1283 0366" not in scrubbed
    assert "[REDACTED_CARD_NUMBER]" in scrubbed


def test_edge_scrubber_bank_accounts():
    text = "Salary credited to A/C No: 50100234567891 at HDFC Bank."
    scrubbed = EdgePiiScrubber.scrub_text(text)
    assert "50100234567891" not in scrubbed
    assert "[REDACTED_ACCOUNT_NUMBER]" in scrubbed


def test_edge_scrubber_dob():
    dob_samples = [
        "Born on 1990-05-15 in Delhi.",
        "Date of Birth: 24/11/1988",
        "DOB is 12 Oct 1995"
    ]
    for sample in dob_samples:
        scrubbed = EdgePiiScrubber.scrub_text(sample)
        assert "[REDACTED_DOB]" in scrubbed
        assert "1990-05-15" not in scrubbed
        assert "24/11/1988" not in scrubbed


def test_edge_scrubber_names():
    text = "Dear Rajesh Kumar, your credit report is ready."
    scrubbed = EdgePiiScrubber.scrub_text(text)
    assert "Rajesh Kumar" not in scrubbed
    assert "[REDACTED_NAME]" in scrubbed


def test_edge_scrubber_deep_dictionary():
    payload = {
        "full_name": "Ishan Sharma",
        "pan": "ABCDE1234F",
        "mobile": "+919876543210",
        "email": "test@domain.com",
        "account_info": {
            "bank": "ICICI",
            "acc_no": "123456789012",
            "notes": "Contact user at 9876543210 regarding card 4532015112830366"
        },
        "spend_profile": {
            "dining_monthly_inr": 12000.0,
            "fuel_monthly_inr": 4500.0
        }
    }
    
    sanitized = EdgePiiScrubber.scrub_dict(payload)
    
    # Prohibited keys removed
    assert "full_name" not in sanitized
    assert "pan" not in sanitized
    assert "mobile" not in sanitized
    assert "email" not in sanitized
    assert "acc_no" not in sanitized["account_info"]
    
    # Nested strings scrubbed
    assert "[REDACTED_PHONE]" in sanitized["account_info"]["notes"]
    assert "[REDACTED_CARD_NUMBER]" in sanitized["account_info"]["notes"]
    
    # Safe financial analytics retained
    assert sanitized["spend_profile"]["dining_monthly_inr"] == 12000.0
    assert sanitized["spend_profile"]["fuel_monthly_inr"] == 4500.0


def test_edge_scrubber_raw_communication_sanitization():
    raw_sms = "Dear Customer, INR 2,499.00 spent on your Card ending 4012 at FLIPKART on 23-Nov-26. Bal: 45,000."
    telemetry = {
        "merchant": "FLIPKART",
        "amount": 2499.00,
        "category": "SHOPPING",
        "raw_text": raw_sms
    }
    
    safe_data = EdgePiiScrubber.sanitize_raw_communication(raw_sms, telemetry)
    assert "raw_text" not in safe_data
    assert safe_data["merchant"] == "FLIPKART"
    assert safe_data["amount"] == 2499.00
