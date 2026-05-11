from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env",),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/pasofirme",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_embedding_model: str = Field(default="text-embedding-3-large", alias="OPENAI_EMBEDDING_MODEL")
    openai_transcription_model: str = Field(default="gpt-4o-mini-transcribe", alias="OPENAI_TRANSCRIPTION_MODEL")
    kb_allowed_domains: list[str] = Field(default_factory=lambda: ["icbf.gov.co"])
    kb_allowed_source_prefixes: list[str] = Field(
        default_factory=lambda: [
            "https://www.icbf.gov.co/cargues/avance/",
            "https://www.icbf.gov.co/portafolio-de-servicios-icbf",
        ]
    )
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        alias="CORS_ALLOWED_ORIGINS",
    )
    kb_local_seed_directory: Path = Field(default=REPO_ROOT / "KB", alias="KB_LOCAL_SEED_DIRECTORY")
    kb_refresh_default_limit: int = 50
    kb_embedding_dimensions: int = 3072


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()