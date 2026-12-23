from pathlib import Path
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)

    postgres_host: str = Field(default="127.0.0.1", min_length=1)
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = Field(default="bidnexus", min_length=1)
    postgres_user: str = Field(default="bidnexus", min_length=1)
    postgres_password: SecretStr | None = None
    demo_public_origin: str | None = None
    workspace_db_path: Path = Path("artifacts/bidnexus-workspace.sqlite3")
    gemini_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("gemini_api_key", "API_GEMINI")
    )
    gemini_ocr_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("gemini_ocr_api_key", "API_GEMINI_OCR")
    )
    gemini_live_control_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("gemini_live_control_api_key", "API_GEMINI_LIVECONTROL"),
    )

    @field_validator(
        "gemini_api_key", "gemini_ocr_api_key", "gemini_live_control_api_key", mode="before"
    )
    @classmethod
    def empty_api_key_is_unset(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator("demo_public_origin")
    @classmethod
    def validate_public_origin(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("demo_public_origin must be an HTTPS origin without a path")
        # Accessing port also rejects malformed authorities.
        _ = parsed.port
        return value

    def database_url(self) -> URL | None:
        password = self.postgres_password
        if password is None or not password.get_secret_value().strip():
            return None
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
