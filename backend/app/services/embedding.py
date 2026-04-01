"""
Embedding 服务 — bge-m3 单例
"""

import os
import threading
from typing import Union


from app.config import get_settings

settings = get_settings()


class EmbeddingService:
    """bge-m3 向量服务，单例 lazy load"""

    _instance = None
    _model = None
    _lock = threading.Lock()

    @classmethod
    def get_model(cls):
        if cls._model is None:
            with cls._lock:
                if cls._model is None:
                    from sentence_transformers import SentenceTransformer
                    from pathlib import Path

                    # 使用本地缓存路径
                    cache_dir = Path.home() / ".cache/huggingface/hub"
                    model_path = cache_dir / "models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181"

                    if model_path.exists():
                        print(f"[Embedding] 从本地缓存加载模型: {model_path}")
                        cls._model = SentenceTransformer(str(model_path))
                    else:
                        print(f"[Embedding] 从 HuggingFace 加载模型: {settings.EMBEDDING_MODEL}")
                        cls._model = SentenceTransformer(
                            settings.EMBEDDING_MODEL,
                            trust_remote_code=True,
                        )
                    print("[Embedding] 模型加载完成")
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
