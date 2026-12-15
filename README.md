# AI Agent

一个基于 FastAPI、LangGraph 与 React 的本地 AI 助手项目，提供网页聊天、回复进度、长期记忆管理、知识库文档管理和视频观看记录。知识库支持从网页导入单篇文档、多个文件或文件夹，并在对话中检索已入库的资料。

> 本 README 描述项目当前提供的启动方式与功能。配置项以根目录 `.env.example` 和代码中的设置为准；不要把真实密钥提交到版本库。

## 目录

- [功能概览](#功能概览)
- [项目架构](#项目架构)
- [代码目录说明](#代码目录说明)
- [系统要求](#系统要求)
- [安装与配置](#安装与配置)
- [启动项目](#启动项目)
- [网页功能说明](#网页功能说明)
- [长期记忆](#长期记忆)
- [知识库管理](#知识库管理)
- [API 与流式响应](#api-与流式响应)
- [测试与构建](#测试与构建)
- [数据与隐私](#数据与隐私)
- [常见问题](#常见问题)
- [相关文档](#相关文档)

## 功能概览

- 基于 LangGraph 的 Agent 对话，支持对话状态检查点。
- React + Vite 网页界面，支持多会话及 SSE 回复进度。
- 基于 Mem0 OSS 的长期记忆：自动提取、检索及网页端增删改查。
- 知识库文档管理，支持 MD、TXT、PDF、DOCX 导入，提供任务进度、失败重试、文档详情、分块预览、单篇与批量删除。
- 通过 Chroma 和 Ollama `bge-m3` 检索知识库，按文档编号管理分块，支持历史 Markdown 数据来源核实与登记。
- FastAPI 后端，并提供视频记录等 API 模块。
- 后端测试、前端测试与前端生产构建。


## 项目架构

项目采用前后端分离的开发结构。React/Vite 负责网页交互，FastAPI 暴露 HTTP API，LangGraph/LangChain 负责 Agent 编排及对话状态管理。Mem0 管理长期记忆。知识库由后台任务解析上传文件、调用 Ollama 生成向量并写入 Chroma，关系数据库保存文档与任务状态。视频记录也通过 SQLModel/SQLAlchemy 持久化。

```mermaid
flowchart LR
    Browser[React 网页] -->|HTTP / SSE| API[FastAPI]
    API --> ChatAPI[聊天 API]
    ChatAPI --> Chat[ChatService]
    Chat -->|检索相关记忆| Memory[MemoryService / Mem0]
    Memory -->|记忆上下文| Chat
    Chat -->|调用 / 流式事件| Agent[LangGraph Agent]
    Agent --> Model[DeepSeek 聊天模型]
    Agent --> Tools[业务工具 / Skills]
    Agent <--> Checkpoint[(LangGraph Checkpointer<br/>DB_URI)]
    Chat -->|回复后自动提取| Memory

    Browser -->|记忆管理请求| MemoryAPI[记忆管理 API]
    MemoryAPI --> Memory
    Memory --> Vector[(本地 Chroma)]
    Memory --> Embedder[Ollama 嵌入模型]
    Memory --> Extractor[DeepSeek 记忆处理模型]

    Browser -->|上传、浏览、删除| KnowledgeAPI[知识库管理 API]
    KnowledgeAPI --> Manager[KnowledgeManager]
    Manager --> Parser[文档解析与分块]
    Parser --> Knowledge[KnowledgeService]
    Manager --> Files[(托管原文件与解析产物)]
    Manager --> SQL
    Knowledge --> KnowledgeVector[(知识库 Chroma)]
    Knowledge --> Embedder
    Tools -->|knowledge_search| Knowledge

    Extension[浏览器扩展] -->|播放进度 + Token| API
    API --> VideoAPI[视频记录 API]
    VideoAPI --> Video[VideoService]
    Video --> SQL[(关系型数据库<br/>DATABASE_URL)]
```

主要数据职责如下：

- **浏览器本地存储**：网页端对话列表、消息和草稿；不是服务器上的对话记录 API。
- **`DB_URI`**：LangGraph checkpoint，用于恢复 Agent 会话状态；删除对话会删除相应 thread checkpoint。
- **`DATABASE_URL`** 保存视频观看记录、知识库文档、导入任务及任务明细。
- **`MEMORY_DATA_DIR`**：Mem0 长期记忆相关本地数据；长期记忆独立于对话 checkpoint。
- **`KNOWLEDGE_DATA_DIR`** 保存托管原文件、PDF 解析产物及历史来源审计备份，默认目录为 `app/knowledge/data/`。
- **`app/knowledge/chroma_db/`** 保存知识库向量，使用 `knowledge` 集合。

## 代码目录说明

```text
.
├─ app/
│  ├─ main.py                 # 注册路由、管理 Agent/记忆/知识库后台任务并托管前端
│  ├─ server.py               # Uvicorn 启动入口；配置 Windows 兼容的 Selector 事件循环
│  ├─ config.py               # 从根目录 .env 读取并校验运行配置
│  ├─ agent/                  # Agent 构建、运行上下文、技能发现与加载
│  ├─ api/                    # HTTP 路由、请求依赖及鉴权
│  ├─ chat/                   # 聊天请求/响应模型、聊天服务和 SSE 事件流
│  ├─ memory/                 # Mem0 客户端初始化、长期记忆策略及服务封装
│  ├─ tools/                  # Agent 可调用的记忆、知识库、技能、视频和网页工具
│  ├─ video/                  # 视频数据结构与观看记录业务逻辑
│  ├─ knowledge/              # 文档模型、导入任务、解析分块、向量检索及历史迁移
│  └─ db/                     # SQLModel 数据模型与异步数据库会话
├─ frontend/
│  ├─ src/App.tsx             # 网页主界面及页面状态编排
│  ├─ src/api/                # 聊天、记忆和知识库管理 API 客户端
│  ├─ src/components/         # 知识库页面、记忆面板、回复进度及图标
│  ├─ src/chatState.ts        # 聊天状态与消息处理逻辑
│  ├─ src/conversations.ts    # 浏览器本地会话读写及旧版数据迁移
│  └─ tests/                  # 前端测试
├─ app/browser-extension/     # 浏览器扩展：采集并上报视频观看进度
├─ tests/                     # 后端测试
├─ docs/                      # 架构、技能、视频等补充文档
├─ migrations/                # 视频与知识库数据表的 Alembic 迁移
├─ KNOWLEDGE_MANAGEMENT.md     # 知识库本次实施与验收记录
├─ start_web.py               # 前端构建后启动后端的一键入口
├─ pyproject.toml             # Python 项目及依赖定义
└─ frontend/package.json      # 前端依赖与 npm 脚本
```

### 后端请求处理流程

1. `app/main.py` 创建 FastAPI 应用，在生命周期中恢复知识库未完成任务、启动后台消费者，并初始化长期记忆服务和 LangGraph Agent。
2. `app/api/` 将 HTTP 请求路由到对应业务；聊天请求进入 `app/chat/`，视频上报进入 `app/video/`。
3. `ChatService` 负责组织对话输入、调用 Agent，并在需要时触发长期记忆检索或自动提取；`app/chat/streaming.py` 将进度封装为 SSE 事件。
4. Agent 在 `app/agent/` 装配模型、系统指令、技能与工具；业务工具实现集中在 `app/tools/`。
5. 知识库管理请求进入 `KnowledgeManager`，解析及向量写入在后台执行。Agent 的 `knowledge_search` 工具复用同一个知识库向量服务。
6. 会话 checkpoint、关系型业务数据、长期记忆和知识库文件各自持久化。

### 前端职责

`frontend/src/App.tsx` 组合聊天区、记忆面板和知识库页面。`KnowledgePanel.tsx` 管理文件选择、文档列表、导入进度和删除交互，`src/api/knowledge.ts` 封装对应请求。聊天 SSE 由 `chatStream.ts` 消费，浏览器本地会话由 `src/conversations.ts` 管理。
## 系统要求

- Windows（`start_web.py` 针对 Windows 的事件循环兼容方式配置）或其他可运行 Python/Node.js 的开发环境。
- Python 3.11 或更高版本。
- Node.js 与 npm（建议使用当前受支持的 LTS 版本）。
- PostgreSQL 用于 LangGraph checkpoint，应用关系数据库按 `DATABASE_URL` 配置。现有迁移包含 MySQL 方言操作，本地知识库联调使用 MySQL。
- 知识库入库、检索以及默认长期记忆需要运行中的 Ollama 服务和 `bge-m3` 嵌入模型。
- PDF 导入需要可用的 MinerU 模型与推理环境，源码模块按需加载。

## 安装与配置

### 1. 安装 Python 依赖

在项目根目录创建并激活虚拟环境，然后安装项目依赖。例如：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e .
```

使用仓库锁文件安装依赖时运行 `uv sync --locked`。

### 2. 安装前端依赖

```powershell
cd frontend
npm ci
cd ..
```

### 3. 配置环境变量

复制根目录 `.env.example` 为 `.env`，填写当前环境所需的服务地址与密钥：

```powershell
Copy-Item .env.example .env
```

至少需要根据实际部署填写以下必需配置（具体值取决于你连接的服务）：

| 变量 | 用途 |
| --- | --- |
| `DATABASE_URL` | 应用数据库连接地址 |
| `DB_URI` | LangGraph checkpoint 数据库连接地址 |
| `browser_extension_token` | 浏览器扩展 API 鉴权令牌 |
| `SILICONFLOW_API_KEY` | SiliconFlow 服务密钥 |
| `halion_DEEPSEEK_API_KEY` | DeepSeek 服务密钥 |
| `halion_DEEPSEEK_URL` | DeepSeek API 地址 |
| `xcmapi_GPT_API_KEY` | 配置类要求的 GPT 服务密钥 |
| `xcmapi_GPT_URL` | 配置类要求的 GPT 服务地址 |
| `TAVILY_API_KEY` | Tavily 工具服务密钥 |

长期记忆相关配置及默认值见[长期记忆](#长期记忆)。敏感配置仅保存在本地 `.env`，请勿粘贴到公开 issue 或提交到 Git。

### 4. 迁移应用数据库

配置数据库连接后，在项目根目录运行迁移，再启动应用。

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

知识库迁移 `c8d214knowledge` 新增 `knowledge_documents`、`knowledge_import_jobs` 和 `knowledge_import_items` 三张表。`start_web.py` 负责构建和启动，数据库迁移需要在首次部署及更新迁移后执行。已有知识库向量可按模块说明核实来源并登记到文档列表。[历史数据登记说明](docs/models/knowledge.md#历史数据来源核实与登记)

## 启动项目

### 一键启动（推荐）

在项目根目录运行：

```powershell
.\.venv\Scripts\python.exe start_web.py
```

入口会检查并安装前端依赖（仅当 `frontend/node_modules` 不存在时），构建最新前端，然后启动后端。启动成功后访问 <http://127.0.0.1:8000>。保持该终端进程运行；按 `Ctrl+C` 停止服务。

### 分开启动（开发）

终端一，在项目根目录启动后端：

```powershell
.\.venv\Scripts\python.exe -m app.server
```

终端二，启动 Vite 开发服务器：

```powershell
cd frontend
npm run dev
```

使用 Vite 输出的本地地址访问页面。默认 API 代理适用于开发；如需指定 API 地址，可在 `frontend/.env` 配置 `VITE_API_BASE_URL`。不同访问端口对应不同浏览器本地存储，因此会话列表不会自动跨端口同步。

已构建前端时，也可只启动后端：

```powershell
.\.venv\Scripts\python.exe -m app.server
```

后端默认监听 `127.0.0.1:8000`。健康状态可通过 <http://127.0.0.1:8000/health> 查看；API 文档可通过 <http://127.0.0.1:8000/docs> 查看。

## 网页功能说明

- 左侧用于切换、新建和删除对话，右侧用于查看及管理长期记忆。
- 对话列表、消息和草稿保存在当前浏览器；首次打开时会尝试迁移旧版单会话记录。
- 删除对话会同时删除服务端对应的 LangGraph checkpoint，但不会删除长期记忆。
- 回复期间可以切换或新建对话，已发送请求的结果仍会写回原会话；同一时间仅发送一个请求。
- 记忆面板支持分页浏览、语义搜索、添加、编辑和删除。管理列表不受上下文注入条数限制。
- 左侧“知识库”打开文档管理页，支持文件与文件夹导入、文档筛选、详情、分块预览、导入任务及删除。
- 连接状态表示 Agent 已初始化且后端可访问，每 15 秒刷新；它不表示已探测模型供应商的可用性。
- 记忆服务异常会在面板单独提示，不会清除现有浏览器会话列表。

## 长期记忆

长期用户记忆由 Mem0 OSS 管理；LangGraph checkpoint 仍负责短期对话历史。记忆向量存储使用本地 Chroma 持久化目录 `app/memory/data/`。Mem0 使用项目 DeepSeek 配置进行记忆提取，并通过 Ollama 的 `bge-m3` 模型生成嵌入。

根目录 `.env.example` 列出可配置项：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MEMORY_ENABLED` | `true` | 是否启用 Mem0 服务；设为 `false` 可在不初始化记忆服务的情况下运行聊天服务 |
| `MEMORY_USER_ID` | `local-user` | 记忆所属用户 ID，不可包含空白字符 |
| `MEMORY_DATA_DIR` | `app/memory/data` | 本地记忆数据目录 |
| `MEMORY_AUTO_CAPTURE` | `true` | 是否自动提取记忆；设为 `false` 后仍可显式记住、更新和遗忘 |
| `MEMORY_SEARCH_LIMIT` | `5` | 注入上下文的检索条数上限 |
| `MEMORY_SEARCH_THRESHOLD` | `0.3` | 注入上下文的最低 Mem0 相似度阈值 |
| `MEMORY_CONTEXT_CHAR_LIMIT` | `4000` | 注入上下文的字符上限 |
| `MEMORY_LLM_MODEL` | 以 `.env.example` 为准 | Mem0 使用的提取模型名称 |
| `MEMORY_EMBEDDER_MODEL` | `bge-m3` | Ollama 嵌入模型名称 |
| `MEMORY_EMBEDDING_DIMS` | `1024` | 嵌入向量维度，须与所用模型匹配 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 服务地址 |

确认 Ollama 正在运行，且已拉取配置的模型。若记忆服务不可用，可先设置 `MEMORY_ENABLED=false` 排查聊天主流程；此时长期记忆功能不可用。

## 知识库管理

从左侧进入“知识库”，选择“导入文件”或“导入文件夹”，检查清单后开始导入。文件夹导入会保留每个文件的相对路径，子目录中的同名文件可按路径区分。文件选择器将选中的文件上传到后端，之后在后台执行解析、分块和向量化。

| 格式 | 处理方式 |
| --- | --- |
| `.md` | 按标题结构切分，保留前言、父章节正文和标题上下文 |
| `.txt` | UTF-8 优先，读取失败时尝试 GB18030，再进行文本分块 |
| `.docx` | 提取段落与表格，按文本长度分块 |
| `.pdf` | MinerU 解析，按文本和表格生成分块，解析产物按文档隔离 |

上传进度表示文件传输情况。文档经历等待处理、解析和向量化后显示“可检索”，此时 Agent 可以通过 `knowledge_search` 获取内容。任务进行期间页面约每两秒刷新状态，失败文档可从原导入任务重试。

相同文件内容通过 SHA-256 去重，同名但内容不同的文件创建独立文档。列表支持名称或路径搜索、类型与状态筛选、详情及分块预览。删除以 `document_id` 定位所有分块，并清理项目托管的文件和解析产物。批量删除逐篇返回结果。正在解析或向量化的文档需等待处理结束后删除。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `KNOWLEDGE_DATA_DIR` | `app/knowledge/data` | 托管文件、解析产物及历史审计备份目录 |
| `KNOWLEDGE_MAX_FILE_MB` | `50` | 单文件限制，按 1024 × 1024 字节计算 |
| `KNOWLEDGE_MAX_BATCH_FILES` | `200` | 每批上传的文件数量上限 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | 知识库嵌入模型使用的 Ollama 地址 |

当前后台消费者和 Chroma 写入按单应用进程运行。知识库使用 `bge-m3`，默认检索最多 6 个相关分块。完整架构、状态流转、接口示例、恢复机制和历史来源登记见模块文档。[知识库模块说明](docs/models/knowledge.md)

## API 与流式响应

网页正式聊天使用 `POST /api/v1/chat/messages/stream` 接收 SSE。请求正文示例：

```json
{"conversation_id": null, "message": "你好"}
```

每个 SSE 帧的 `data` 为 JSON，包含 `request_id`、`conversation_id` 和 `type`：

- `start`：确认本轮会话 ID。
- `progress`：报告真实的记忆操作、模型调用或工具执行状态；相同步骤通过 `step_id` 更新。
- `reply`：一次性返回完整回答，网页立即显示；后续仍可能继续处理长期记忆。
- `done`：本轮执行完成。
- `error`：本轮处理失败；开始流式传输后的错误通过事件表达。

长时间没有事件时服务端发送注释心跳。前端不展示模型内部推理、提示词或工具参数，不用定时器伪造进度，也不会在连接中断后自动重发请求。刷新页面后，尚未收到 `done` 的本地消息会标记为“结果未确认”。记忆检索或自动写入失败会显示步骤警告，不会丢弃已经生成的回答。

原有 `POST /api/v1/chat/messages` JSON 接口及命令行调用保持兼容。其他端点请以 `/docs` 中实际注册的 API 为准。

知识库管理接口使用 `/api/v1/knowledge` 前缀。`POST /imports` 上传并创建任务，`GET /imports/{job_id}` 获取处理进度，`GET /documents` 获取文档列表，`GET /documents/{id}/chunks` 预览分块，`DELETE /documents/{id}` 和 `POST /documents/batch-delete` 执行删除。参数与响应详见模块文档。[知识库 API](docs/models/knowledge.md#http-接口)

## 测试与构建

在项目根目录运行后端测试：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

知识库专项测试使用临时 SQLite、真实 Chroma 和确定性测试嵌入，覆盖导入检索、重复检测、同名文件、失败重试、重启恢复、删除隔离和历史来源登记。

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_knowledge.py -q
.\.venv\Scripts\python.exe -m alembic check
```

真实 Ollama 与 MinerU 联调记录见实施文档。其中记录的测试数量与结果对应当次验收，后续以实际执行结果为准。[知识库实施与验收记录](KNOWLEDGE_MANAGEMENT.md)

运行前端测试与生产构建：

```powershell
cd frontend
npm test
npm run build
```

## 数据与隐私

- `.env` 中可能包含数据库凭据、API 密钥和扩展令牌；不要提交或公开分享。
- 对话列表、消息和草稿存储在浏览器本地；LangGraph checkpoint 存储在 `DB_URI` 指向的数据库。
- Mem0 长期记忆默认保存在本地 `app/memory/data/`；该目录应作为用户数据对待，备份或清理前先确认内容。
- 知识库数据备份需覆盖 `DATABASE_URL` 中的管理表、`app/knowledge/chroma_db/` 和 `KNOWLEDGE_DATA_DIR`，建议停服后同步备份。
- PDF 解析的资源使用和外部服务访问取决于本机 MinerU 配置。当前管理 API 面向本地个人使用，服务默认绑定 `127.0.0.1`。
- 模型请求会发送到你在 `.env` 中配置的模型服务；请按相应服务的隐私政策处理敏感信息。

## 常见问题

**网页显示尚未构建**

运行 `npm run build`（在 `frontend` 目录），再重启后端；或者直接用 `start_web.py` 一键构建并启动。

**启动时提示缺少环境变量**

检查根目录 `.env` 是否存在，并确认 `app/config.py` 要求的必需项均已填写。不要把密钥填入 README。

**记忆面板不可用或提示模型错误**

检查 `MEMORY_ENABLED`、DeepSeek 配置、Ollama 地址，以及 Ollama 是否已安装并运行配置的嵌入模型。必要时可临时设置 `MEMORY_ENABLED=false`。

**修改前端后页面没有更新**

开发模式使用 `npm run dev`；一键启动模式会在启动时重新构建。重新构建后若服务正在运行，重启服务以加载新产物。

**知识库管理提示服务未就绪**

先执行 `python -m alembic upgrade head`，确认 `DATABASE_URL` 可连接，再重启应用并查看后台日志。`/health` 当前显示 Agent 与长期记忆状态，知识库管理状态需通过文档列表接口和日志检查。

**文件已上传，但还不能检索**

查看“导入任务”中的解析或向量化阶段。检查 Ollama 和 `bge-m3` 是否可用，PDF 还需检查 MinerU 模型、推理配置和写入权限。任务失败后点击“重试失败文档”。历史向量导入文档列表的流程见模块说明。[知识库运行与排查](docs/models/knowledge.md#运行与故障排查)

**Windows 下数据库连接或事件循环报错**

优先使用 `python -m app.server` 或 `start_web.py` 启动，不要直接以未配置 selector loop 的方式调用 Uvicorn。

## 相关文档

- [架构说明](docs/architecture.md)
- [代码审阅记录](docs/review-notes.md)
- [技能规格](docs/skill-specification.md)
- [技能加载说明](docs/models/skill-loading.md)
- [视频模块说明](docs/models/video.md)
- [知识库模块说明](docs/models/knowledge.md)
- [知识库实施与验收记录](KNOWLEDGE_MANAGEMENT.md)
- [变更记录](CHANGELOG.md)
