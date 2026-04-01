"""
向量索引构建脚本
从 SQLite 读取数据，用 bge-m3 生成 embedding，写入 Milvus Lite
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings
from app.database import SessionLocal
from app.models.tables import HSCode

settings = get_settings()


def build_vector_index():
    """构建 Milvus Lite 向量索引"""
    from pymilvus import MilvusClient, DataType
    from sentence_transformers import SentenceTransformer
    from sqlalchemy import text

    # 1. 加载 embedding 模型
    print(f"加载 Embedding 模型: {settings.EMBEDDING_MODEL}")

    # 使用本地缓存路径（离线模式）
    cache_dir = Path.home() / ".cache/huggingface/hub"
    model_path = cache_dir / "models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181"

    if model_path.exists():
        print(f"[Embedding] 从本地缓存加载模型: {model_path}")
        model = SentenceTransformer(str(model_path))
    else:
        print(f"[Embedding] 从 HuggingFace 加载模型: {settings.EMBEDDING_MODEL}")
        model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            trust_remote_code=True,
        )
    print("模型加载完成")

    # 2. 从 SQLite 读取数据
    db = SessionLocal()
    rows = db.execute(
        text("SELECT hs_code, goods_name FROM hs_codes WHERE is_deleted = 0")
    ).fetchall()
    db.close()
    print(f"共 {len(rows)} 条数据待向量化")

    if not rows:
        print("没有数据，退出")
        return

    # 3. 连接 Milvus Lite
    milvus_path = Path(settings.MILVUS_URI)
    milvus_path.parent.mkdir(parents=True, exist_ok=True)

    client = MilvusClient(str(milvus_path))

    # 如果集合已存在则删除
    if client.has_collection(settings.MILVUS_COLLECTION):
        client.drop_collection(settings.MILVUS_COLLECTION)

    # 4. 创建集合
    client.create_collection(
        collection_name=settings.MILVUS_COLLECTION,
        dimension=settings.EMBEDDING_DIM,
        metric_type="COSINE",
        auto_id=True,
        schema_fields=[
            {"name": "hs_code", "dtype": DataType.VARCHAR, "max_length": 10, "is_primary": False},
            {"name": "goods_name", "dtype": DataType.VARCHAR, "max_length": 500, "is_primary": False},
        ],
    )
    print(f"Milvus 集合 '{settings.MILVUS_COLLECTION}' 创建完成")

    # 5. 批量生成 embedding 并插入
    batch_size = 64
    total = len(rows)
    start_time = time.time()

    for i in range(0, total, batch_size):
        batch = rows[i : i + batch_size]
        texts = [row[1] for row in batch]

        # 生成向量
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

        # 构建插入数据
        data = []
        for j, row in enumerate(batch):
            data.append({
                "hs_code": row[0],
                "goods_name": row[1],
                "vector": embeddings[j].tolist(),
            })

        client.insert(collection_name=settings.MILVUS_COLLECTION, data=data)
        elapsed = time.time() - start_time
        done = min(i + batch_size, total)
        speed = done / elapsed if elapsed > 0 else 0
        eta = (total - done) / speed if speed > 0 else 0
        print(f"  {done}/{total} ({done*100//total}%) - {speed:.0f} 条/秒 - ETA: {eta:.0f}s")

    total_time = time.time() - start_time
    print(f"\n索引构建完成! 共 {total} 条, 耗时 {total_time:.1f}s")

    # 6. 验证
    stats = client.get_collection_stats(settings.MILVUS_COLLECTION)
    print(f"集合统计: {stats}")

    client.close()


if __name__ == "__main__":
    build_vector_index()
