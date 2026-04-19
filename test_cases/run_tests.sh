#!/bin/bash
# 医疗相关测试集运行脚本 - 跑完自动生成报告

BASE_URL="http://localhost:8000"
PASS=0
FAIL=0
REPORT_FILE="test_cases/test_result_report_v2.md"
DETAILS=""

echo "=========================================="
echo "       HS-Classifier 测试运行"
echo "=========================================="
echo ""

# 写入报告头部
cat > $REPORT_FILE << 'EOF'
# HS-Classifier 测试结果报告

> 自动生成于: $(date "+%Y-%m-%d %H:%M:%S")

---

## 一、商品归类测试

EOF

echo "【一、商品归类测试】"
echo "-------------------------------------------"

for i in 0 1 2 3 4; do
    case=$(cat test_cases/classification_tests.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
c = data['test_cases'][$i]
print(f\"{c['id']}|{c['input']['goods_name']}|{c['expected']['hs_code']}|{c['input'].get('description', '')}\")
")
    id=$(echo $case | cut -d'|' -f1)
    name=$(echo $case | cut -d'|' -f2)
    expected_hs=$(echo $case | cut -d'|' -f3)
    desc=$(echo $case | cut -d'|' -f4)

    echo ""
    echo "测试 $id: $name"

    result=$(curl -s -X POST "$BASE_URL/api/classification/classify" \
        -H "Content-Type: application/json" \
        -d "{\"goods_name\": \"$name\", \"description\": \"$desc\"}")

    actual_hs=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('primary_result',{}).get('hs_code',''))" 2>/dev/null)
    confidence=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('primary_result',{}).get('confidence',0))" 2>/dev/null)
    reason=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('primary_result',{}).get('reason','')[:100])" 2>/dev/null)

    if [ "$actual_hs" = "$expected_hs" ]; then
        status="✓ 通过"
        ((PASS++))
    else
        status="✗ 失败"
        ((FAIL++))
    fi

    echo "  $status (预期: $expected_hs, 实际: $actual_hs)"

    # 追加到报告
    cat >> $REPORT_FILE << EOF

### $id: $name

| 项目 | 内容 |
|------|------|
| 状态 | $status |
| 预期编码 | $expected_hs |
| 实际编码 | $actual_hs |
| 置信度 | $confidence |
| 归类理由 | ${reason}... |

EOF
done

echo ""
echo "-------------------------------------------"
echo "【二、申报要素校验测试】"
echo "-------------------------------------------"

# 申报要素校验测试 (前5个)
cat >> $REPORT_FILE << 'EOF'

---

## 二、申报要素校验测试

EOF

for i in 0 1 2 3 4; do
    hs_code=$(cat test_cases/validation_tests.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
c = data['test_cases'][$i]
print(f\"{c['id']}|{c['input']['hs_code']}|{c['expected_risk']}|{json.dumps(c['input']['filled_elements'], ensure_ascii=False)}\")
")
    id=$(echo "$hs_code" | cut -d'|' -f1)
    code=$(echo "$hs_code" | cut -d'|' -f2)
    expected_risk=$(echo "$hs_code" | cut -d'|' -f3)
    elements=$(echo "$hs_code" | cut -d'|' -f4-)

    echo ""
    echo "测试 $id: HS编码 $code (预期风险: $expected_risk)"

    result=$(curl -s -X POST "$BASE_URL/api/validation/check" \
        -H "Content-Type: application/json" \
        -d "{\"hs_code\": \"$code\", \"filled_elements\": $elements}")

    actual_risk=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('risk_level',''))" 2>/dev/null)
    actual_score=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('overall_score',0))" 2>/dev/null)
    is_passed=$(echo $result | python3 -c "import json,sys; d=json.load(sys.stdin); print('是' if d.get('is_passed',False) else '否')" 2>/dev/null)

    if [ "$actual_risk" = "$expected_risk" ]; then
        status="✓ 通过"
        ((PASS++))
    else
        status="✗ 失败"
        ((FAIL++))
    fi

    echo "  $status (风险: $actual_risk, 得分: $actual_score)"

    # 追加到报告
    cat >> $REPORT_FILE << EOF

### $id: HS编码 $code

| 项目 | 内容 |
|------|------|
| 状态 | $status |
| 预期风险 | $expected_risk |
| 实际风险 | $actual_risk |
| 综合得分 | $actual_score |
| 是否通过 | $is_passed |

EOF
done

# 写入报告尾部
cat >> $REPORT_FILE << EOF

---

## 测试总结

| 指标 | 数值 |
|------|------|
| 通过数 | $PASS |
| 失败数 | $FAIL |
| 通过率 | $(( PASS * 100 / (PASS + FAIL) ))% |

---

## LangSmith 追踪

测试完成后，可在 [LangSmith Dashboard](https://smith.langchain.com/) 查看详细的 LLM 调用追踪：
- 项目名称: HS-Classifier
- 追踪内容: Token 消耗、延迟、Prompt/Response 详情

EOF

echo ""
echo "=========================================="
echo "测试完成: 通过 $PASS, 失败 $FAIL"
echo "报告已生成: $REPORT_FILE"
echo "=========================================="
