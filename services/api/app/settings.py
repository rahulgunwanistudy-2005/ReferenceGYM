from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://localhost/refgym_dev"
    web_origin: str = "http://localhost:3000"
    admin_token: str = ""
    # The judge asks these in order and moves on when one is rate limited. Entries without a key
    # are skipped, so the free tiers can be listed here and switched on by adding a key.
    judge_models: str = (
        "gemini:gemini-4-hydrogen, groq:openai/gpt-oss-120b, openrouter:google/gemma-4-31b-it:free"
    )
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    mistral_api_key: str = ""
    anthropic_api_key: str = ""
    ollama_url: str = ""
    custom_llm_url: str = ""
    custom_llm_key: str = ""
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

    def llm_env(self) -> dict[str, str]:
        """Provider keys and URLs under the names engine.llm.chain reads."""
        names = (
            "gemini_api_key", "groq_api_key", "openrouter_api_key", "mistral_api_key",
            "anthropic_api_key", "ollama_url", "custom_llm_url", "custom_llm_key",
        )  # fmt: skip
        return {n.upper(): getattr(self, n) for n in names}


@lru_cache
def settings() -> Settings:
    return Settings()
