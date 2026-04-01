"""
RAG 归类链 — retrieve → rerank → generate
"""

import json
import re
import logging

from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore
from app.services.reranker import RerankerService
from app.services.llm import LLMService
from app.services.elements_service import ElementsService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是资深海关商品归类专家，精通《商品名称及编码协调制度》（HS编码）。

你的任务是根据用户提供的商品信息，从候选HS编码列表中选择最合适的编码。

分析要求：
1. 从商品名称和描述中提取关键特征（材质、功能、用途、结构等）
2. 对比候选HS编码的品目条文和申报要素
3. 依据归类总规则（类注、章注、品目条文）进行判断
4. 返回严格的JSON格式，不要包含markdown代码块标记

输出格式：
{
  "recommended": {"hs_code": "推荐编码", "confidence": 85, "reason": "简要归类理由，说明关键归类依据"},
  "alternatives": [
    {"hs_code": "备选1", "confidence": 75},
    {"hs_code": "备选2", "confidence": 65}
  ]
}"""

USER_PROMPT_TEMPLATE = """请对以下商品进行HS编码归类：

【商品信息】
- 名称：{goods_name}
- 描述：{description}

【候选HS编码列表】（按相关性排序）：
{candidates}

请分析：
1. 该商品的本质特征是什么？
2. 应归入哪个品目？
3. 最终子目是什么？

返回JSON格式的归类结果。"""


def format_candidates(candidates: list[dict]) -> str:
    """格式化候选列表为文本"""
    lines = []
    for i, c in enumerate(candidates, 1):
        elements_str = c.get("elements", "未知")
        lines.append(f"{i}. HS编码: {c['hs_code']} | 商品名: {c['goods_name']} | 申报要素: {elements_str}")
    return "\n".join(lines)


def parse_llm_response(response: str, candidates: list[dict]) -> tuple:
    """解析 LLM 返回的 JSON，选择候选列表中的项"""
    # 尝试提取 JSON
    json_str = response.strip()
    if "```" in json_str:
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", json_str, re.DOTALL)
        if match:
            json_str = match.group(1).strip()

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError:
        # 尝试找第一个 {...}
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group())
            except json.JSONDecodeError:
                data = {}
        else:
            data = {}

    # 构建候选索引
    candidate_map = {c["hs_code"]: c for c in candidates}

    # 解析推荐结果
    rec = data.get("recommended", {})
    rec_code = rec.get("hs_code", "")
    primary = candidate_map.get(rec_code, candidates[0] if candidates else None)

    primary_result = None
    if primary:
        primary_result = {
            "hs_code": primary["hs_code"],
            "goods_name": primary["goods_name"],
            "confidence": min(100, max(0, int(rec.get("confidence", 80)))),
            "reason": rec.get("reason", ""),
            "elements_summary": primary.get("elements", ""),
        }

    # 解析备选（最多4个）
    alternatives = []
    for alt in data.get("alternatives", [])[:4]:
        alt_code = alt.get("hs_code", "")
        alt_c = candidate_map.get(alt_code)
        if alt_c and alt_code != rec_code:
            alternatives.append({
                "hs_code": alt_c["hs_code"],
                "goods_name": alt_c["goods_name"],
                "confidence": min(100, max(0, int(alt.get("confidence", 70)))),
                "reason": alt.get("reason", ""),
                "elements_summary": alt_c.get("elements", ""),
            })

    return primary_result, alternatives


async def classify_pipeline(
    goods_name: str,
    description: str = None,
) -> dict:
    """
    完整的 RAG 归类 pipeline:
    Embedding → Milvus检索top20 → Reranker重排top5 → LLM推理 → 结构化输出
    """
    # 1. 构建查询文本（名称 + 描述）
    query_text = goods_name
    if description:
        query_text = f"{goods_name} {description}"

    # 2. 向量检索 top 20
    logger.info(f"[RAG] 向量检索: {query_text}")
    query_vector = EmbeddingService.embed(query_text)
    search_hits = VectorStore.search(query_vector, top_k=20, query_text=goods_name)

    if not search_hits:
        return {
            "success": False,
            "query": goods_name,
            "primary_result": None,
            "alternatives": [],
            "error": "未找到相似商品",
        }

    # 3. Reranker 重排 top 5（如果可用）
    candidates = []
    try:
        logger.info(f"[RAG] 检索到 {len(search_hits)} 条，开始重排")
        doc_texts = [hit["goods_name"] for hit in search_hits]
        reranked = RerankerService.rerank(query_text, doc_texts, top_k=5)

        # 4. 获取候选详情（含申报要素）
        for idx, score in reranked:
            hit = search_hits[idx]
            hs_code = hit["hs_code"]
            elements_summary = ElementsService.get_summary(hs_code)
            candidates.append({
                "hs_code": hs_code,
                "goods_name": hit["goods_name"],
                "rerank_score": round(score, 4),
                "distance": hit["distance"],
                "elements": elements_summary,
            })
    except Exception as e:
        logger.warning(f"[RAG] Reranker 不可用，使用向量检索结果: {e}")
        # 直接使用向量检索结果（按距离排序）
        for hit in search_hits[:5]:
            hs_code = hit["hs_code"]
            elements_summary = ElementsService.get_summary(hs_code)
            candidates.append({
                "hs_code": hs_code,
                "goods_name": hit["goods_name"],
                "rerank_score": 0.0,
                "distance": hit["distance"],
                "elements": elements_summary,
            })

    logger.info(f"[RAG] 候选准备完成, top5: {[c['hs_code'] for c in candidates]}")

    # 5. LLM 推理
    try:
        user_prompt = USER_PROMPT_TEMPLATE.format(
            goods_name=goods_name,
            description=description or "未提供",
            candidates=format_candidates(candidates),
        )
        llm_response = await LLMService.invoke(SYSTEM_PROMPT, user_prompt)
        primary_result, alternatives = parse_llm_response(llm_response, candidates)
    except Exception as e:
        logger.warning(f"[RAG] LLM 推理失败，使用 rerank 结果: {e}")
        best = candidates[0]
        primary_result = {
            "hs_code": best["hs_code"],
            "goods_name": best["goods_name"],
            "confidence": 80,
            "reason": "基于向量相似度和重排序结果推荐",
            "elements_summary": best.get("elements", ""),
        }
        alternatives = []
        for c in candidates[1:4]:
            alternatives.append({
                "hs_code": c["hs_code"],
                "goods_name": c["goods_name"],
                "confidence": 70,
                "reason": "",
                "elements_summary": c.get("elements", ""),
            })

    return {
        "success": True,
        "query": goods_name,
        "primary_result": primary_result,
        "alternatives": alternatives,
        "error": None,
    }
