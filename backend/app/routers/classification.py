"""
归类 API 路由
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas import ClassificationRequest, ClassificationResponse
from app.services.classification_service import ClassificationService
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore
from app.services.reranker import RerankerService

settings = get_settings()
router = APIRouter(prefix="/api/classification", tags=["商品归类"])


@router.post("/classify", response_model=ClassificationResponse)
async def classify_goods(
    request: ClassificationRequest,
    db: Session = Depends(get_db),
):
    """商品智能归类：输入商品名称和描述 → RAG pipeline → 推荐 HS 编码"""
    result = await ClassificationService.classify(
        db=db,
        goods_name=request.goods_name,
        description=request.description,
    )
    if not result.get("success", True):
        raise HTTPException(status_code=500, detail=result.get("error", "归类服务异常"))
    return result


@router.post("/debug")
async def debug_classify(
    request: ClassificationRequest,
):
    """调试接口：查看向量检索和 rerank 的中间结果（仅 DEBUG 模式可用）"""
    if not settings.DEBUG:
        raise HTTPException(status_code=403, detail="调试接口仅在 DEBUG 模式下可用")

    query = request.goods_name
    if request.description:
        query = f"{request.goods_name} {request.description}"

    # 1. Embedding
    query_vector = EmbeddingService.embed(query)

    # 2. 向量检索
    search_hits = VectorStore.search(query_vector, top_k=20, query_text=request.goods_name)

    # 3. Rerank
    rerank_results = []
    if search_hits:
        doc_texts = [hit["goods_name"] for hit in search_hits]
        reranked = RerankerService.rerank(query, doc_texts, top_k=10)
        for rank, (idx, score) in enumerate(reranked, 1):
            hit = search_hits[idx]
            rerank_results.append({
                "rank": rank,
                "hs_code": hit["hs_code"],
                "goods_name": hit["goods_name"],
                "rerank_score": round(score, 4),
                "vector_distance": round(hit["distance"], 4),
            })

    return {
        "query": request.goods_name,
        "description": request.description,
        "vector_search_top20": [
            {"hs_code": h["hs_code"], "goods_name": h["goods_name"], "distance": round(h["distance"], 4)}
            for h in search_hits
        ],
        "rerank_top10": rerank_results,
    }
