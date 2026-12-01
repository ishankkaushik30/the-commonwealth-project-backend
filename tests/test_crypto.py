"""
Unit tests for VaultCryptoEngine, PanHasher, and IdentityTokenManager.
Phase 1: Foundation, Indian Data Sovereignty & Vault Security
Parent Legal Entity: J Qube Innovations Private Limited
"""

import pytest
import uuid
from cryptography.exceptions import InvalidTag
from src.crypto import VaultCryptoEngine, PanHasher, IdentityTokenManager


def test_aes_gcm_encrypt_decrypt():
    engine = VaultCryptoEngine()
    test_pan = "ABCDE1234F"
    encrypted = engine.encrypt(test_pan)
    assert isinstance(encrypted, bytes)
    assert len(encrypted) >= 28  # 12 nonce + 10 ciphertext + 16 tag
    
    decrypted = engine.decrypt_str(encrypted)
    assert decrypted == test_pan


def test_aes_gcm_tamper_detection():
    engine = VaultCryptoEngine()
    encrypted = engine.encrypt("SENSITIVE_PII_PAYLOAD")
    
    # Tamper with the ciphertext byte
    tampered = bytearray(encrypted)
    tampered[-1] ^= 0xFF
    
    with pytest.raises(InvalidTag):
        engine.decrypt(bytes(tampered))


def test_pan_hasher_normalization_and_hashing():
    hasher = PanHasher()
    
    # Valid PAN formatting and whitespace trimming
    raw_pan = " abcde1234f "
    hashed = hasher.hash_pan(raw_pan)
    assert len(hashed) == 64
    assert hashed.isalnum()
    
    # Same PAN yields deterministic identical hash
    assert hasher.hash_pan("ABCDE1234F") == hashed
    
    # Different PAN yields distinct hash
    assert hasher.hash_pan("BKZPK5432K") != hashed


def test_pan_hasher_invalid_format():
    hasher = PanHasher()
    invalid_pans = [
        "ABCD12345F",   # 4 letters, 5 digits
        "ABCDE12345",   # No trailing letter
        "12345ABCDE",   # Starts with digits
        "TOOLONGPAN123",
        "SHORT"
    ]
    for invalid_pan in invalid_pans:
        with pytest.raises(ValueError, match="Invalid Indian PAN format"):
            hasher.hash_pan(invalid_pan)


def test_identity_token_manager_pseudonymization():
    manager = IdentityTokenManager()
    user_id = uuid.uuid4()
    
    anon_token_1 = manager.generate_anon_token(user_id)
    anon_token_2 = manager.generate_anon_token(user_id)
    
    assert isinstance(anon_token_1, uuid.UUID)
    # One-way mapping is deterministic for same user_id
    assert anon_token_1 == anon_token_2
    
    # Different user_id gets distinct token
    other_user_id = uuid.uuid4()
    assert manager.generate_anon_token(other_user_id) != anon_token_1
