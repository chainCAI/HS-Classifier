"""
Reranker 服务 — bge-reranker-v2-m3 单例
"""

import logging
import threading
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


class RerankerService:
    """bge-reranker-v2-m3 交叉编码器重排服务"""

    _model = None
    _lock = threading.Lock()

    @classmethod
    def get_model(cls):
        if cls._model is None:
            with cls._lock:
                if cls._model is None:
                    from sentence_transformers import CrossEncoder

                    local_path = _find_local_snapshot(settings.RERANKER_MODEL)
                    if local_path:
                        logger.info(f"从本地缓存加载模型: {local_path}")
                        cls._model = CrossEncoder(str(local_path))
                    else:
                        logger.info(f"从 HuggingFace 加载模型: {settings.RERANKER_MODEL}")
                        cls._model = CrossEncoder(settings.RERANKER_MODEL)
                    logger.info("Reranker 模型加载完成")
        return cls._model

    @classmethod
    def rerank(cls, query: str, documents: list[str], top_k: int = 5) -> list[tuple[int, float]]:
        """
        对候选文档重排序
        返回: [(原始索引, 重排分数), ...] 按分数降序排列，截取 top_k
        """
        model = cls.get_model()
        pairs = [(query, doc) for doc in documents]
        scores = model.predict(pairs)

        ranked = sorted(
            enumerate(scores),
            key=lambda x: x[1],
            reverse=True,
        )
        return [(idx, float(score)) for idx, score in ranked[:top_k]]

    @classmethod
    def is_loaded(cls) -> bool:
        return cls._model is not None
