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


def parse_declaration_elements(raw_text: str) -> list[dict]:
    """
    解析申报要素原始文本
    输入: "1:品牌类型；2:型号；3:功能（如xxx）"
    输出: [{"name": "品牌类型", "order": 1}, {"name": "型号", "order": 2}, ...]
    """
    if not raw_text:
        return []

    elements = []

    # 优先中文分号，次选英文分号
    if "\uff1b" in raw_text:
        parts = raw_text.split("\uff1b")
    elif ";" in raw_text:
        parts = raw_text.split(";")
    elif "\uff0c" in raw_text:
        parts = raw_text.split("\uff0c")
    elif "," in raw_text:
        parts = raw_text.split(",")
    else:
        parts = [raw_text]

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # 去掉前导序号 "1:" "2." 等
        cleaned = re.sub(r"^[\d]+[：:.\uff0e]\s*", "", part).strip()
        if not cleaned:
            continue

        # 尝试提取要素名和示例 "要素名（示例）" 或 "要素名(示例)"
        match = re.match(r"^(.+?)[\uff08(](.+?)[\uff09)]$", cleaned)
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
