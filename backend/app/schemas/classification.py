"""
归类相关 Schema
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ClassificationRequest(BaseModel):
    goods_name: str = Field(..., min_length=1, max_length=500, description="商品名称（如：苹果手机）")
    description: Optional[str] = Field(None, max_length=2000, description="商品描述（选填，如：塑料外壳，用于通讯）")


class ClassificationCandidate(BaseModel):
    hs_code: str = Field(..., description="HS编码")
    goods_name: str = Field(..., description="商品名称")
    confidence: float = Field(..., ge=0, le=100, description="置信度")
    reason: Optional[str] = Field(None, description="归类理由")
    elements_summary: Optional[str] = Field(None, description="申报要素摘要")


class ClassificationResponse(BaseModel):
    success: bool = True
    query: str = Field(..., description="用户输入的商品名称")
    primary_result: Optional[ClassificationCandidate] = None
    alternatives: List[ClassificationCandidate] = []
    error: Optional[str] = None
