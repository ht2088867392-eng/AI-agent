# 系统架构说明

本文描述当前实现中的主要组件、启动生命周期、请求链路和数据存储边界。代码行为以 `app/` 和 `frontend/` 的实际实现为准；如果本文与代码不一致，应优先修正文档或以代码为准，并在变更记录中说明。

## 1. 总体架构

项目是一个本地优先的前后端应用：React/Vite 提供网页界面，FastAPI 提供统一 HTTP 入口，Agent 负责对话编排，长期记忆和知识库分别使用独立的服务与存储。

```mermaid
flowchart LR
    Web[React + Vite 网页] -->|HTTP / SSE| API[FastAPI]
    API --> ChatAPI[Chat API]
    ChatAPI --> Chat[ChatService]
    Chat -->|检索上下文| Memory[MemoryService / Mem0]
    Memory -->|返回相关记忆| Chat
    Chat -->|调用 / 流式事件| Agent[LangGraph Agent]
    Agent --> Model[DeepSeek 聊天模型]
    Agent --> Tools[业务工具 / Skills / MCP]
    Agent <--> Checkpoint[(LangGraph Checkpoint<br/>DB_URI)]
    Chat -->|回复后按策略提取| Memory

    Web -->|增删改查| MemoryAPI[Memory API]
    MemoryAPI --> Memory
    Memory --> MemoryVector[(Mem0 Chroma<br/>MEMORY_DATA_DIR)]
    Memory --> Embedder[Ollama bge-m3]

    Web -->|上传 / 查询 / 删除| KnowledgeAPI[Knowledge API]
    KnowledgeAPI --> Manager[KnowledgeManager]
    Manager --> Worker[单进程后台 Worker]
    Worker --> Parser[解析 / 分块 / 向量化]
    Parser --> KnowledgeVector[(知识库 Chroma<br/>app/knowledge/chroma_db)]
    Manager --> KnowledgeFiles[(托管原文件与解析产物)]
    Manager --> SQL[(关系数据库<br/>DATABASE_URL)]
    Tools -->|knowledge_search| KnowledgeVector

    Extension[浏览器扩展] -->|播放进度 + X-Extension-Token| API
    API --> VideoAPI[Video API]
    VideoAPI --> Video[VideoService]
    Video --> SQL
    Tools -->|查询 / 打开视频| Video
    Video --> Browser[默认浏览器]
```

## 2. 组件职责

| 组件 | 代码入口 | 职责 |
| --- | --- | --- |
| Web 前端 | `frontend/src/` | 聊天、记忆管理、知识库管理、浏览器本地会话和 SSE 进度展示 |
| FastAPI 应用 | `app/main.py` | 注册路由、配置 CORS、管理应用生命周期、托管 `frontend/dist` |
| 聊天服务 | `app/chat/` | 组装请求、检索记忆、运行 Agent、转换公开进度事件、执行自动记忆策略 |
| Agent | `app/agent/agent.py` | 连接模型、技能、业务工具、MCP 工具和 LangGraph checkpoint |
| 长期记忆 | `app/memory/` | 封装 Mem0，提供检索、显式记忆管理和自动提取策略 |
| 知识库 | `app/knowledge/` | 管理文档、后台导入任务、解析分块、向量写入、检索和删除 |
| 视频模块 | `app/video/`、`app/tools/video_tools.py` | 保存观看进度、查询记录、构造续播地址和打开浏览器 |
| 数据库层 | `app/db/`、`migrations/` | SQLModel/SQLAlchemy 会话、视频表和知识库管理表 |

## 3. 启动生命周期

`app.server` 使用 Uvicorn 启动 `app.main:app`，并在 Windows 下显式使用 Selector 事件循环，以兼容 psycopg 异步连接。

应用进入 lifespan 时依次完成：

1. 创建长期记忆服务；如果 Mem0 初始化失败，应用会记录日志并以“记忆不可用”状态继续启动。
2. 创建 LangGraph checkpoint，并执行 `setup()` 确保 checkpoint 表存在。
3. 创建知识库向量服务和 `KnowledgeManager`。
4. 扫描数据库中的知识库文档，恢复中断任务，并启动单进程后台消费者。
5. 将 Agent、记忆服务和知识库管理器放入 `app.state`，供路由使用。
6. 应用关闭时停止知识库消费者，等待当前文件处理完成，再关闭 Agent/checkpoint 与记忆客户端。

生产构建存在时，FastAPI 将 `frontend/dist` 挂载到 `/`；API 路由优先于静态文件路由。没有构建产物时，首页返回 503，并提示先构建前端。

## 4. 聊天请求链路

### 4.1 流式聊天

1. 前端向 `POST /api/v1/chat/messages/stream` 发送 `conversation_id` 和消息正文。
2. `ChatService` 分配 `request_id` 和会话 ID，并使用会话 ID 作为 LangGraph `thread_id`。
3. 如果启用长期记忆，先通过 `MemoryService.context_for()` 检索相关记忆。
4. Agent 进入模型—工具循环，公开模型调用和工具执行的状态；不向前端暴露内部推理、提示词或工具参数。
5. Agent 生成回答后，服务先发送 `reply`，再按记忆策略执行自动提取，最后发送 `done`。
6. 记忆检索或自动写入失败只生成步骤错误，不撤回已经生成的回答。

### 4.2 Agent 的工具调用

Agent 启动时注册业务工具、记忆工具、技能加载工具和可用的 MCP 工具。技能 Markdown 会在构建 Agent 时读入内存，系统提示词只包含技能目录；模型需要时调用 `load_skill` 获取完整技能正文。技能规范见 [`skill-specification.md`](skill-specification.md)，加载过程见 [`models/skill-loading.md`](models/skill-loading.md)。

## 5. 知识库导入链路

知识库采用“管理表 + 托管文件 + 向量库”三部分协同：

1. 前端上传文件和相对路径，API 校验格式、文件大小、批次大小及请求幂等键。
2. `KnowledgeManager` 将上传内容写入 staging 目录，计算 SHA-256，并在数据库中创建导入任务和文档记录。
3. 单进程后台 worker 依次执行解析、结构化分块、嵌入和 Chroma 写入。
4. 只有全部分块写入成功的文档才进入 `ready` 状态并参与检索；处理中或失败文档通过向量服务的 blocked 状态排除。
5. 失败任务记录错误和重试次数；应用重启时会把未完成阶段恢复为 queued。
6. 删除文档时同时处理管理记录、向量记录、托管原文件和解析产物；删除失败时保留可恢复状态。

详细接口、状态机、解析规则和历史数据登记见 [`models/knowledge.md`](models/knowledge.md)。

## 6. 数据存储边界

| 数据 | 存储位置 | 说明 |
| --- | --- | --- |
| 浏览器会话、消息、草稿 | 浏览器 Local Storage | 网页端本地状态，不由聊天 API 提供历史列表 |
| Agent 短期会话 | `DB_URI` 指向的 LangGraph checkpoint | 以 conversation ID/thread ID 恢复 |
| 视频和知识库管理数据 | `DATABASE_URL` | 视频记录、文档、导入任务和任务明细 |
| 长期记忆 | `MEMORY_DATA_DIR` | Mem0 history、向量和运行配置 |
| 知识库原文件 | `KNOWLEDGE_DATA_DIR` | 按 document ID 隔离托管 |
| 知识库向量 | `app/knowledge/chroma_db/` | `knowledge` 集合，元数据包含 document ID 和 chunk 信息 |

这些存储不是同一个事务。备份或迁移知识库时，必须同时考虑数据库管理表、Chroma 目录和托管数据目录。

## 7. 扩展点与限制

- 当前知识库后台消费者是单应用进程模型，不适合未经改造的多进程/多副本部署。
- 技能 Markdown 的 `tools` 字段用于校验和提示，不是代码级权限控制；硬性权限必须在 Python 工具中实现。
- 前端会话存储在浏览器本地；更换端口或浏览器配置后不会自动同步。
- 默认服务绑定 `127.0.0.1`，面向本地个人使用。若暴露到局域网或公网，应补充认证、HTTPS、限流和数据隔离。
