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


# HS 章节分组：前2位章节号 → 产品大类编号（类号）
# 参考 HS 协调制度类注，每若干章节归入同一类
HS_SECTION_MAP = {
    "01": 1, "02": 1, "03": 1, "04": 1, "05": 1,
    "06": 2, "07": 2, "08": 2, "09": 2, "10": 2, "11": 2, "12": 2, "13": 2, "14": 2,
    "15": 3, "16": 3, "17": 3, "18": 3, "19": 3, "20": 3, "21": 3,
    "22": 4, "23": 4, "24": 4,
    "25": 5, "26": 5, "27": 5,
    "28": 6, "29": 6, "30": 6, "31": 6, "32": 6, "33": 6, "34": 6, "35": 6, "36": 6, "37": 6, "38": 6, "39": 6, "40": 6,
    "41": 7, "42": 7, "43": 7,
    "44": 8, "45": 8, "46": 8, "47": 8, "48": 8, "49": 8,
    "50": 9, "51": 9, "52": 9, "53": 9, "54": 9, "55": 9, "56": 9, "57": 9, "58": 9, "59": 9, "60": 9, "61": 9, "62": 9, "63": 9,
    "64": 10, "65": 10, "66": 10, "67": 10,
    "68": 11, "69": 11, "70": 11,
    "71": 12,
    "72": 13, "73": 13, "74": 13, "75": 13, "76": 13, "77": 13, "78": 13, "79": 13, "80": 13, "81": 13,
    "82": 14, "83": 14,
    "84": 15, "85": 15,
    "86": 16, "87": 16, "88": 16, "89": 16,
    "90": 17, "91": 17, "92": 17,
    "93": 18,
    "94": 19, "95": 19, "96": 19,
    "97": 20,
}


def _get_section(hs_code: str) -> int:
    """根据 HS 编码获取所属类号"""
    chapter = hs_code[:2]
    return HS_SECTION_MAP.get(chapter, 0)


def _filter_by_section(candidates: list[dict], top1_section: int, max_cross_section: int = 2) -> list[dict]:
    """过滤候选：保留同类候选，最多允许 max_cross_section 个跨类候选"""
    same_section = []
    cross_section = []
    for c in candidates:
        sec = _get_section(c["hs_code"])
        if sec == top1_section:
            same_section.append(c)
        else:
            cross_section.append(c)
    # 同类全部保留 + 最多2个跨类（供LLM参考）
    return same_section + cross_section[:max_cross_section]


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

    # 3. 章节预过滤：只对同类候选做 rerank，跨类候选直接按向量距离排序
    top1_section = _get_section(search_hits[0]["hs_code"])
    same_section_hits = [h for h in search_hits if _get_section(h["hs_code"]) == top1_section]
    cross_section_hits = [h for h in search_hits if _get_section(h["hs_code"]) != top1_section]
    logger.info(f"[RAG] top1类={top1_section}, 同类{len(same_section_hits)}条, 跨类{len(cross_section_hits)}条")

    # 4. Reranker 只重排同类候选
    candidates = []
    try:
        logger.info(f"[RAG] 对同类候选重排")
        doc_texts = [hit["goods_name"] for hit in same_section_hits]
        reranked = RerankerService.rerank(query_text, doc_texts, top_k=5)

        for idx, score in reranked:
            hit = same_section_hits[idx]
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
        logger.warning(f"[RAG] Reranker 不可用，同类候选按向量距离排序: {e}")
        for hit in same_section_hits[:5]:
            hs_code = hit["hs_code"]
            elements_summary = ElementsService.get_summary(hs_code)
            candidates.append({
                "hs_code": hs_code,
                "goods_name": hit["goods_name"],
                "rerank_score": 0.0,
                "distance": hit["distance"],
                "elements": elements_summary,
            })

    # 补充2个跨类候选（按向量距离排序），供 LLM 参考
    for hit in cross_section_hits[:2]:
        hs_code = hit["hs_code"]
        elements_summary = ElementsService.get_summary(hs_code)
        candidates.append({
            "hs_code": hs_code,
            "goods_name": hit["goods_name"],
            "rerank_score": 0.0,
            "distance": hit["distance"],
            "elements": elements_summary,
        })

    logger.info(f"[RAG] 候选准备完成: {[c['hs_code'] for c in candidates]}")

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
