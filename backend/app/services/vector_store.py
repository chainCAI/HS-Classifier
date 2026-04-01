"""
Milvus Lite 向量存储服务
"""

import threading
from pathlib import Path

from pymilvus import MilvusClient, DataType
from pymilvus.exceptions import MilvusException

from app.config import get_settings

settings = get_settings()


class VectorStore:
    """Milvus Lite 封装，进程内运行，支持自动重连"""

    _client = None
    _lock = threading.Lock()

    @classmethod
    def _create_client(cls) -> MilvusClient:
        """创建新的 Milvus 客户端连接"""
        uri = settings.MILVUS_URI
        Path(uri).parent.mkdir(parents=True, exist_ok=True)
        return MilvusClient(uri)

    @classmethod
    def get_client(cls, force_new: bool = False) -> MilvusClient:
        """获取 Milvus 客户端，支持自动重连"""
        if cls._client is None or force_new:
            with cls._lock:
                if cls._client is None or force_new:
                    # 如果已有连接，先关闭
                    if cls._client is not None:
                        try:
                            cls._client.close()
                        except Exception:
                            pass
                        cls._client = None

                    cls._client = cls._create_client()
                    cls._ensure_collection()
                    print("[Milvus] 客户端连接已创建")
        return cls._client

    @classmethod
    def _ensure_collection(cls):
        """确保集合存在"""
        client = cls._client
        if not client.has_collection(settings.MILVUS_COLLECTION):
            print(f"[Milvus] 创建集合: {settings.MILVUS_COLLECTION}")
            client.create_collection(
                collection_name=settings.MILVUS_COLLECTION,
                dimension=settings.EMBEDDING_DIM,
                metric_type="COSINE",
                auto_id=True,
            )
            print("[Milvus] 集合创建完成")

    @classmethod
    def _is_connection_alive(cls, client) -> bool:
        """检查连接是否有效"""
        try:
            # 简单的健康检查：获取集合列表
            client.list_collections()
            return True
        except Exception:
            return False

    @classmethod
    def search(cls, query_vector: list[float], top_k: int = 20, query_text: str = None) -> list[dict]:
        """向量相似度搜索，返回 top_k 结果，支持自动重连

        Args:
            query_vector: 查询向量
            top_k: 返回结果数量
            query_text: 原始查询文本，用于精确匹配boost
        """
        client = cls.get_client()

        # 检查连接是否有效，无效则重连
        if not cls._is_connection_alive(client):
            print("[Milvus] 连接已失效，正在重连...")
            client = cls.get_client(force_new=True)

        try:
            results = client.search(
                collection_name=settings.MILVUS_COLLECTION,
                data=[query_vector],
                limit=top_k,
                output_fields=["hs_code", "goods_name"],
                search_params={"metric_type": "COSINE", "params": {"nprobe": 16}},
            )
        except MilvusException as e:
            # 如果发生连接错误，尝试重连一次
            if "closed channel" in str(e).lower() or "connection" in str(e).lower():
                print(f"[Milvus] 搜索时连接错误，尝试重连: {e}")
                client = cls.get_client(force_new=True)
                results = client.search(
                    collection_name=settings.MILVUS_COLLECTION,
                    data=[query_vector],
                    limit=top_k,
                    output_fields=["hs_code", "goods_name"],
                    search_params={"metric_type": "COSINE", "params": {"nprobe": 16}},
                )
            else:
                raise

        if not results or not results[0]:
            return []
        hits = []
        for hit in results[0]:
            hits.append({
                "hs_code": hit["entity"]["hs_code"],
                "goods_name": hit["entity"]["goods_name"],
                "distance": hit["distance"],
            })

        # 精确匹配boost：如果原始查询词精确匹配商品名称开头，增加相似度
        if query_text and hits:
            hits = cls._apply_exact_match_boost(hits, query_text)

        return hits

    @classmethod
    def _apply_exact_match_boost(cls, hits: list[dict], query_text: str) -> list[dict]:
        """对精确匹配的商品名称给予相似度加分"""
        query = query_text.strip().lower()
        boosted_hits = []

        for hit in hits:
            goods_name = hit["goods_name"].lower()
            distance = hit["distance"]

            # Boost规则：
            # 1. 商品名称以查询词开头（如"光刻胶(...)"），大幅加分
            # 2. 商品名称包含查询词但不在开头，小幅加分
            if goods_name.startswith(query):
                # 开头匹配：boost 0.05（足以超越同分竞争）
                distance = min(1.0, distance + 0.05)
            elif query in goods_name:
                # 包含匹配：boost 0.01
                distance = min(1.0, distance + 0.01)

            boosted_hits.append({
                "hs_code": hit["hs_code"],
                "goods_name": hit["goods_name"],
                "distance": distance,
            })

        # 按boost后的距离重新排序（降序）
        boosted_hits.sort(key=lambda x: x["distance"], reverse=True)
        return boosted_hits

    @classmethod
    def get_stats(cls) -> dict:
        """获取集合统计"""
        client = cls.get_client()

        # 检查连接是否有效
        if not cls._is_connection_alive(client):
            client = cls.get_client(force_new=True)

        try:
            if client.has_collection(settings.MILVUS_COLLECTION):
                info = client.describe_collection(settings.MILVUS_COLLECTION)
                return {"exists": True, "row_count": info.get("row_count", 0)}
        except MilvusException as e:
            if "closed channel" in str(e).lower():
                client = cls.get_client(force_new=True)
                if client.has_collection(settings.MILVUS_COLLECTION):
                    info = client.describe_collection(settings.MILVUS_COLLECTION)
                    return {"exists": True, "row_count": info.get("row_count", 0)}
            raise
        return {"exists": False, "row_count": 0}

    @classmethod
    def is_ready(cls) -> bool:
        try:
            stats = cls.get_stats()
            return stats["exists"] and stats["row_count"] > 0
        except Exception:
            return False
