from typing import List, Optional, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator
import os
import logging

logger = logging.getLogger("Cyberai.Settings")

# Default secret key used in development — rejected in production mode
_DEFAULT_SECRET_KEY = "CHANGE-THIS-IN-PRODUCTION-TO-A-SECURE-RANDOM-KEY"


class Settings(BaseSettings):
    PROJECT_NAME: str = "CyberAI Detection Engine"
    VERSION: str = "2.0.0"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./data/cyberai.db",
        env="DATABASE_URL"
    )
    
    # Database Pool Settings (PostgreSQL production only — ignored for SQLite)
    DB_POOL_SIZE: int = Field(default=20, env="DB_POOL_SIZE")
    DB_MAX_OVERFLOW: int = Field(default=10, env="DB_MAX_OVERFLOW")
    DB_POOL_PRE_PING: bool = Field(default=True, env="DB_POOL_PRE_PING")
    DB_POOL_RECYCLE: int = Field(default=1800, env="DB_POOL_RECYCLE")  # 30 minutes
    
    # Security
    SECRET_KEY: str = Field(default=_DEFAULT_SECRET_KEY, env="SECRET_KEY")
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="CORS_ORIGINS"
    )
    
    # Firebase
    FIREBASE_CREDENTIALS_PATH: Optional[str] = Field(
        default=None, 
        env="FIREBASE_CREDENTIALS_PATH"
    )
    
    # System Mode
    MODE: str = Field(default="live", env="MODE") # live, demo, simulation
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Decision attestation (HMAC-SHA256)
    # Dedicated signing key — kept separate from SECRET_KEY so JWT/session
    # key rotation does not silently invalidate forensic attestations.
    ATTESTATION_SECRET_KEY: str = Field(default="", env="ATTESTATION_SECRET_KEY")
    # Key version recorded inside every signed payload (e.g. "v1").
    ATTESTATION_KEY_VERSION: str = Field(default="v1", env="ATTESTATION_KEY_VERSION")
    # Optional JSON key ring for verifying signatures made under retired
    # versions, e.g. ATTESTATION_KEY_RING='{"v1":"...","v2":"..."}'.
    # Rotation: generate a new key, add old key to the ring under its
    # version, bump ATTESTATION_KEY_VERSION, set ATTESTATION_SECRET_KEY.
    ATTESTATION_KEY_RING: str = Field(default="", env="ATTESTATION_KEY_RING")

    # Artifact Integrity Verification
    VERIFY_ARTIFACTS: bool = Field(default=True, env="VERIFY_ARTIFACTS")

    # Optional Research Shadow Scoring (observational ONLY; disabled by default)
    EMAIL_SHADOW_SCORING_ENABLED: bool = Field(default=False, env="EMAIL_SHADOW_SCORING_ENABLED")
    EMAIL_SHADOW_MODEL_VERSION: str = Field(
        default="tfidf_logreg_w12_meajor_v1", env="EMAIL_SHADOW_MODEL_VERSION"
    )
    EMAIL_SHADOW_THRESHOLD: float = Field(default=0.5, env="EMAIL_SHADOW_THRESHOLD")
    EMAIL_SHADOW_TIMEOUT_MS: float = Field(default=250.0, env="EMAIL_SHADOW_TIMEOUT_MS")
    EMAIL_SHADOW_MAX_WORKERS: int = Field(default=2, env="EMAIL_SHADOW_MAX_WORKERS")
    EMAIL_SHADOW_MAX_INFLIGHT: int = Field(default=8, env="EMAIL_SHADOW_MAX_INFLIGHT")
    EMAIL_SHADOW_MAX_RECORDS_PER_TENANT: int = Field(
        default=1000, env="EMAIL_SHADOW_MAX_RECORDS_PER_TENANT"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_sqlite(self) -> bool:
        """Check if using SQLite database backend."""
        return self.DATABASE_URL.startswith("sqlite")

    @model_validator(mode='after')
    def validate_production_settings(self):
        """
        Enforce strict security requirements in production mode.
        Development mode remains permissive for convenience.
        """
        if not self.is_production:
            return self
        
        errors = []
        
        # 1. Reject default secret key in production
        if self.SECRET_KEY == _DEFAULT_SECRET_KEY:
            errors.append(
                "SECRET_KEY must be changed from default in production. "
                "Set SECRET_KEY environment variable to a secure random value."
            )
        
        # 2. Reject localhost-only CORS in production
        localhost_only = all(
            "localhost" in origin or "127.0.0.1" in origin 
            for origin in self.CORS_ORIGINS
        )
        if localhost_only and self.CORS_ORIGINS:
            errors.append(
                "CORS_ORIGINS contains only localhost origins in production. "
                "Add your production domain(s) to CORS_ORIGINS."
            )
        
        # 3. Require non-SQLite database in production
        if self.is_sqlite:
            errors.append(
                "SQLite is not supported in production. "
                "Set DATABASE_URL to a PostgreSQL connection string."
            )
        
        # 4. Reject DEBUG=True in production
        if self.DEBUG:
            errors.append(
                "DEBUG mode must be disabled in production. "
                "Set DEBUG=false."
            )
        
        if errors:
            error_msg = "Production configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)
        
        return self

settings = Settings()

# Log configuration at import time (no secrets)
logger.info(
    f"[Settings] Environment={settings.ENVIRONMENT} | "
    f"Database={'SQLite' if settings.is_sqlite else 'PostgreSQL'} | "
    f"Mode={settings.MODE} | "
    f"ArtifactVerification={'enabled' if settings.VERIFY_ARTIFACTS else 'disabled'}"
)
