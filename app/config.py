from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Financial Document Management API"
    database_url: str = "sqlite:///./financial_documents.db"
    jwt_secret_key: str = "change-this-secret-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    upload_dir: Path = Path("uploads")
    chroma_dir: Path = Path("chroma_db")
    embedding_model_name: str = "all-MiniLM-L6-v2"
    reranker_model_name: str = "BAAI/bge-reranker-base"
    chunk_size: int = 700
    chunk_overlap: int = 120

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
