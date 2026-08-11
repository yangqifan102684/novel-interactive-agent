# 名著万象 · 多视角互动叙事 Agent 系统

基于四大名著公版 IP 的多视角交互式叙事多 Agent 系统。支持以不同人物、不同时间节点为切入点开启剧情，
通过轻量化互动引导角色行为与剧情走向，实现具备分支推演、剧情收束、多世界线存档能力的开放式结局叙事体验。

## 架构概览

四层分层架构（接入层 → 核心 Agent 层 → 基础能力层 → 数据持久层）：

- **接入层** `app/`：FastAPI 服务、请求校验、响应组装、路由。
- **核心 Agent 层** `agents/`：总控调度 `MasterAgent`、剧情编排 `PlotAgent`、角色演绎 `CharacterAgent` 池、用户管理 `UserAgent`、合规审核 `AuditAgent`。
- **基础能力层** `core/`：全局状态管理器、RAG 检索引擎、记忆管理、Prompt 模板中心、模型调度器、规则化工具集。
- **数据持久层** `db/`：PostgreSQL（ORM）、Milvus 向量库、Redis 缓存、原著语料文件库。

### 核心设计原则

- **唯一真值**：全局世界状态仅有一个写入入口（总控调度 Agent），其余 Agent 只读。
- **视角隔离**：角色 Agent 仅持有自身认知范围内的信息，杜绝上帝视角。
- **分支可控**：大分支数量受限，中微分支自动收束。
- **分层解耦**：各模块职责单一，通过标准化接口交互。

## 目录结构

```
novel-interactive-agent/
├── app/                  # 应用入口（FastAPI）
│   ├── main.py
│   ├── api/routes.py
│   └── schemas/         # 请求/响应与领域数据结构
├── agents/               # 核心 Agent 模块
├── core/                 # 基础能力层
│   └── tools/            # 时间/地理/规则工具
├── db/                   # 数据库层（ORM / 会话 / 迁移）
├── prompts/              # Prompt 模板（.md）
├── data/                 # 原著文本与角色人设数据
├── config/settings.py    # 配置（pydantic-settings）
├── utils/logger.py       # 日志（loguru）
├── tests/                # 单元测试
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
cp .env.example .env   # 填入 LLM_API_KEY 等
```

### 2. 运行

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir .
```

健康检查：`GET /health`；交互接口：`POST /api/v1/interact`、`POST /api/v1/worldline`。

### 3. 容器化

```bash
docker compose up --build
```

## Mock 模式（零外部依赖跑通全流程）

通过 `APP_MOCK=true` 将所有外部依赖（大模型 API、PostgreSQL、Milvus 向量库）替换为内置模拟数据，
无需任何 API Key 或外部服务，即可把单轮交互主流程（11 步）与新世界线创建流程完整跑通。

```bash
# 方式一：环境变量（推荐）
APP_MOCK=true uvicorn app.main:app --host 0.0.0.0 --port 8000

# 方式二：写入 .env
echo "APP_MOCK=true" >> .env
```

Mock 模式下各组件的替身：

- **大模型** `core/model_dispatcher.py`：返回结构化模拟文本（叙事 / 选项 / 分支 / 状态变更），不再发起真实 API 调用。
- **向量检索** `core/rag_engine.py`：注入内置四大名著语料（`core/mock_data.py`），关键词命中，无需 Milvus。
- **数据库** `db/session.py`：使用 SQLite 内存库，无需 PostgreSQL。
- **角色人设** `data/characters/wukong.json`：孙悟空种子人设，角色 Agent 自动加载。

验证全流程：

```bash
APP_MOCK=true python tests/test_mock_flow.py
```

> 说明：Mock 模式用于本地联调、演示与 CI；生产环境置 `APP_MOCK=false`（默认）并填入真实 `LLM_API_KEY`。

## 模型配置（国内模型，可切换）

默认接入 DeepSeek（OpenAI 兼容协议），可在 `.env` 中切换为混元 / 通义等：

- `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`：主模型
- `LLM_FALLBACK_*`：备用模型（主模型失败自动降级）
- `LLM_EMBEDDING_*`：嵌入模型（RAG / 记忆）

无需修改业务代码即可切换模型厂商。

## 交互示例

```bash
curl -X POST http://localhost:8000/api/v1/worldline \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"u1","worldline_id":"wl_demo","character_id":"sun_wukong",
       "user_input":"","action_type":"create_worldline",
       "novel_id":"xiyouji","timeline_node":"大闹天宫"}'
```

## 当前脚手架状态

- 已完成：完整目录结构、四层模块骨架、标准化数据结构、Prompt 模板、工程化配置（Docker/依赖/日志/配置分离）。
- 已实现：模型输出结构化解析（`core/response_parser.py`）、Mock 全流程模式（`APP_MOCK=true`，零外部依赖）、孙悟空角色种子（`data/characters/wukong.json`）。
- 占位待实现（标注 `TODO`）：
  - RAG 真实向量检索（Milvus）与知识图谱查询；
  - PostgreSQL / Redis 真实持久化接入（Mock 模式下暂用 SQLite 内存库）；
  - 真实原著语料文件库接入。
- 流程已贯通：总控调度 Agent 已实现单轮交互主流程（11 步）与新世界线创建流程，并以内存存储跑通。
