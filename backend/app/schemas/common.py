"""
通用 Schema
"""

from pydantic import BaseModel


class StatsResponse(BaseModel):
    goods_count: int
    elements_count: int
    index_status: str
    model_status: str


class HealthResponse(BaseModel):
    status: str
    version: str = "2.0.0"
