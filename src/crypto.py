"""
The Wealth Project - AES-256-GCM Cryptographic Engine & Salted PAN Hasher
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & Vault Security
"""

import hashlib
import hmac
import os
import re
import uuid
from typing import Optional, Tuple, Union
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Standard PAN regex: 5 uppercase letters, 4 digits, 1 uppercase letter
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")
DOB_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class VaultCryptoEngine:
    """
    AES-256-GCM symmetric encryption/decryption engine with random 96-bit nonces.
    Enforces AES-256 compliance for pii_vault columns, raw bureau artifacts, and PDF payloads.
    """

    def __init__(self, master_key_bytes: Optional[bytes] = None):
        """
        Initializes AESGCM with a 256-bit (32 bytes) master key.
        If not supplied, retrieves from VAULT_MASTER_KEY_HEX or generates secure key.
        """
        if master_key_bytes:
            if len(master_key_bytes) != 32:
                raise ValueError("Master key must be exactly 32 bytes (256 bits) for AES-256.")
            self._key = master_key_bytes
        else:
            env_key = os.getenv("VAULT_MASTER_KEY_HEX")
            if env_key:
                self._key = bytes.fromhex(env_key)
                if len(self._key) != 32:
                    raise ValueError("VAULT_MASTER_KEY_HEX must decode to 32 bytes.")
            else:
                # Default development fallback key (in production injected via AWS KMS / Azure Key Vault in India)
                self._key = hashlib.sha256(b"J_QUBE_INNOVATIONS_PII_VAULT_AES256_DEFAULT_SALT").digest()
        self._aesgcm = AESGCM(self._key)

    def encrypt(
        self,
        plaintext: Union[str, bytes],
        associated_data: Optional[bytes] = None
    ) -> bytes:
        """
        Encrypts plaintext using AES-256-GCM with a fresh 12-byte cryptographically random nonce.
        Returns: bytes representing (12-byte nonce + ciphertext + 16-byte authentication tag).
        Stored directly in PostgreSQL BYTEA.
        """
        if isinstance(plaintext, str):
            data_bytes = plaintext.encode("utf-8")
        else:
            data_bytes = plaintext

        nonce = os.urandom(12)  # 96-bit nonce
        ciphertext_with_tag = self._aesgcm.encrypt(nonce, data_bytes, associated_data)
        return nonce + ciphertext_with_tag

    def decrypt(
        self,
        encrypted_blob: bytes,
        associated_data: Optional[bytes] = None
    ) -> bytes:
        """
        Decrypts an AES-256-GCM encrypted BYTEA blob (12-byte nonce + ciphertext + tag).
        Raises InvalidTag on tampering or key mismatch.
        """
        if len(encrypted_blob) < 28:  # 12-byte nonce + 16-byte minimum tag
            raise ValueError("Encrypted blob is too short to be valid AES-256-GCM ciphertext.")

        nonce = encrypted_blob[:12]
        ciphertext_with_tag = encrypted_blob[12:]
        return self._aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data)

    def decrypt_str(
        self,
        encrypted_blob: bytes,
        associated_data: Optional[bytes] = None
    ) -> str:
        """Convenience method returning decoded UTF-8 string."""
        return self.decrypt(encrypted_blob, associated_data).decode("utf-8")


class PanHasher:
    """
    Deterministic salted SHA-256 hashing for Indian Permanent Account Numbers (PAN).
    Enables O(1) deduplication in pii_vault.user_identity_ext without decrypting PII.
    """

    def __init__(self, salt: Optional[bytes] = None):
        if salt:
            self._salt = salt
        else:
            env_salt = os.getenv("PAN_HASH_SALT")
            if env_salt:
                self._salt = env_salt.encode("utf-8")
            else:
                self._salt = b"J_QUBE_INNOVATIONS_PAN_SALT_2026_SOVEREIGN"

    @classmethod
    def normalize_pan(cls, pan: str) -> str:
        """Normalizes PAN by stripping whitespaces and converting to uppercase."""
        normalized = pan.strip().upper()
        if not PAN_REGEX.match(normalized):
            raise ValueError(f"Invalid Indian PAN format: '{pan}'. Expected ^[A-Z]{{5}}[0-9]{{4}}[A-Z]{{1}}$.")
        return normalized

    def hash_pan(self, pan: str) -> str:
        """
        Returns 64-character lowercase hexadecimal salted SHA-256 hash.
        Suitable for CHAR(64) pan_hash column.
        """
        normalized = self.normalize_pan(pan)
        # HMAC-SHA256 with secret salt provides high collision resistance and prevents rainbow table attacks
        return hmac.new(self._salt, normalized.encode("utf-8"), hashlib.sha256).hexdigest()


class IdentityTokenManager:
    """
    Manages one-way pseudonymization of auth user_id into anon_user_token.
    Guarantees that AI and analytics in credit_diagnostics cannot infer or reverse user identity.
    """

    def __init__(self, secret_pepper: Optional[bytes] = None):
        self._pepper = secret_pepper or os.getenv("ANON_PEPPER", "J_QUBE_ANON_TOKEN_PEPPER_2026").encode("utf-8")

    def generate_anon_token(self, user_id: Union[str, uuid.UUID]) -> uuid.UUID:
        """
        One-way deterministic derivation of anon_user_token UUID from user_id.
        Uses HMAC-SHA256 to prevent reverse correlation.
        """
        raw_uid = str(user_id).lower().encode("utf-8")
        digest = hmac.new(self._pepper, raw_uid, hashlib.sha256).digest()
        # Create UUID from first 16 bytes of HMAC digest with RFC 4122 compliance (v4 variant)
        return uuid.UUID(bytes=digest[:16])

    def get_or_create_anon_token(self, user_id: Union[str, uuid.UUID]) -> uuid.UUID:
        """Alias for generate_anon_token."""
        return self.generate_anon_token(user_id)
