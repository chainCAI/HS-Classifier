"""
申报要素查询服务
"""

import logging
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.tables import HSCode, HSElementMapping, ElementDict

logger = logging.getLogger(__name__)


def _escape_like(value: str) -> str:
    """转义 LIKE 特殊字符 % 和 _"""
    return value.replace("%", "\\%").replace("_", "\\_")


class ElementsService:
    """申报要素查询"""

    @staticmethod
    def get_goods(db: Session, hs_code: str) -> Optional[dict]:
        """获取商品基本信息"""
        goods = db.query(HSCode).filter(
            HSCode.hs_code == hs_code,
            HSCode.is_deleted == False,
        ).first()
        if not goods:
            return None
        return {
            "hs_code": goods.hs_code,
            "goods_name": goods.goods_name,
            "declaration_elements": goods.declaration_elements,
            "element_count": goods.element_count,
        }

    @staticmethod
    def get_elements(db: Session, hs_code: str) -> list[dict]:
        """获取结构化要素列表"""
        mappings = db.query(HSElementMapping).filter(
            HSElementMapping.hs_code == hs_code,
        ).order_by(HSElementMapping.element_order).all()

        if not mappings:
            return []

        return [
            {
                "name": m.element_name,
                "example": m.example_value,
                "is_required": m.is_required,
                "order": m.element_order,
            }
            for m in mappings
        ]

    @staticmethod
    def get_summary(db: Session, hs_code: str) -> str:
        """获取申报要素摘要（逗号分隔的要素名）"""
        elements = ElementsService.get_elements(db, hs_code)
        if not elements:
            goods = ElementsService.get_goods(db, hs_code)
            return goods["declaration_elements"] if goods else ""
        return "、".join(e["name"] for e in elements)

    @staticmethod
    def get_detail(db: Session, hs_code: str) -> Optional[dict]:
        """获取完整详情（商品信息 + 要素列表）"""
        goods = ElementsService.get_goods(db, hs_code)
        if not goods:
            return None
        elements = ElementsService.get_elements(db, hs_code)
        return {
            "hs_code": goods["hs_code"],
            "goods_name": goods["goods_name"],
            "declaration_elements": goods["declaration_elements"],
            "element_count": goods["element_count"],
            "elements": elements,
        }

    @staticmethod
    def list_goods(
        db: Session,
        page: int = 1,
        page_size: int = 20,
        keyword: str = "",
        hs_code_prefix: str = "",
    ) -> dict:
        """分页查询商品列表"""
        from sqlalchemy import func

        query = db.query(HSCode).filter(HSCode.is_deleted == False)

        # 关键词搜索（转义 LIKE 通配符）
        if keyword:
            escaped = _escape_like(keyword)
            query = query.filter(
                HSCode.goods_name.contains(escaped, autoescape=True) |
                HSCode.declaration_elements.contains(escaped, autoescape=True)
            )

        # HS编码前缀筛选
        if hs_code_prefix:
            escaped_prefix = _escape_like(hs_code_prefix)
            query = query.filter(HSCode.hs_code.startswith(escaped_prefix, autoescape=True))

        # 总数
        total = query.count()

        # 分页
        items = query.order_by(HSCode.hs_code).offset((page - 1) * page_size).limit(page_size).all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "items": [
                {
                    "hs_code": item.hs_code,
                    "goods_name": item.goods_name,
                    "declaration_elements": item.declaration_elements,
                    "element_count": item.element_count,
                }
                for item in items
            ],
        }

    @staticmethod
    def get_statistics(db: Session) -> dict:
        """获取数据统计信息"""
        from sqlalchemy import func

        # 商品统计
        total_goods = db.query(HSCode).filter(HSCode.is_deleted == False).count()

        # 要素统计
        total_elements = db.query(ElementDict).count()
        total_mappings = db.query(HSElementMapping).count()

        # HS编码范围统计
        hs_ranges = db.query(
            func.substr(HSCode.hs_code, 1, 2).label("chapter"),
            func.count().label("count")
        ).filter(HSCode.is_deleted == False).group_by("chapter").order_by("chapter").all()

        return {
            "total_goods": total_goods,
            "total_elements": total_elements,
            "total_mappings": total_mappings,
            "avg_elements_per_goods": round(total_mappings / total_goods, 2) if total_goods > 0 else 0,
            "hs_chapters": [{"chapter": r.chapter, "count": r.count} for r in hs_ranges[:10]],
        }
