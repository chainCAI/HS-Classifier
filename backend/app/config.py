"""
配置管理 — pydantic-settings
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


import os


_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_BASE_DIR)

class Settings(BaseSettings):
    # SQLite
    DATABASE_URL: str = "sqlite:///./data/hs_classifier.db"

    # Milvus Lite (本地文件，进程内)
    MILVUS_URI: str = "./data/milvus_lite.db"
    MILVUS_COLLECTION: str = "hs_codes"

    # Embedding
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DIM: int = 1024

    # Reranker
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3"

    # Bailian API (OpenAI 兼容接口)
    BAILIAN_API_KEY: str = ""
    BAILIAN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    BAILIAN_MODEL: str = "qwen-plus"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    class Config:
        env_file = os.path.join(_PROJECT_ROOT, ".env")
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
