"""Application settings, loaded from environment variables (or a local .env file).

No secrets have defaults: DATABASE_URL and JWT_SECRET must be provided, otherwise
the app refuses to start.
"""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "TrustGuard"
    environment: str = "development"  # development | production
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"

    database_url: str
    redis_url: str | None = None

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    reset_token_minutes: int = 30

    rate_limit_per_minute: int = 60
    auth_rate_limit_per_minute: int = 10
    trust_proxy: bool = False  # only True behind a proxy you control (Nginx/ALB)

    max_upload_mb: int = 5
    max_image_pixels: int = 25_000_000
    tesseract_lang: str = "eng"

    # Threat intelligence (optional - if unset, the result says "not configured")
    safe_browsing_api_key: str | None = None
    # LLM explanations (optional - if unset, rule-based explanations are used)
    anthropic_api_key: str | None = None
    llm_model: str = "claude-sonnet-5-5"

    # Optional upload storage (disabled by default: screenshots are not retained)
    store_uploads: bool = False
    s3_bucket: str | None = None
    aws_region: str = "ap-south-1"

    # Optional SMTP for password reset mail
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@trustguard.local"

    @field_validator("jwt_secret")
    @classmethod
    def _secret_long_enough(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
