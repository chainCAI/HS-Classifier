import React from 'react'
import { Card, Collapse, Tag } from 'antd'

const faqItems = [
  {
    key: '1',
    label: 'HS编码是什么？',
    children: 'HS编码（Harmonized System Code）是国际通用的商品编码标准，用于海关归类、关税计算和贸易统计。中国使用10位HS编码，前6位国际通用，后4位为本国增列。',
  },
  {
    key: '2',
    label: '系统归类结果准确吗？',
    children: '本系统基于 RAG (Retrieval-Augmented Generation) 架构，通过向量检索 → Reranker重排 → LLM推理三阶段给出建议。结果仅供参考，最终以海关认定为准。',
  },
  {
    key: '3',
    label: 'RAG pipeline 是什么？',
    children: (
      <>
        RAG 是 Retrieval-Augmented Generation 的缩写，即检索增强生成。本系统实现了完整的 RAG 链路：
        <Tag color="blue" style={{ margin: '4px 2px' }}>Embedding</Tag>
        将查询文本转为向量
        <Tag color="purple" style={{ margin: '4px 2px' }}>Milvus检索</Tag>
        从向量库中检索最相似的 Top20 候选
        <Tag color="cyan" style={{ margin: '4px 2px' }}>Reranker重排</Tag>
        用 Cross-Encoder 精排 Top5
        <Tag color="green" style={{ margin: '4px 2px' }}>LLM推理</Tag>
        调用大模型从候选中选择最优结果
      </>
    ),
  },
  {
    key: '4',
    label: 'LangGraph 校验是什么？',
    children: '校验流程使用 LangGraph 状态机实现，包含4个节点：RETRIEVE（获取要素要求）→ CHECK（完整性比对）→ LLM_VALIDATE（AI合理性校验）→ REPORT（生成报告）。每个节点职责清晰，可独立扩展。',
  },
  {
    key: '5',
    label: '技术栈有哪些？',
    children: '后端：FastAPI + SQLAlchemy + Milvus Lite + LangChain + LangGraph + bge-m3 Embedding + bge-reranker-v2-m3 + 百炼API。前端：React 18 + Ant Design 5 + Vite + TypeScript。',
  },
]

const HelpPage: React.FC = () => {
  return (
    <div>
      <h1 className="page-title">帮助中心</h1>

      <Card style={{ marginBottom: 24 }}>
        <h2 style={{ fontSize: 18, marginBottom: 16 }}>系统介绍</h2>
        <p style={{ lineHeight: 2 }}>
          海关商品智能归类与申报要素校验系统（HS Classifier v2.0）是一款面向报关企业的 AI 预审工具。
          采用 RAG 全链路架构，帮助企业在提交单一窗口前自查 HS 归类与申报要素，减少退单、减少改单、不耽误船期。
        </p>
      </Card>

      <Card style={{ marginBottom: 24 }}>
        <h2 style={{ fontSize: 18, marginBottom: 16 }}>功能说明</h2>
        <div style={{ lineHeight: 2.2 }}>
          <div><strong>商品智能归类</strong> — 输入商品名称，系统通过 Embedding→Milvus→Reranker→LLM 全链路推荐 HS 编码</div>
          <div><strong>申报要素查询</strong> — 输入 HS 编码，查看该商品对应的申报要素清单和填写规范</div>
          <div><strong>申报要素校验</strong> — 通过 LangGraph 状态机实现四节点校验工作流，检查要素完整性和填写合理性</div>
        </div>
      </Card>

      <Card>
        <h2 style={{ fontSize: 18, marginBottom: 16 }}>常见问题</h2>
        <Collapse items={faqItems} />
      </Card>
    </div>
  )
}

export default HelpPage
