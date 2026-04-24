"""
FastAPI 应用入口
"""

# 必须在导入 langchain 之前加载环境变量，确保 LangSmith tracing 生效
from dotenv import load_dotenv
load_dotenv()

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine, Base, get_db
from app.routers import classification, elements, validation

logger = logging.getLogger(__name__)
settings = get_settings()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：startup / shutdown"""
    # Startup
    logger.info("=== HS-Classifier 启动中 ===")

    # 1. 建表
    Base.metadata.create_all(bind=engine)
    logger.info("数据库表检查完成")

    # 2. 预加载向量模型，避免首次请求卡顿
    from app.services.embedding import EmbeddingService
    from app.services.reranker import RerankerService

    logger.info("预加载 Embedding 模型...")
    EmbeddingService.get_model()
    logger.info("Embedding 模型加载完成")

    logger.info("预加载 Reranker 模型...")
    RerankerService.get_model()
    logger.info("Reranker 模型加载完成")

    # 3. 校验 BAILIAN_API_KEY
    if not settings.BAILIAN_API_KEY:
        logger.warning("BAILIAN_API_KEY 未设置，LLM 服务不可用，归类将降级为纯向量匹配")

    logger.info("=== HS-Classifier 启动完成 ===")
    yield

    # Shutdown
    logger.info("=== HS-Classifier 关闭 ===")
    from app.services.vector_store import VectorStore
    if VectorStore._client is not None:
        try:
            VectorStore._client.close()
            logger.info("Milvus 连接已关闭")
        except Exception:
            pass


# 创建应用
app = FastAPI(
    title="HS-Classifier API",
    description="海关商品智能归类与申报要素校验系统",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000", "http://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(classification.router)
app.include_router(elements.router)
app.include_router(validation.router)


@app.get("/")
async def root():
    return {"message": "HS-Classifier API", "version": "2.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    """系统统计"""
    from app.models.tables import HSCode, ElementDict
    goods_count = db.query(HSCode).filter(HSCode.is_deleted == False).count()
    elements_count = db.query(ElementDict).count()
    return {
        "goods_count": goods_count,
        "elements_count": elements_count,
        "status": "healthy",
    }


@app.get("/api/system/status")
async def system_status():
    """系统组件状态"""
    from app.services.embedding import EmbeddingService
    from app.services.vector_store import VectorStore
    from app.services.reranker import RerankerService
    from app.services.llm import LLMService
    from app.config import get_settings

    s = get_settings()
    return {
        "embedding": {
            "loaded": EmbeddingService.is_loaded(),
            "model": s.EMBEDDING_MODEL,
        },
        "vector_store": {
            "ready": VectorStore.is_ready(),
            "collection": s.MILVUS_COLLECTION,
        },
        "reranker": {
            "loaded": RerankerService.is_loaded(),
            "model": s.RERANKER_MODEL,
        },
        "llm": {
            "ready": LLMService.is_ready(),
            "model": s.BAILIAN_MODEL,
        },
    }
