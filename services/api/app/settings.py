from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://localhost/refgym_dev"
    web_origin: str = "http://localhost:3000"
    admin_token: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    judge_model: str = "gemini-4-hydrogen"
    llm_daily_calls: int = 1500
    reviews_per_minute: int = 6
    run_worker: bool = True
    git_sha: str = Field("dev", validation_alias="RENDER_GIT_COMMIT")
    secure_cookies: bool = False

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        """Hosts hand out postgres:// URLs; SQLAlchemy needs the driver named."""
        scheme, _, rest = url.partition("://")
        return f"postgresql+psycopg://{rest}" if scheme in ("postgres", "postgresql") else url


@lru_cache
def settings() -> Settings:
    return Settings()
