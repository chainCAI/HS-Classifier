"""
Embedding 服务 — bge-m3 单例
"""

import logging
import threading
from typing import Union
from pathlib import Path

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _find_local_snapshot(model_name: str) -> Path | None:
    """动态查找本地缓存的模型 snapshot 目录（验证完整性）"""
    cache_dir = Path.home() / ".cache/huggingface/hub"
    model_dir = cache_dir / f"models--{model_name.replace('/', '--')}"
    snapshots_dir = model_dir / "snapshots"
    if not snapshots_dir.exists():
        return None
    # 按修改时间排序，优先用最新的完整 snapshot（包含 config.json）
    snapshots = sorted(snapshots_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    for snapshot in snapshots:
        if (snapshot / "config.json").exists():
            return snapshot
    return None


class EmbeddingService:
    """bge-m3 向量服务，单例"""

    _model = None
    _lock = threading.Lock()

    @classmethod
    def get_model(cls):
        if cls._model is None:
            with cls._lock:
                if cls._model is None:
                    from sentence_transformers import SentenceTransformer

                    local_path = _find_local_snapshot(settings.EMBEDDING_MODEL)
                    if local_path:
                        logger.info(f"从本地缓存加载模型: {local_path}")
                        cls._model = SentenceTransformer(str(local_path))
                    else:
                        logger.info(f"从 HuggingFace 加载模型: {settings.EMBEDDING_MODEL}")
                        cls._model = SentenceTransformer(settings.EMBEDDING_MODEL)
                    logger.info("Embedding 模型加载完成")
        return cls._model

    @classmethod
    def embed(cls, texts: Union[str, list[str]]) -> list[list[float]]:
        """生成向量，输入 str 或 list[str]"""
        model = cls.get_model()
        single = isinstance(texts, str)
        if single:
            texts = [texts]
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        result = vectors.tolist()
        return result[0] if single else result

    @classmethod
    def is_loaded(cls) -> bool:
        return cls._model is not None
