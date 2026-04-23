"""
LLM 服务 — 通过 LangChain 调用百炼 API (OpenAI 兼容)
"""

import logging
import threading

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMService:
    """百炼 API LLM 服务"""

    _llm = None
    _lock = threading.Lock()

    @classmethod
    def get_llm(cls):
        if cls._llm is None:
            with cls._lock:
                if cls._llm is None:
                    from langchain_openai import ChatOpenAI
                    logger.info(f"[LLM] 初始化: {settings.BAILIAN_MODEL}")
                    cls._llm = ChatOpenAI(
                        model=settings.BAILIAN_MODEL,
                        openai_api_key=settings.BAILIAN_API_KEY,
                        openai_api_base=settings.BAILIAN_BASE_URL,
                        temperature=0.1,
                        max_tokens=2000,
                    )
                    logger.info("[LLM] 初始化完成")
        return cls._llm

    @classmethod
    async def invoke(cls, system_prompt: str, user_prompt: str) -> str:
        """调用 LLM，返回文本"""
        from langchain_core.messages import SystemMessage, HumanMessage
        llm = cls.get_llm()
        response = await llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ])
        return response.content

    @classmethod
    def is_ready(cls) -> bool:
        return bool(settings.BAILIAN_API_KEY)
