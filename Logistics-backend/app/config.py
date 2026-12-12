from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    llm_model: str = "gemini/gemini-3.5-flash-lite"
    llm_api_key: str = ""
    embedding_model: str = "BAAI/bge-m3"
    chroma_path: str = "data/chroma"
    chroma_collection: str = "logistics_docs"
    manifest_path: str = "data/manifest.json"
    top_k: int = 6
    min_score: float = 0.35

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
