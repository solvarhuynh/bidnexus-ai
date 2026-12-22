from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    postgres_host: str = Field(default="127.0.0.1", min_length=1)
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = Field(default="bidnexus", min_length=1)
    postgres_user: str = Field(default="bidnexus", min_length=1)
    postgres_password: SecretStr | None = None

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
