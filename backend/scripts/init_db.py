"""
数据库初始化脚本
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine, Base
from app.models.tables import HSCode, ElementDict, HSElementMapping, ImportLog


def init_db():
    """创建所有表"""
    Base.metadata.create_all(bind=engine)
    print(f"数据库初始化完成: {engine.url}")


if __name__ == "__main__":
    init_db()
