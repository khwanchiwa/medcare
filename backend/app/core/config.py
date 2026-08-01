from functools import lru_cache
from urllib.parse import urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MedCare API"
    environment: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    frontend_origins: list[str] = Field(default=["http://localhost:3000"])
    frontend_origin_regex: str | None = None
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    supabase_secret_key: str = ""
    supabase_auto_confirm_email: bool = False
    ocr_api_url: str = "http://127.0.0.1:8001"
    ocr_api_key: str = ""
    ocr_timeout_seconds: float = 120.0
    frontend_url: str = "http://localhost:3000"
    line_login_channel_id: str = ""
    line_login_channel_secret: str = ""
    line_messaging_channel_secret: str = ""
    line_messaging_channel_access_token: str = ""
    line_redirect_uri: str = ""
    scheduler_secret: str = ""

    @model_validator(mode="after")
    def validate_supabase_settings(self):
        if self.environment != "test" and not all(
            [self.supabase_url, self.supabase_publishable_key, self.supabase_secret_key]
        ):
            raise ValueError("SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and SUPABASE_SECRET_KEY are required")
        if self.environment == "production":
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.supabase_auto_confirm_email:
                raise ValueError("SUPABASE_AUTO_CONFIRM_EMAIL must be false in production")
            if not self.frontend_origins:
                raise ValueError("FRONTEND_ORIGINS must contain the production frontend URL")
            public_urls = [*self.frontend_origins, self.frontend_url]
            for value in public_urls:
                parsed = urlparse(value)
                if parsed.scheme != "https" or parsed.hostname in {"localhost", "127.0.0.1"}:
                    raise ValueError(f"Production public URL must use HTTPS and cannot be localhost: {value}")
        line_values = (
            self.line_login_channel_id,
            self.line_login_channel_secret,
            self.line_messaging_channel_secret,
            self.line_messaging_channel_access_token,
            self.line_redirect_uri,
        )
        if self.environment == "production" and any(line_values) and not all(line_values):
            raise ValueError("All LINE Login and Messaging API environment variables must be set together")
        return self

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
