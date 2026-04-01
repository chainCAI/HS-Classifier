"""
SQLAlchemy ORM 模型定义
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, UniqueConstraint, Index
from sqlalchemy.sql import func

from app.database import Base


class HSCode(Base):
    """商品编码表"""
    __tablename__ = "hs_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hs_code = Column(String(10), nullable=False, unique=True, index=True)
    goods_name = Column(String(500), nullable=False)
    declaration_elements = Column(Text, nullable=False, comment="申报要素原始文本")
    element_count = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<HSCode {self.hs_code} - {self.goods_name}>"


class ElementDict(Base):
    """申报要素字典表（去重）"""
    __tablename__ = "element_dict"

    id = Column(Integer, primary_key=True, autoincrement=True)
    element_name = Column(String(100), nullable=False, unique=True)
    example_pattern = Column(String(500), comment="示例模式")
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<ElementDict {self.element_name}>"


class HSElementMapping(Base):
    """HS编码与申报要素关联表"""
    __tablename__ = "hs_element_mapping"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hs_code = Column(String(10), nullable=False, index=True)
    element_name = Column(String(100), nullable=False)
    element_order = Column(Integer, default=0, comment="要素显示顺序")
    example_value = Column(String(500), comment="该HS下的要素示例")
    is_required = Column(Boolean, default=True, comment="是否必填")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("hs_code", "element_name", name="uk_hs_element"),
    )

    def __repr__(self):
        return f"<HSElementMapping {self.hs_code} - {self.element_name}>"


class ImportLog(Base):
    """数据导入日志表"""
    __tablename__ = "import_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_file = Column(String(500))
    total_records = Column(Integer, default=0)
    success_records = Column(Integer, default=0)
    failed_records = Column(Integer, default=0)
    error_details = Column(Text, comment="错误详情JSON")
    imported_at = Column(DateTime(timezone=True), server_default=func.now())
