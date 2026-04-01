"""
Reranker 服务 — bge-reranker-v2-m3 单例
"""

import threading

from app.config import get_settings

settings = get_settings()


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
                    print(f"[Reranker] 加载模型: {settings.RERANKER_MODEL}")
                    cls._model = CrossEncoder(
                        settings.RERANKER_MODEL,
                        trust_remote_code=True,
                    )
                    print("[Reranker] 模型加载完成")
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
