# HS-Classifier

<p align="center">
  <strong>海关商品智能归类与申报要素校验系统</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue" alt="Python 3.11" />
  <img src="https://img.shields.io/badge/React-18-61dafb" alt="React 18" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688" alt="FastAPI" />
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License" />
</p>

---

## 项目简介

HS-Classifier 是一个基于 **RAG（检索增强生成）** 技术的海关商品归类辅助系统。它通过 Embedding 向量检索 + CrossEncoder 重排序 + 大语言模型推理的管道，帮助报关人员快速找到最匹配的 HS 商品编码，并利用 LangGraph 状态机对申报要素进行智能校验。


## 系统展示

<p align="center">
  <img src="./img/1.png" width="80%" alt="系统展示 1" />
</p>
<p align="center">
  <img src="./img/2.png" width="80%" alt="系统展示 2" />
</p>
<p align="center">
  <img src="./img/3.png" width="80%" alt="系统展示 3" />
</p>
<p align="center">
  <img src="./img/3_1.png" width="80%" alt="系统展示 3_1" />
</p>
<p align="center">
  <img src="./img/4.png" width="80%" alt="系统展示 4" />
</p>
<p align="center">
  <img src="./img/5.png" width="80%" alt="系统展示 5" />
</p>
<p align="center">
  <img src="./img/6.png" width="80%" alt="系统展示 6" />
</p>
<p align="center">
  <img src="./img/7.png" width="80%" alt="系统展示 7" />
</p>


### 核心功能

| 功能 | 说明 |
|------|------|
| **智能商品归类** | 输入商品名称和描述，AI 推荐 Top 5 候选 HS 编码及归类理由 |
| **申报要素查询** | 输入 10 位 HS 编码，查看完整的申报要素要求、示例值及必填属性 |
| **申报要素校验** | 基于 LangGraph 四节点状态机，校验要素完整性与填写合理性，输出风险等级 |
| **商品数据库浏览** | 分页浏览 ~1.2 万条 HS 编码数据，支持关键词搜索和编码前缀筛选 |

### 技术亮点

- **RAG 管道**: BAAI/bge-m3 Embedding → Milvus Lite 向量检索 → bge-reranker-v2-m3 精排 → 通义千问 LLM 推理
- **LangGraph 校验**: retrieve → completeness → ai_validate → report 四节点有向状态机
- **多层降级**: Reranker 不可用跳过精排、LLM 失败返回排序结果、LangGraph 异常降级为规则检查
- **轻量部署**: Milvus Lite 进程内运行，SQLite 文件数据库，Docker Compose 一键部署

---

## 系统架构

```
┌──────────────┐     ┌──────────────────────────────────────┐
│              │     │           FastAPI 后端                 │
│   React SPA  │────►│                                       │
│   Ant Design │ API │  RAG Pipeline    LangGraph 校验       │
│              │◄────│  (chain.py)      (graph.py)           │
│              │     │                                       │
└──────────────┘     │  ┌──────────┐  ┌──────────────────┐  │
                     │  │  SQLite   │  │   Milvus Lite    │  │
                     │  │ 关系数据   │  │   向量索引        │  │
                     │  └──────────┘  └──────────────────┘  │
                     └──────────────────────────────────────┘
```


---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Ant Design 5 + Vite 5 |
| 后端 | Python 3.11 + FastAPI + SQLAlchemy 2.0 |
| 向量数据库 | Milvus Lite（进程内） |
| 关系数据库 | SQLite |
| Embedding | BAAI/bge-m3 (1024维) |
| Reranker | BAAI/bge-reranker-v2-m3 |
| LLM | 通义千问 qwen-plus（阿里云百炼 API） |
| RAG 框架 | LangChain + LangGraph |
| 部署 | Docker Compose + Nginx |

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- 约 4GB 可用内存（加载 ML 模型）

### 1. 克隆项目

```bash
git clone https://github.com/your-username/HS-Classifier.git
cd HS-Classifier
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入你的阿里云百炼 API Key：

```
BAILIAN_API_KEY=sk-your-key-here
```

> API Key 获取: [阿里云百炼平台](https://bailian.console.aliyun.com/)

### 3. 一键启动

```bash
bash start.sh
```

首次启动会自动：
- 安装 Python 和 Node.js 依赖
- 初始化 SQLite 数据库
- 导入 HS 编码数据（需要 `明确商品编码库.xlsx` 在项目根目录）

### 4. 构建向量索引（首次运行）

```bash
cd backend
source venv/bin/activate
python scripts/build_index.py
```

> 首次运行会自动下载 bge-m3 模型（约 2GB）。

### 访问地址

| 服务 | URL |
|------|-----|
| 前端 | http://localhost:3000 |
| 后端 API | http://localhost:8000 |
| API 文档 (Swagger) | http://localhost:8000/docs |

---

## Docker 部署

```bash
# 构建前端
cd frontend && npm install && npm run build && cd ..

# 启动所有服务
docker-compose up -d --build
```

访问 http://localhost 即可使用。

---

## 项目结构

```
HS-Classifier/
├── backend/                     # Python 后端
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 配置管理
│   │   ├── models/              # ORM 模型 (4张表)
│   │   ├── schemas/             # Pydantic 数据模型
│   │   ├── routers/             # API 路由
│   │   ├── services/            # 业务逻辑 + ML 服务
│   │   └── rag/                 # RAG 管道 + LangGraph 工作流
│   ├── scripts/                 # 数据库初始化、数据导入、索引构建
│   └── requirements.txt
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── pages/               # 6 个页面组件
│   │   ├── services/api.ts      # API 服务层
│   │   └── styles/              # 全局样式
│   └── package.json
├── docker-compose.yml
├── nginx.conf
└── start.sh / stop.sh
```

---

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/classification/classify` | 智能商品归类 |
| `GET` | `/api/elements/{hs_code}` | 查询申报要素详情 |
| `GET` | `/api/elements` | 分页浏览商品列表 |
| `POST` | `/api/validation/check` | 申报要素校验 |
| `GET` | `/api/stats` | 系统统计 |
| `GET` | `/api/system/status` | 组件状态 |

---

## License

[MIT License](LICENSE)
