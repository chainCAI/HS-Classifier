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


class ElementCheckResult(BaseModel):
    name: str = Field(..., description="要素名称")
    value: str = Field(..., description="已填值")
    status: str = Field(..., description="状态: ok/warning")
    issues: List[str] = Field(default=[], description="问题列表")
    suggestions: List[str] = Field(default=[], description="建议列表")


class ValidationResponse(BaseModel):
    hs_code: str
    goods_name: Optional[str] = None
    is_passed: bool
    overall_score: int = Field(default=0, description="综合得分")
    completeness_score: float = Field(..., ge=0, le=1, description="完整度分数")
    missing_elements: List[MissingElement]
    risk_level: RiskLevel
    suggestions: List[str]
    element_check_results: List[ElementCheckResult] = Field(default=[], description="要素检查结果")
    ai_validation: dict = Field(default={}, description="AI校验结果")
