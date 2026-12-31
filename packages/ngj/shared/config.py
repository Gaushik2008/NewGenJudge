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
    # Local CPU embedding model for semantic retrieval (sentence-transformers, e.g.
    # BAAI/bge-small-en-v1.5, sentence-transformers/all-MiniLM-L6-v2). No case evidence
    # leaves the machine; vectors are cached under var/embeddings/<model>/.
    local_embed_model: str = ""
    llm_api_key: str = ""
    # Sent as `reasoning_effort` when set. "none" stops thinking models spending the whole output
    # budget on hidden reasoning; defaults to "none" for the ollama provider.
    llm_reasoning_effort: str = ""
    # Agents that reason before answering while the rest do not, e.g. "NeutralJudge,ReviewJudge" with effort "low".
    llm_deep_agents: str = ""
    llm_deep_effort: str = "low"
    # Shared limits on calls to one endpoint, across every proceeding in the process. 0 means "choose": one call at a
    # time for a model on this machine (two 16k contexts at once exhausted a 15 GB machine), four for a hosted endpoint.
    llm_max_concurrency: int = 0
    llm_requests_per_minute: int = 0   # 0 = no limit; set it to the provider's quota
    llm_timeout_seconds: float = 900
    # Evidence support read by a model as well as by rule: auto = with a hosted model only, on, off.
    semantic_support: str = "auto"
    # Search words added by a hosted main model (see Ctx.expansion in orchestration/runner.py).
    query_expansion: bool = True
    # A local call is refused, and the proceeding halts at its checkpoint, when less memory than this is free.
    llm_min_free_mb: int = 1500


@lru_cache
def get_settings() -> Settings:
    return Settings()
