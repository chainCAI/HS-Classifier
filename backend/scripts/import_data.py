"""
Excel 数据导入脚本
用 openpyxl 读取 Excel，解析申报要素，写入 SQLite
"""

import re
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

import openpyxl
from app.database import SessionLocal
from app.models.tables import HSCode, ElementDict, HSElementMapping, ImportLog


def fix_unmatched_brackets(text: str) -> str:
    """
    修复不匹配的中文括号：
    当左括号后面紧跟分号时，说明原始数据中括号内的枚举项被分号打断，
    右括号丢失了。在每个"左括号后紧跟分号"的位置补上右括号。

    例：  "适用网络种类（蜂窝、无线、以太；品牌（中文名）"
    → "适用网络种类（蜂窝、无线、以太）；品牌（中文名）"
    """
    result = []
    bracket_depth = 0

    for i, char in enumerate(text):
        if char in "\uff08(":
            bracket_depth += 1
            result.append(char)
        elif char in "\uff09)":
            bracket_depth = max(0, bracket_depth - 1)
            result.append(char)
        elif char in "\uff1b;" and bracket_depth > 0:
            # 分号出现在括号内 → 这是括号内容被截断的标志
            # 补上右括号，然后保留分号
            result.append("\uff09")
            bracket_depth -= 1
            result.append(char)
        else:
            result.append(char)

    # 末尾如果有未闭合的括号，补上
    if bracket_depth > 0:
        result.append("\uff09" * bracket_depth)

    return "".join(result)


def split_declaration_elements(raw_text: str) -> list[str]:
    """
    智能分割申报要素，保护括号内的内容不被切开
    输入: "用途；适用网络种类（蜂窝网络、无线网络、有线网络、以太网）；品牌（中文或外文名称）"
    输出: ["用途", "适用网络种类（蜂窝网络、无线网络、有线网络、以太网）", "品牌（中文或外文名称）"]
    """
    if not raw_text:
        return []

    # 按分隔符切分，但跳过括号内的分隔符
    delimiter = "\uff1b" if "\uff1b" in raw_text else (";" if ";" in raw_text else None)

    if delimiter is None:
        # 没有分号分隔符，用逗号或顿号
        delimiter = "\uff0c" if "\uff0c" in raw_text else ("," if "," in raw_text else None)
        if delimiter is None:
            return [raw_text]

    parts = []
    current = []
    bracket_depth = 0

    for char in raw_text:
        if char in "\uff08(":
            bracket_depth += 1
            current.append(char)
        elif char in "\uff09)":
            bracket_depth -= 1
            current.append(char)
        elif char == delimiter and bracket_depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)

    if current:
        parts.append("".join(current))

    return [p.strip() for p in parts if p.strip()]


def parse_declaration_elements(raw_text: str) -> list[dict]:
    """
    解析申报要素原始文本
    输入: "1:品牌类型；2:型号；3:功能（如xxx）"
    输出: [{"name": "品牌类型", "order": 1}, {"name": "型号", "order": 2}, ...]
    """
    if not raw_text:
        return []

    elements = []

    # 先修复不匹配的括号，再分割
    fixed_text = fix_unmatched_brackets(raw_text)
    parts = split_declaration_elements(fixed_text)

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # 去掉前导序号 "1:" "2." 等
        cleaned = re.sub(r"^[\d]+[：:.\uff0e]\s*", "", part).strip()
        if not cleaned:
            continue

        # 尝试提取要素名和示例 "要素名（示例）" 或 "要素名(示例)"
        # 用贪婪匹配找到最后一个右括号，避免嵌套括号被过早截断
        match = re.match(r"^(.+?)[\uff08(](.+)[\uff09)]$", cleaned)
        if match:
            name = match.group(1).strip()
            example = match.group(2).strip()
        else:
            name = cleaned
            example = None

        # 清理 name 中的尾部标点
        name = name.rstrip("\uff0c,. :")

        if name:
            elements.append({
                "name": name,
                "example": example,
                "is_required": True,
            })

    return elements


def import_excel(excel_path: str):
    """导入 Excel 数据到 SQLite"""
    db = SessionLocal()
    success_count = 0
    failed_count = 0
    errors = []
    element_cache = {}

    try:
        print(f"读取 Excel: {excel_path}")
        wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
        ws = wb.active

        total = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            total += 1
            if total <= 0:
                continue

            if not row or not row[0]:
                continue

            try:
                # 读取三列
                hs_code_raw = str(row[0]).strip() if row[0] else ""
                goods_name = str(row[1]).strip() if row[1] else ""
                declaration_elements = str(row[2]).strip() if row[2] else ""

                # HS 编码必须是 10 位数字
                if not re.match(r"^\d{10}$", hs_code_raw):
                    failed_count += 1
                    continue

                hs_code = hs_code_raw

                # 解析要素
                parsed = parse_declaration_elements(declaration_elements)

                # 写入 hs_codes 表
                existing = db.query(HSCode).filter(HSCode.hs_code == hs_code).first()
                if existing:
                    existing.goods_name = goods_name
                    existing.declaration_elements = declaration_elements
                    existing.element_count = len(parsed)
                    existing.updated_at = datetime.now()
                else:
                    db.add(HSCode(
                        hs_code=hs_code,
                        goods_name=goods_name,
                        declaration_elements=declaration_elements,
                        element_count=len(parsed),
                    ))

                # 写入 element_dict 和 hs_element_mapping
                # 先清除旧的 mapping
                db.query(HSElementMapping).filter(
                    HSElementMapping.hs_code == hs_code
                ).delete()

                for order, elem in enumerate(parsed):
                    elem_name = elem["name"]

                    # 维护 element_dict
                    if elem_name not in element_cache:
                        dict_entry = db.query(ElementDict).filter(
                            ElementDict.element_name == elem_name
                        ).first()
                        if not dict_entry:
                            dict_entry = ElementDict(
                                element_name=elem_name,
                                example_pattern=elem.get("example"),
                                usage_count=1,
                            )
                            db.add(dict_entry)
                            db.flush()
                        else:
                            dict_entry.usage_count += 1
                        element_cache[elem_name] = dict_entry.id

                    # 写入 mapping
                    db.add(HSElementMapping(
                        hs_code=hs_code,
                        element_name=elem_name,
                        element_order=order,
                        example_value=elem.get("example"),
                        is_required=elem.get("is_required", True),
                    ))

                success_count += 1
                if success_count % 2000 == 0:
                    db.commit()
                    print(f"  已处理 {success_count} 条...")

            except Exception as e:
                failed_count += 1
                errors.append(f"行 {total}: {str(e)}")
                continue

        db.commit()

    except Exception as e:
        db.rollback()
        print(f"导入失败: {e}")
        raise
    finally:
        # 写入导入日志
        db.add(ImportLog(
            source_file=excel_path,
            total_records=success_count + failed_count,
            success_records=success_count,
            failed_records=failed_count,
            error_details=json.dumps(errors[:50], ensure_ascii=False) if errors else None,
        ))
        db.commit()
        db.close()

    print(f"\n导入完成: 成功 {success_count}, 失败 {failed_count}")
    return success_count, failed_count


if __name__ == "__main__":
    # 先建表
    from init_db import init_db
    init_db()

    excel_path = Path(__file__).parent.parent.parent / "明确商品编码库.xlsx"
    if not excel_path.exists():
        print(f"Excel 文件不存在: {excel_path}")
        sys.exit(1)

    success, failed = import_excel(str(excel_path))

    # 验证
    db = SessionLocal()
    from sqlalchemy import text
    print("\n验证结果:")
    print(f"  商品数: {db.execute(text('SELECT COUNT(*) FROM hs_codes')).scalar()}")
    print(f"  要素种类: {db.execute(text('SELECT COUNT(*) FROM element_dict')).scalar()}")
    print(f"  关联映射: {db.execute(text('SELECT COUNT(*) FROM hs_element_mapping')).scalar()}")
    db.close()
