"""
申报要素相关 Schema
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ElementItem(BaseModel):
    name: str = Field(..., description="要素名称")
    example: Optional[str] = Field(None, description="填写示例")
    is_required: bool = Field(True, description="是否必填")
    order: int = Field(0, description="显示顺序")


class GoodsDetail(BaseModel):
    hs_code: str
    goods_name: str
    declaration_elements: str = Field(..., description="申报要素原始文本")
    element_count: int
    elements: List[ElementItem]


class ElementsQueryRequest(BaseModel):
    hs_code: str = Field(..., pattern=r"^\d{10}$", description="10位HS编码")
