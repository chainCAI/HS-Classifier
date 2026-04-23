"""
LangGraph 校验状态机 - 智能申报要素校验
[START] → RETRIEVE → COMPLETENESS_CHECK → AI_VALIDATION → REPORT → [END]

真正使用LLM进行智能分析：
1. 完整性检查 - 是否填写了所有必填项
2. AI智能校验 - 填写内容是否符合该HS编码商品的特征
3. 生成报告 - 综合评分和建议
"""

import logging
from typing import TypedDict
import json
import re

from langgraph.graph import StateGraph, END

from app.services.elements_service import ElementsService
from app.services.llm import LLMService

logger = logging.getLogger(__name__)


class ValidationState(TypedDict):
    # 输入
    hs_code: str
    filled_elements: dict

    # 从数据库获取
    goods_name: str
    declaration_elements: str
    required_elements: list
    all_elements: list

    # 完整性检查
    missing_elements: list
    completeness_score: float

    # AI智能校验结果
    ai_validation: dict  # LLM的智能分析结果

    # 最终报告
    risk_level: str
    overall_score: int
    is_passed: bool
    suggestions: list
    element_check_results: list


def retrieve_requirements(state: ValidationState, db=None) -> dict:
    """节点1: 从数据库获取HS编码的申报要素要求"""
    hs_code = state["hs_code"]
    if db is None:
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            detail = ElementsService.get_detail(db, hs_code)
        finally:
            db.close()
    else:
        detail = ElementsService.get_detail(db, hs_code)

    if not detail:
        return {
            "goods_name": "",
            "declaration_elements": "",
            "required_elements": [],
            "all_elements": [],
            "missing_elements": [{"name": "未知", "suggestion": "未找到该HS编码的申报要素信息"}],
            "completeness_score": 0.0,
            "is_passed": False,
            "risk_level": "high",
            "suggestions": ["未找到该HS编码的申报要素信息，请检查编码是否正确"],
            "overall_score": 0,
            "element_check_results": [],
            "ai_validation": {},
        }

    all_elements = detail.get("elements", [])
    required = [e for e in all_elements if e.get("is_required", True)]

    return {
        "goods_name": detail["goods_name"],
        "declaration_elements": detail["declaration_elements"],
        "required_elements": required,
        "all_elements": all_elements,
    }


def check_completeness(state: ValidationState) -> dict:
    """节点2: 完整性检查 - 比对已填 vs 必填"""
    filled = state["filled_elements"]
    required = state.get("required_elements", [])

    # 标准化已填要素的key
    filled_normalized = {}
    for k, v in filled.items():
        if v and str(v).strip():
            key = k.strip().replace(" ", "").replace("：", ":").replace(":", "")
            filled_normalized[key] = str(v).strip()

    missing = []
    filled_elements_detail = []

    for elem in required:
        elem_name = elem["name"]
        elem_name_norm = elem_name.strip().replace(" ", "").replace("：", "").replace(":", "")

        # 多种匹配方式
        matched_value = None
        if elem_name in filled and filled[elem_name] and str(filled[elem_name]).strip():
            matched_value = str(filled[elem_name]).strip()
        elif elem_name_norm in filled_normalized:
            matched_value = filled_normalized[elem_name_norm]
        else:
            # 模糊匹配
            for k, v in filled.items():
                if v and str(v).strip():
                    k_norm = k.strip().replace(" ", "")
                    if elem_name in k or k in elem_name or elem_name_norm in k_norm:
                        matched_value = str(v).strip()
                        break

        if matched_value:
            filled_elements_detail.append({
                "name": elem_name,
                "value": matched_value,
                "example": elem.get("example"),
                "is_required": True,
            })
        else:
            suggestion = f"请补充「{elem_name}」"
            if elem.get("example"):
                suggestion += f"，示例：{elem['example']}"
            missing.append({
                "name": elem_name,
                "suggestion": suggestion,
                "example": elem.get("example"),
            })

    total_required = len(required) if required else 1
    filled_count = len(filled_elements_detail)
    completeness_score = filled_count / total_required if total_required > 0 else 0

    return {
        "missing_elements": missing,
        "completeness_score": round(completeness_score, 2),
        "element_check_results": filled_elements_detail,
    }


async def ai_validate_elements(state: ValidationState) -> dict:
    """节点3: AI智能校验 - 判断填写内容是否符合该HS编码商品"""
    filled_results = state.get("element_check_results", [])
    goods_name = state.get("goods_name", "")
    hs_code = state["hs_code"]
    declaration_elements = state.get("declaration_elements", "")

    if not filled_results:
        return {
            "ai_validation": {
                "overall_assessment": "未填写任何要素，无法进行AI校验",
                "element_analysis": [],
                "improvement_suggestions": ["请至少填写一项申报要素"],
            }
        }

    try:
        system_prompt = """你是资深海关关员和商品归类专家，精通《商品名称及编码协调制度》及申报要素填报规范。

你的任务是审核申报要素的填写质量：
1. 检查填写内容是否符合该HS编码对应商品的实际情况
2. 判断填写值是否规范、准确、无歧义
3. 识别潜在的填报错误或逻辑矛盾
4. 给出具体的修改建议

输出必须是严格的JSON格式：
{
  "overall_assessment": "总体评价（50字以内）",
  "overall_score": 85,
  "element_analysis": [
    {
      "element_name": "要素名",
      "filled_value": "填写值",
      "is_reasonable": true/false,
      "issues": ["问题1", "问题2"],
      "suggestions": ["建议1", "建议2"]
    }
  ],
  "improvement_suggestions": ["整体改进建议1", "建议2"]
}"""

        elements_text = "\n".join([
            f"- {e['name']}: {e['value']}" + (f" (示例：{e['example']})" if e.get('example') else "")
            for e in filled_results
        ])

        user_prompt = f"""请审核以下申报要素填写：

【商品信息】
HS编码: {hs_code}
商品名称: {goods_name}
原始申报要素要求: {declaration_elements}

【已填写的申报要素】
{elements_text}

请从以下角度分析：
1. 填写的品牌、规格、型号等是否可能真实存在？
2. 材质、用途描述是否准确？
3. 填写内容是否有明显错误？
4. 是否符合该商品的实际情况？

返回JSON格式的分析结果。"""

        response = await LLMService.invoke(system_prompt, user_prompt)

        # 解析LLM返回
        text = response.strip()
        if "```" in text:
            match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
            if match:
                text = match.group(1).strip()

        try:
            ai_result = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    ai_result = json.loads(match.group())
                except json.JSONDecodeError:
                    ai_result = {
                        "overall_assessment": "AI解析失败",
                        "overall_score": 50,
                        "element_analysis": [],
                        "improvement_suggestions": ["AI校验异常，请人工审核"],
                    }
            else:
                ai_result = {
                    "overall_assessment": "AI解析失败",
                    "overall_score": 50,
                    "element_analysis": [],
                    "improvement_suggestions": ["AI校验异常，请人工审核"],
                }

        return {"ai_validation": ai_result}

    except Exception as e:
        logger.warning(f"[LangGraph] AI校验失败: {e}")
        return {
            "ai_validation": {
                "overall_assessment": "AI校验服务暂时不可用",
                "overall_score": 50,
                "element_analysis": [],
                "improvement_suggestions": ["AI校验暂时不可用，已进行完整性检查"],
            }
        }


def generate_final_report(state: ValidationState) -> dict:
    """节点4: 生成最终报告"""
    missing = state.get("missing_elements", [])
    completeness_score = state.get("completeness_score", 0)
    ai_validation = state.get("ai_validation", {})
    filled_results = state.get("element_check_results", [])

    # 计算综合得分
    ai_score = ai_validation.get("overall_score", 50)

    # 完整性权重40%，AI校验权重60%
    if missing:
        overall_score = int(completeness_score * 40)
    else:
        overall_score = int(completeness_score * 40 + (ai_score / 100) * 60)

    # 风险等级
    if missing:
        risk_level = "high"
    elif overall_score >= 85:
        risk_level = "low"
    elif overall_score >= 60:
        risk_level = "medium"
    else:
        risk_level = "high"

    # 生成建议
    suggestions = []

    if missing:
        suggestions.append(f"缺失 {len(missing)} 项必填要素，请补充")
        for m in missing[:3]:
            suggestions.append(f"  • {m['suggestion']}")
    else:
        suggestions.append("✓ 所有必填要素已填写")

    # AI建议
    ai_suggestions = ai_validation.get("improvement_suggestions", [])
    if ai_suggestions:
        suggestions.append("")
        suggestions.append("AI智能分析建议：")
        for s in ai_suggestions[:3]:
            suggestions.append(f"  • {s}")

    # 元素级别的详细结果
    element_details = []
    for elem in filled_results:
        elem_name = elem["name"]
        elem_value = elem["value"]

        # 查找AI分析结果
        ai_analysis = next(
            (a for a in ai_validation.get("element_analysis", []) if a.get("element_name") == elem_name),
            None
        )

        if ai_analysis:
            element_details.append({
                "name": elem_name,
                "value": elem_value,
                "status": "ok" if ai_analysis.get("is_reasonable", True) else "warning",
                "issues": ai_analysis.get("issues", []),
                "suggestions": ai_analysis.get("suggestions", []),
            })
        else:
            element_details.append({
                "name": elem_name,
                "value": elem_value,
                "status": "ok",
                "issues": [],
                "suggestions": [],
            })

    return {
        "overall_score": overall_score,
        "risk_level": risk_level,
        "suggestions": suggestions,
        "is_passed": len(missing) == 0 and overall_score >= 60,
        "element_check_results": element_details,
    }


# 构建 LangGraph 工作流
def build_validation_graph():
    workflow = StateGraph(ValidationState)

    workflow.add_node("retrieve", retrieve_requirements)
    workflow.add_node("completeness", check_completeness)
    workflow.add_node("ai_validation", ai_validate_elements)
    workflow.add_node("report", generate_final_report)

    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "completeness")
    workflow.add_edge("completeness", "ai_validation")
    workflow.add_edge("ai_validation", "report")
    workflow.add_edge("report", END)

    return workflow.compile()


# 编译好的 graph 实例
validation_graph = build_validation_graph()
