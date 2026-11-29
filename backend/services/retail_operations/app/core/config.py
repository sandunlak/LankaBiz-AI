from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        env_prefix="RETAIL_OPS_",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    database_url: SecretStr = SecretStr(
        "postgresql+psycopg://lankabiz:change-me@localhost:5432/lankabiz_operations"
    )
    permission_context_issuer: str | None = None
    permission_context_audience: str = "lankabiz-retail-operations"
    permission_context_public_key_path: Path | None = None

    @field_validator("database_url")
    @classmethod
    def require_psycopg_url(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("postgresql+psycopg://"):
            raise ValueError("RETAIL_OPS_DATABASE_URL must use postgresql+psycopg")
        return value

    @model_validator(mode="after")
    def reject_example_credentials_in_production(self) -> "Settings":
        if (
            self.environment == "production"
            and "change-me" in self.database_url.get_secret_value()
        ):
            raise ValueError(
                "Set RETAIL_OPS_DATABASE_URL to a production credential source"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
