"""Central settings. Values come from .env, falling back to the defaults below."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Models (kept in config because model names go out of date quickly)
    qdrant_url: str = ""  # empty: keep the vectors in data/vector_store
    llm_model: str = "qwen2.5:7b"
    ollama_url: str = "http://127.0.0.1:11434"
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    # Chunking
    chunk_size: int = 300  # words; the embedding model truncates at 512 tokens
    chunk_overlap: int = 50
    chunk_max_tokens: int = 512  # what the embedding model reads

    # Retrieval
    dense_top_k: int = 20
    bm25_top_k: int = 20
    final_top_k: int = 5
    rrf_k: int = 60
    reranker_enabled: bool = False
    reranker_model: str = "Xenova/ms-marco-MiniLM-L-6-v2"
    rerank_candidates: int = 20
    contextual_prefix_enabled: bool = False

    # Read from .env; ignore unknown keys instead of raising an error
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
