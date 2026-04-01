"""
校验相关 Schema
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ValidationRequest(BaseModel):
    hs_code: str = Field(..., pattern=r"^\d{10}$", description="10位HS编码")
    filled_elements: Dict[str, str] = Field(..., description="已填写的申报要素")


class MissingElement(BaseModel):
    name: str = Field(..., description="要素名称")
    suggestion: str = Field(..., description="修改建议")
    example: Optional[str] = Field(None, description="填写示例")


class LLMSuggestion(BaseModel):
    element_name: str = Field(..., description="要素名称")
    filled_value: str = Field(..., description="已填值")
    is_reasonable: bool = Field(True, description="是否合理")
    advice: Optional[str] = Field(None, description="改进建议")


class ValidationResponse(BaseModel):
    hs_code: str
    goods_name: Optional[str] = None
    is_passed: bool
    total_required: int
    total_filled: int
    completeness_score: float = Field(..., ge=0, le=1, description="完整度分数")
    missing_elements: List[MissingElement]
    risk_level: RiskLevel
    suggestions: List[str]
    llm_suggestions: List[LLMSuggestion] = []
