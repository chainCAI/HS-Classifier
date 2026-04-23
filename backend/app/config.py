"""
配置管理 — pydantic-settings
"""

import os
from pydantic_settings import BaseSettings
from functools import lru_cache


_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROJECT_ROOT = os.path.dirname(_BASE_DIR)

class Settings(BaseSettings):
    # SQLite（绝对路径，避免工作目录不同导致误创建）
    DATABASE_URL: str = f"sqlite:///{_BASE_DIR}/data/hs_classifier.db"

    # Milvus Lite（绝对路径）
    MILVUS_URI: str = f"{_BASE_DIR}/data/milvus_lite.db"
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
    DEBUG: bool = False

    class Config:
        env_file = os.path.join(_PROJECT_ROOT, ".env")
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
