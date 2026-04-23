"""
归类业务服务
"""

import logging

from sqlalchemy.orm import Session

from app.rag.chain import classify_pipeline
from app.services.elements_service import ElementsService

logger = logging.getLogger(__name__)


class ClassificationService:
    """商品归类服务"""

    @staticmethod
    async def classify(
        db: Session,
        goods_name: str,
        description: str = None,
    ) -> dict:
        """执行商品归类"""
        logger.info(f"[归类] 查询: {goods_name}, 描述: {description}")

        try:
            result = await classify_pipeline(
                goods_name=goods_name,
                description=description,
                db=db,
            )
        except Exception as e:
            logger.error(f"[归类] pipeline 失败: {e}", exc_info=True)
            return {
                "success": False,
                "query": goods_name,
                "primary_result": None,
                "alternatives": [],
                "error": "归类服务暂时不可用，请稍后重试",
            }

        return result
