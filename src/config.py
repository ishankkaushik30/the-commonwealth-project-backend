"""
The Wealth Project - Core Architecture & Sovereignty Configuration
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & Security Baseline
"""

import os
from enum import Enum
from typing import Set
from pydantic import BaseModel, Field


class CloudProvider(str, Enum):
    AWS = "AWS"
    AZURE = "AZURE"
    GCP = "GCP"


class IndianDataSovereigntyZones:
    """
    Indian Data Sovereignty Region Registry.
    Strictly forbids data egress outside the Republic of India jurisdiction.
    """
    AWS_REGIONS: Set[str] = {"ap-south-1", "ap-south-2"}  # Mumbai, Hyderabad
    AZURE_REGIONS: Set[str] = {"centralindia", "southindia", "westindia"}  # Pune, Chennai, Mumbai
    GCP_REGIONS: Set[str] = {"asia-south1", "asia-south2"}  # Mumbai, Delhi

    @classmethod
    def validate_region(cls, provider: CloudProvider, region: str) -> bool:
        norm_region = region.strip().lower()
        if provider == CloudProvider.AWS and norm_region in cls.AWS_REGIONS:
            return True
        if provider == CloudProvider.AZURE and norm_region in cls.AZURE_REGIONS:
            return True
        if provider == CloudProvider.GCP and norm_region in cls.GCP_REGIONS:
            return True
        return False


class SecurityBaselineConfig(BaseModel):
    """
    Cryptographic and transport security baseline specifications.
    Enforces AES-256 at rest, TLS 1.3 in transit, and schema-level isolation.
    """
    parent_legal_entity: str = Field(default="J Qube Innovations Private Limited")
    target_cloud_provider: CloudProvider = Field(default=CloudProvider.AWS)
    target_cloud_region: str = Field(default="ap-south-1")
    
    # Transport Security
    tls_min_version: str = Field(default="TLSv1.3")
    tls_cipher_suites: list[str] = Field(
        default=[
            "TLS_AES_256_GCM_SHA384",
            "TLS_CHACHA20_POLY1305_SHA256",
            "TLS_AES_128_GCM_SHA256"
        ]
    )

    # Encryption at Rest (AES-256-GCM)
    cipher_algorithm: str = Field(default="AES-256-GCM")
    aes_key_length_bytes: int = Field(default=32)  # 256 bits
    gcm_nonce_length_bytes: int = Field(default=12)  # 96 bits
    gcm_tag_length_bytes: int = Field(default=16)  # 128 bits

    # PAN Hashing Baseline
    pan_hash_algorithm: str = Field(default="SHA-256")
    pan_regex_pattern: str = Field(default=r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")

    # Storage & Database Schemas
    schema_pii_vault: str = Field(default="pii_vault")
    schema_credit_catalog: str = Field(default="credit_catalog")
    schema_credit_diagnostics: str = Field(default="credit_diagnostics")

    def model_post_init(self, __context) -> None:
        """Enforces Indian sovereign region boundary check upon instantiation."""
        if not IndianDataSovereigntyZones.validate_region(self.target_cloud_provider, self.target_cloud_region):
            raise ValueError(
                f"Sovereignty Violation: Region '{self.target_cloud_region}' for provider "
                f"'{self.target_cloud_provider}' violates Indian Data Sovereignty mandate. "
                f"All databases, caches, buckets, and compute must reside in Indian availability zones "
                f"(e.g., ap-south-1, centralindia)."
            )


# Global singleton security configuration
SECURITY_CONFIG = SecurityBaselineConfig(
    target_cloud_provider=CloudProvider(os.getenv("CLOUD_PROVIDER", "AWS")),
    target_cloud_region=os.getenv("CLOUD_REGION", "ap-south-1")
)
