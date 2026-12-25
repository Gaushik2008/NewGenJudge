from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NGJ_", env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "sqlite:///./var/ngj.db"
    cors_origins: list[str] = ["http://localhost:5173"]
    storage_dir: str = "./var/storage"
    malware_scan: bool = True  # uses ClamAV when installed
    llm_provider: str = "mock"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = ""
    llm_model_fast: str = ""  # optional smaller model for reading and question-framing
    embed_model: str = ""  # e.g. nomic-embed-text; enables BM25 + semantic fusion when a cache has been built
    llm_api_key: str = ""
    # Sent as `reasoning_effort` when set. "none" stops thinking models spending the whole output
    # budget on hidden reasoning; defaults to "none" for the ollama provider.
    llm_reasoning_effort: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
