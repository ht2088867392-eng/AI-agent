# AI Agent

一个基于 FastAPI、LangGraph 与 React 的本地 AI 助手项目，提供网页聊天、对话进度反馈和长期记忆管理；项目还包含视频记录、知识库等后端模块。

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
- [API 与流式响应](#api-与流式响应)
- [测试与构建](#测试与构建)
- [数据与隐私](#数据与隐私)
- [常见问题](#常见问题)
- [相关文档](#相关文档)

## 功能概览

- 基于 LangGraph 的 Agent 对话，支持对话状态检查点。
- React + Vite 网页界面，支持多会话及 SSE 回复进度。
- 基于 Mem0 OSS 的长期记忆：自动提取、检索及网页端增删改查。
- FastAPI 后端，并提供视频记录等 API 模块。
- 后端测试、前端测试与前端生产构建。


## 项目架构

项目采用前后端分离的开发结构：React/Vite 负责网页交互，FastAPI 暴露 HTTP API，LangGraph/LangChain 负责 Agent 编排及对话状态管理。长期记忆由 Mem0 服务封装，向量与记忆历史保存在本地数据目录；视频记录通过 SQLModel/SQLAlchemy 访问关系型数据库。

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

    Extension[浏览器扩展] -->|播放进度 + Token| API
    API --> VideoAPI[视频记录 API]
    VideoAPI --> Video[VideoService]
    Video --> SQL[(关系型数据库<br/>DATABASE_URL)]
```

主要数据职责如下：

- **浏览器本地存储**：网页端对话列表、消息和草稿；不是服务器上的对话记录 API。
- **`DB_URI`**：LangGraph checkpoint，用于恢复 Agent 会话状态；删除对话会删除相应 thread checkpoint。
- **`DATABASE_URL`**：应用关系型数据连接，目前视频观看记录由该数据库持久化。
- **`MEMORY_DATA_DIR`**：Mem0 长期记忆相关本地数据；长期记忆独立于对话 checkpoint。

## 代码目录说明

```text
.
├─ app/
│  ├─ main.py                 # 创建 FastAPI 应用、注册路由、管理 Agent/记忆生命周期并托管前端构建产物
│  ├─ server.py               # Uvicorn 启动入口；配置 Windows 兼容的 Selector 事件循环
│  ├─ config.py               # 从根目录 .env 读取并校验运行配置
│  ├─ agent/                  # Agent 构建、运行上下文、技能发现与加载
│  ├─ api/                    # HTTP 路由、请求依赖及鉴权
│  ├─ chat/                   # 聊天请求/响应模型、聊天服务和 SSE 事件流
│  ├─ memory/                 # Mem0 客户端初始化、长期记忆策略及服务封装
│  ├─ tools/                  # Agent 可调用的记忆、知识库、技能、视频和网页工具
│  ├─ video/                  # 视频数据结构与观看记录业务逻辑
│  ├─ knowledge/              # 知识检索及文档切分相关逻辑
│  └─ db/                     # SQLModel 数据模型与异步数据库会话
├─ frontend/
│  ├─ src/App.tsx             # 网页主界面及页面状态编排
│  ├─ src/api/                # 普通聊天、SSE 聊天及记忆管理 API 客户端
│  ├─ src/components/         # 记忆管理面板、回复进度、图标等 UI 组件
│  ├─ src/chatState.ts        # 聊天状态与消息处理逻辑
│  ├─ src/conversations.ts    # 浏览器本地会话读写及旧版数据迁移
│  └─ tests/                  # 前端测试
├─ app/browser-extension/     # 浏览器扩展：采集并上报视频观看进度
├─ tests/                     # 后端测试
├─ docs/                      # 架构、技能、视频等补充文档
├─ start_web.py               # 前端构建后启动后端的一键入口
├─ pyproject.toml             # Python 项目及依赖定义
└─ frontend/package.json      # 前端依赖与 npm 脚本
```

### 后端请求处理流程

1. `app/main.py` 创建 FastAPI 应用，并在生命周期启动时初始化长期记忆服务和 LangGraph Agent。
2. `app/api/` 将 HTTP 请求路由到对应业务；聊天请求进入 `app/chat/`，视频上报进入 `app/video/`。
3. `ChatService` 负责组织对话输入、调用 Agent，并在需要时触发长期记忆检索或自动提取；`app/chat/streaming.py` 将进度封装为 SSE 事件。
4. Agent 在 `app/agent/` 装配模型、系统指令、技能与工具；业务工具实现集中在 `app/tools/`。
5. 会话 checkpoint、关系型业务数据和长期记忆使用不同的存储路径，职责相互独立。

### 前端职责

`frontend/src/App.tsx` 组合聊天区与记忆面板；`src/api/` 封装后端请求，`chatStream.ts` 消费聊天 SSE；`src/conversations.ts` 管理浏览器本地会话，`src/components/` 放置可复用界面组件。
## 系统要求

- Windows（`start_web.py` 针对 Windows 的事件循环兼容方式配置）或其他可运行 Python/Node.js 的开发环境。
- Python 3.11 或更高版本。
- Node.js 与 npm（建议使用当前受支持的 LTS 版本）。
- PostgreSQL，以及项目使用的模型服务凭据。
- 若启用默认长期记忆：运行中的 Ollama 服务，并已下载配置的嵌入模型（默认 `bge-m3`）。

## 安装与配置

### 1. 安装 Python 依赖

在项目根目录创建并激活虚拟环境，然后安装项目依赖。例如：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e .
```

若使用仓库提供的锁文件和 `uv`，也可运行 `uv sync`。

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

长期记忆相关配置及默认值见[长期记忆](#长期记忆)。敏感配置仅保存在本地 `.env`，请勿粘贴到公开 issue 或提交到 Git。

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

## 测试与构建

在项目根目录运行后端测试：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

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

**Windows 下数据库连接或事件循环报错**

优先使用 `python -m app.server` 或 `start_web.py` 启动，不要直接以未配置 selector loop 的方式调用 Uvicorn。

## 相关文档

- [架构说明](docs/architecture.md)
- [代码审阅记录](docs/review-notes.md)
- [技能规格](docs/skill-specification.md)
- [技能加载说明](docs/models/skill-loading.md)
- [视频模块说明](docs/models/video.md)
- [变更记录](CHANGELOG.md)
