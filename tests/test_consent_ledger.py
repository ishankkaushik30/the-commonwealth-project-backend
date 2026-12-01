"""
Unit tests for DPDP Bureau Consent Ledger Service and IP Masking.
Phase 1: Foundation, Indian Data Sovereignty & Consent Ledger Pipeline
Parent Legal Entity: J Qube Innovations Private Limited
"""

import uuid
from datetime import datetime
from src.consent_ledger import BureauConsentLedgerService, mask_ip_address
from src.models import ConsentPurposeEnum


def test_ip_masking():
    # IPv4 /24 subnet masking
    assert mask_ip_address("203.0.113.195") == "203.0.113.0"
    assert mask_ip_address("103.21.244.15") == "103.21.244.0"
    assert mask_ip_address("192.168.1.100") == "192.168.1.0"
    
    # IPv6 /48 prefix masking
    ipv6_sample = "2001:0db8:85a3:0000:0000:8a2e:0370:7334"
    masked_v6 = mask_ip_address(ipv6_sample)
    assert masked_v6.startswith("2001:db8:85a3::")
    
    # None or empty
    assert mask_ip_address(None) is None
    assert mask_ip_address("") is None


def test_consent_ledger_record_and_lifecycle():
    service = BureauConsentLedgerService()
    user_id = uuid.uuid4()
    
    # 1. Record DPDP consent for CIBIL_PDF_PARSE
    consent_entry = service.record_consent(
        user_id=user_id,
        consent_purpose=ConsentPurposeEnum.CIBIL_PDF_PARSE,
        consent_text_version="v1.2.202611",
        consent_granted=True,
        client_ip="203.0.113.88"
    )
    
    assert consent_entry.user_id == user_id
    assert consent_entry.consent_purpose == ConsentPurposeEnum.CIBIL_PDF_PARSE
    assert consent_entry.consent_granted is True
    assert consent_entry.ip_address_masked == "203.0.113.0"
    assert consent_entry.revoked_at is None
    
    # Verify active consent status
    assert service.is_consent_active(user_id, ConsentPurposeEnum.CIBIL_PDF_PARSE) is True
    assert service.is_consent_active(user_id, ConsentPurposeEnum.CIBIL_PDF_PARSE, required_version="v1.2.202611") is True
    assert service.is_consent_active(user_id, ConsentPurposeEnum.CIBIL_PDF_PARSE, required_version="v2.0.0") is False
    assert service.is_consent_active(user_id, ConsentPurposeEnum.BUREAU_SOFT_PULL) is False
    
    # 2. Record consent for SMS_PARSE
    service.record_consent(
        user_id=user_id,
        consent_purpose="SMS_PARSE",
        consent_text_version="v1.0.202611",
        consent_granted=True,
        client_ip="103.21.244.15"
    )
    assert service.is_consent_active(user_id, "SMS_PARSE") is True
    
    # 3. Revoke CIBIL_PDF_PARSE consent
    revoked_list = service.revoke_consent(user_id, ConsentPurposeEnum.CIBIL_PDF_PARSE)
    assert len(revoked_list) == 1
    assert revoked_list[0].consent_granted is False
    assert revoked_list[0].revoked_at is not None
    
    # Check that CIBIL_PDF_PARSE is no longer active, but SMS_PARSE remains active
    assert service.is_consent_active(user_id, ConsentPurposeEnum.CIBIL_PDF_PARSE) is False
    assert service.is_consent_active(user_id, "SMS_PARSE") is True


def test_user_consent_audit_history():
    service = BureauConsentLedgerService()
    user_id = uuid.uuid4()
    
    service.record_consent(user_id, "BUREAU_SOFT_PULL", "v1.0")
    service.record_consent(user_id, "EMAIL_PARSE", "v1.0")
    service.revoke_consent(user_id, "BUREAU_SOFT_PULL")
    
    history = service.get_user_consent_history(user_id)
    assert len(history) == 2
