from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    upload_directory: Path = PROJECT_ROOT / "backend" / "data" / "uploads"
    chroma_persist_directory: Path = PROJECT_ROOT / "backend" / "data" / "chroma"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    max_upload_bytes: int = 20 * 1024 * 1024
    retrieval_top_k: int = 5
    minimum_similarity_score: float = 0.25

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
