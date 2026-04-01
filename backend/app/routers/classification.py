"""
归类 API 路由
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ClassificationRequest, ClassificationResponse
from app.services.classification_service import ClassificationService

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
    return result
