"""
校验业务服务 — 调用 LangGraph 状态机进行智能校验
"""

import logging

from sqlalchemy.orm import Session

from app.rag.graph import validation_graph
from app.services.elements_service import ElementsService

logger = logging.getLogger(__name__)


class ValidationService:
    """申报要素智能校验服务"""

    @staticmethod
    async def validate(
        db: Session,
        hs_code: str,
        filled_elements: dict,
    ) -> dict:
        """执行申报要素智能校验"""
        logger.info(f"[校验] HS编码: {hs_code}, 已填要素: {list(filled_elements.keys())}")

        # 初始化 LangGraph 状态
        initial_state = {
            "hs_code": hs_code,
            "filled_elements": filled_elements,
            "goods_name": "",
            "declaration_elements": "",
            "required_elements": [],
            "all_elements": [],
            "missing_elements": [],
            "completeness_score": 0.0,
            "ai_validation": {},
            "risk_level": "high",
            "overall_score": 0,
            "is_passed": False,
            "suggestions": [],
            "element_check_results": [],
        }

        # 运行 LangGraph
        try:
            result_state = await validation_graph.ainvoke(initial_state)
        except Exception as e:
            logger.error(f"[校验] LangGraph 执行失败: {e}", exc_info=True)
            # 降级：纯规则校验
            result_state = await _fallback_validation(db, hs_code, filled_elements)

        return {
            "hs_code": hs_code,
            "goods_name": result_state.get("goods_name", ""),
            "is_passed": result_state.get("is_passed", False),
            "overall_score": result_state.get("overall_score", 0),
            "completeness_score": result_state.get("completeness_score", 0),
            "risk_level": result_state.get("risk_level", "high"),
            "missing_elements": result_state.get("missing_elements", []),
            "suggestions": result_state.get("suggestions", []),
            "element_check_results": result_state.get("element_check_results", []),
            "ai_validation": result_state.get("ai_validation", {}),
        }


async def _fallback_validation(db: Session, hs_code: str, filled_elements: dict) -> dict:
    """降级方案：纯规则校验"""
    detail = ElementsService.get_detail(db, hs_code)
    if not detail:
        return {
            "hs_code": hs_code,
            "goods_name": "",
            "is_passed": False,
            "overall_score": 0,
            "completeness_score": 0.0,
            "risk_level": "high",
            "missing_elements": [{"name": "未知", "suggestion": "未找到HS编码"}],
            "suggestions": ["未找到该HS编码的申报要素信息"],
            "element_check_results": [],
            "ai_validation": {},
        }

    required = [e for e in detail.get("elements", []) if e.get("is_required", True)]
    missing = []
    filled_count = 0

    for elem in required:
        elem_name = elem["name"]
        if filled_elements.get(elem_name, "").strip():
            filled_count += 1
        else:
            missing.append({
                "name": elem_name,
                "suggestion": f"请补充「{elem_name}" + (f"」，示例：{elem['example']}" if elem.get("example") else "」"),
            })

    total = len(required) if required else 1
    completeness = filled_count / total

    return {
        "hs_code": hs_code,
        "goods_name": detail["goods_name"],
        "is_passed": len(missing) == 0,
        "overall_score": int(completeness * 100),
        "completeness_score": completeness,
        "risk_level": "low" if not missing else "medium" if completeness >= 0.7 else "high",
        "missing_elements": missing,
        "suggestions": ["所有必填要素已填写" if not missing else f"缺失 {len(missing)} 项必填要素"] + ["AI校验暂时不可用"],
        "element_check_results": [],
        "ai_validation": {},
    }
