# 知识库模块说明

本文描述当前知识库管理与检索实现，供维护后端、前端和本地数据时参考。使用入口与项目启动流程见 README，本次实施记录保存在项目根目录。[项目 README](../../README.md) · [实施与验收记录](../../KNOWLEDGE_MANAGEMENT.md)

## 功能与代码入口

用户可在网页中导入单篇文档、多个文件或整个文件夹，查看文档列表、来源路径、处理状态和分块内容，并执行单篇或批量删除。后台任务负责解析、分块、生成嵌入和写入 Chroma。Agent 在需要知识库资料时调用 `knowledge_search`，取得相关分块用于生成回答。

| 文件 | 职责 |
| --- | --- |
| `frontend/src/App.tsx` | 切换对话与知识库页面 |
| `frontend/src/components/KnowledgePanel.tsx` | 文件清单、上传进度、任务轮询、列表、详情及删除确认 |
| `frontend/src/api/knowledge.ts` | HTTP 请求、上传字节进度和前端数据类型 |
| `app/api/knowledge_recodes.py` | 上传、任务、文档及删除路由，转换服务错误为 HTTP 响应 |
| `app/knowledge/schemas.py` | 批量删除请求结构 |
| `app/knowledge/models.py` | 文档、任务及任务明细的 SQLModel 模型 |
| `app/knowledge/manager.py` | 上传校验、文件保存、队列执行、进度、恢复和删除 |
| `app/knowledge/ingestion.py` | 按格式提取文字并返回 `Document` 分块 |
| `app/knowledge/structure_aware_chunking.py` | Markdown 标题树和结构切分 |
| `app/knowledge/pdf_parser_chunking/service.py` | MinerU PDF 解析及文本、表格分块 |
| `app/knowledge/service.py` | Chroma 读写、检索可见性和 Retriever 兼容接口 |
| `app/knowledge/legacy.py` | 核实历史 Markdown 来源并补充管理元数据 |
| `app/tools/knowledge_tools.py` | Agent 的 `knowledge_search` 工具及共享知识库服务 |
| `app/main.py` | 注册路由，启动和关闭后台消费者 |
| `migrations/versions/c8d214knowledge_create_knowledge_tables.py` | 创建三张知识库管理表 |
| `tests/test_knowledge.py` | 知识库服务与 HTTP 集成测试 |

## 架构

### RAG 中的几个概念

| 概念 | 在本项目中的含义 |
| --- | --- |
| 文档 | 用户上传或经历史来源核实后登记的管理对象，具有稳定 document_id |
| 分块 | 从文档中抽取的可检索文本片段，保留来源和在文档中的序号 |
| 嵌入向量 | bge-m3 将文本转换成数值表示，入库分块与查询使用同一模型 |
| 向量检索 | 在允许检索的分块中比较查询向量，返回最多 k 个相似片段 |
| RAG | 检索增强生成，Agent 获取片段后结合问题生成回答，片段元数据用于追溯来源 |

分块大小会影响上下文完整性、向量数量和查询结果。标题上下文帮助模型理解片段所属章节，重叠文字用于保留切分边界附近的语义。当前入库流程包含解析、分块和向量化，知识库资料在 Agent 调用工具时进入回答上下文。

### 组件关系

```mermaid
flowchart TB
    User[用户] --> UI[KnowledgePanel]
    UI --> Client[knowledge.ts]
    Client -->|HTTP multipart / JSON| Router[知识库管理路由]
    Router --> Manager[KnowledgeManager]
    Manager --> SQL[(DATABASE_URL 管理表)]
    Manager --> Disk[(KNOWLEDGE_DATA_DIR)]
    Manager --> Worker[单个后台消费者]
    Worker --> Parser[parse_document]
    Parser --> Markdown[Markdown 结构切分]
    Parser --> Plain[TXT / DOCX 文本提取与分块]
    Parser --> PDF[MinerU PDF 解析与分块]
    Worker --> VectorService[KnowledgeService]
    VectorService --> Embedder[Ollama bge-m3]
    VectorService --> Chroma[(Chroma knowledge 集合)]
    Agent[LangGraph Agent] --> Tool[knowledge_search]
    Tool --> VectorService
    VectorService -->|相关 Document 分块| Tool
```

`KnowledgeManager` 通过 `AsyncSessionLocal` 使用项目现有应用数据库。`KnowledgeService` 由管理接口与 Agent 工具共用，封装向量写入、状态更新、删除和检索。文件解析及嵌入调用使用 `asyncio.to_thread`，后台消费者逐篇执行任务。

应用启动时读取文档记录，将未完成的入库阶段恢复为 `queued`，重建检索屏蔽集合，并修复已完成文档的 Chroma 可见状态。随后启动后台消费者。正常关闭时等待正在执行的文件完成。

## 数据模型与存储

### 关系数据库

```mermaid
erDiagram
    knowledge_import_jobs ||--o{ knowledge_import_items : contains
    knowledge_documents o|--o{ knowledge_import_items : referenced_by
    knowledge_documents {
        string id PK
        string filename
        text relative_path
        string file_type
        bigint size_bytes
        string content_hash UK
        string status
        int chunk_count
        text error
        boolean legacy
        boolean source_verified
        datetime created_at
        datetime updated_at
    }
    knowledge_import_jobs {
        string id PK
        string request_key UK
        string manifest_hash
        datetime created_at
    }
    knowledge_import_items {
        string id PK
        string job_id FK
        string document_id FK
        text relative_path
        string status
        text error
        int attempts
    }
```

文档管理记录以 `document_id` 为边界。新文档和任务使用 32 位十六进制 UUID。一个导入任务包含多个明细，拒绝的文件可以没有文档编号，内容重复的明细会指向已有文档。

`content_hash` 保存原始文件字节的 SHA-256，并有唯一约束。文档删除成功后将其清空，支持重新导入同一内容。不同文件即使提取后文字相同，只要原始字节不同，也可能分别入库。

任务的总体状态和各状态数量在查询时根据明细计算。任务进行中返回 `running`，结束后返回 `completed` 或 `completed_with_errors`。`attempts` 在每次开始解析时递增。`indexed_chunks` 来自进程内进度，在分批向量写入后更新，重启后随重新处理计算。

### 原文件与解析产物

```text
app/knowledge/
├─ chroma_db/                      # 向量数据，knowledge 集合
└─ data/                           # 默认 KNOWLEDGE_DATA_DIR
   ├─ staging/<upload_uuid>/        # 上传时的临时文件，正常请求结束后清理
   ├─ documents/<document_id>/
   │  ├─ original.md               # 也可能是 original.txt、original.docx、original.pdf
   │  └─ parsed/                   # PDF 的解析产物
   └─ legacy-backups/
      ├─ metadata-<signature>.json # 历史文本与元数据快照
      └─ audit-<signature>.json    # 来源核实报告
```

网页传入的 `relative_path` 用于追踪来源和展示目录层级。实际磁盘目录由后端生成。上传校验拒绝绝对路径、父目录跳转和包含盘符的路径，并检查文件名称及相对路径长度。

### 向量记录

新分块的 ID 为 `{document_id}:{chunk_index}`，索引从零开始，写入采用 `upsert`。向量元数据示例如下。

```json
{
  "document_id": "0123456789abcdef0123456789abcdef",
  "source": "接口规范.docx",
  "relative_path": "项目资料/开发文档/接口规范.docx",
  "chunk_index": 12,
  "kb_state": "ready"
}
```

解析器产生的字符串、数值和布尔元数据也会保留。列表等复杂类型在写入时过滤。历史迁移沿用原有向量记录 ID，只补充文档编号、序号和来源元数据。

## 导入数据流

```mermaid
sequenceDiagram
    actor User as 用户
    participant UI as React 管理页
    participant API as FastAPI
    participant DB as 管理数据库
    participant Disk as 托管文件
    participant Worker as 后台消费者
    participant Ollama as bge-m3
    participant Chroma as Chroma
    User->>UI: 选择文件或文件夹并确认清单
    UI->>API: files + paths + request_key
    API->>Disk: 分段接收并计算文件哈希
    API->>DB: 登记任务、文档和明细
    API->>Disk: 保存文档副本
    API-->>UI: 202 与任务编号
    Worker->>DB: 领取 queued 明细，设置 parsing
    Worker->>Disk: 读取文件并解析、分块
    Worker->>DB: 设置 indexing 与总分块数
    loop 每批最多 32 个分块
        Worker->>Ollama: 生成向量
        Worker->>Chroma: upsert，kb_state 为 staging
    end
    Worker->>DB: 保存 ready 状态
    Worker->>Chroma: 设置 ready
    Worker->>Worker: 解除文档检索屏蔽
    UI->>API: 查询列表与任务进度
    API-->>UI: 文档状态、已写入块数、错误
```

浏览器通过目录选择器取得文件与 `webkitRelativePath`，将文件夹内容作为一批 multipart 请求上传。当前实现每批发送一个 HTTP 上传请求。前端清单会跳过不支持扩展名的文件，直接调用后端的客户端仍会得到逐文件的格式拒绝结果。空文件和超过单文件限制的文件也记录为 `rejected`。

上传百分比由 `XMLHttpRequest.upload` 提供。请求返回 `202` 表示任务已登记。文档列表和最近任务在处理期间约每两秒轮询，解析和嵌入使用阶段状态与分块数量表达进度。

### 格式解析

| 格式 | 当前实现 |
| --- | --- |
| Markdown | UTF-8 读取，按标题树切分。入口使用 `split_level=6`，保留前言、父章节正文和标题链。超长正文按 256 字符、20 字符重叠再次切分。无结构结果时使用 100 字符、20 字符重叠的备用切分 |
| TXT | 首先尝试 UTF-8-SIG，编码错误时尝试 GB18030。使用 512 字符、50 字符重叠的递归切分 |
| DOCX | 使用 python-docx 按顶层顺序读取段落与表格行，将单元格以分隔符连接，再使用 512 字符、50 字符重叠的递归切分 |
| PDF | 按需加载 MinerU，使用 standard 档位、自动 OCR 和图像分析。保存结构化解析产物，文本和表格采用自定义分块，入口目标长度为 512 |

长度参数按字符计算。Markdown 加入标题链后，最终块长度可能超过正文切分长度。PDF 分块按段落和表格处理，目前 `overlap` 参数未应用到实际切分，长度约束也取决于段落及表格结构。空白结果会使导入失败，并向页面返回错误原因。

### 重复检测与请求幂等

| 情况 | 处理 |
| --- | --- |
| 同一 request_key 和相同文件清单 | 返回已有任务 |
| 同一 request_key 用于不同清单 | 返回校验错误 |
| 相同原始文件内容再次上传 | 明细标记 skipped，并关联已有文档 |
| 已存在内容对应失败文档 | 提示到原任务重试，继续保留该文档的内容哈希 |
| 同名但内容不同 | 创建新的 document_id |
| 同一批次的相对路径重复 | 整批请求校验失败 |
| 删除成功后重新导入相同内容 | 新建文档与分块 |

任务清单摘要由相对路径、内容哈希及大小生成，输入顺序也参与计算。网络中断后重试原上传应保持相同 request_key、文件及顺序。网页保留当前清单的请求编号，再次点击上传可以复用。

## 状态、失败与恢复

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> parsing
    parsing --> indexing
    parsing --> failed
    indexing --> ready
    indexing --> failed
    failed --> queued: 原任务重试
    queued --> deleting: 删除
    ready --> deleting: 删除
    failed --> deleting: 删除
    deleting --> deleted
    deleting --> delete_failed
    delete_failed --> deleting: 重试清理
    deleted --> [*]
```

`rejected` 和 `skipped` 属于任务明细状态。删除待处理文档后，其活动明细更新为 `cancelled`。已经完成的导入明细保留原任务结果，文档是否仍可用以文档表为准。

解析和向量化失败会保存 `failed` 与错误信息。已写入的部分向量保留为 `staging`，仍处于检索屏蔽范围。用户重试时将原文档重新排队，处理器先删除该文档的旧向量，再读取托管文件重新解析和写入。

启动恢复会将 `queued`、`parsing`、`indexing` 文档及其活动明细重新置为 `queued`。已保存为 `ready` 的文档会重新设置 Chroma 状态，以补完数据库状态提交后发生中断的情况。`deleting` 和 `delete_failed` 会由后台消费者继续清理，空闲等待约五秒后再次检查任务。

SQL、文件系统和 Chroma 分别提交数据，进程内锁协调导入与删除。跨存储恢复通过文档状态、稳定分块编号、重试前清理和启动恢复实现。当前进度计数仅存于进程内，尚未提供独立任务取消或暂停接口。进程异常退出时，上传暂存文件或尚未提交文档记录的托管目录可能需要按数据库记录核对后清理。

## Agent 检索数据流

```mermaid
sequenceDiagram
    participant Agent as LangGraph Agent
    participant Tool as knowledge_search
    participant Service as KnowledgeService
    participant Ollama as bge-m3
    participant Chroma as Chroma
    Agent->>Tool: 查询文本
    Tool->>Service: search().invoke(query)
    Service->>Chroma: 读取分块元数据
    Service->>Service: 筛选 ready 且未被屏蔽的记录 ID
    Service->>Ollama: embed_query
    Service->>Chroma: 再次读取候选状态，排除期间删除的文档
    Service->>Chroma: 限定 ID 的向量相似度查询
    Chroma-->>Service: 相关文本与元数据
    Service-->>Tool: Document 列表
    Tool-->>Agent: 最多 k 个相关分块
```

默认 `k=6`，`search(k=...)` 保留原有 Retriever 调用方式。查询为空库时直接返回空列表。没有 `kb_state` 的旧向量按历史可用记录处理，便于登记前继续检索。管理器启动时从数据库重建 `blocked_ids`，屏蔽所有非 ready 文档。

当前每次检索会读取集合元数据筛选候选 ID，生成查询向量后再次校验状态。集合规模扩大时需要关注元数据扫描和 ID 列表开销。直接调用 `get_vectorstore()` 获得底层对象时，调用方需自行遵循文档可见性规则。Agent 工具统一走 `search()`。

## 删除数据流

```mermaid
flowchart TD
    Confirm[用户确认文档或批量清单] --> Check[检查文档和处理阶段]
    Check --> Block[加入 blocked_ids 并保存 deleting]
    Block --> State[设置向量状态 deleting]
    State --> Vector[按 document_id 删除分块]
    Vector --> Files[清理托管原文件与解析产物]
    Files --> Complete[保存 deleted，释放内容哈希，分块数归零]
    State -->|异常| Failure[保存 delete_failed 与错误]
    Vector -->|异常| Failure
    Files -->|异常| Failure
    Failure --> Retry[后台或用户再次删除]
    Retry --> Block
```

正在 `parsing` 或 `indexing` 的文档需要完成处理后删除。单篇删除成功返回 `204`，重复删除已删除文档也返回成功。批量删除逐项执行并返回各项结果，一篇失败后继续处理其余文档。

清理范围包括该文档在 Chroma 中的分块和 `documents/{document_id}/` 目录。数据库保留删除状态和导入任务历史。来源核实后保存的历史文档副本也位于该托管目录，用户最初选择文件夹里的文件及历史笔记原目录均保留。

## HTTP 接口

基础路径为 `/api/v1/knowledge`，完整参数校验以应用 `/docs` 和路由实现为准。

| 方法 | 路径 | 输入及行为 | 响应 |
| --- | --- | --- | --- |
| POST | `/imports` | multipart files、JSON 字符串 paths、1–64 字符 request_key | 202，任务及明细 |
| GET | `/imports` | 最近 20 批任务，按创建时间倒序 | 任务数组 |
| GET | `/imports/{job_id}` | 任务编号 | 总数、counts、items、总体状态 |
| POST | `/imports/{job_id}/retry` | 将原任务中仍为 failed 的文档排队 | 更新后的任务 |
| GET | `/documents` | q 最多 255 字符，status、file_type，offset ≥ 0，limit 默认 20、范围 1–100 | items、total |
| GET | `/documents/{document_id}` | 文档编号 | 文档管理信息 |
| GET | `/documents/{document_id}/chunks` | offset ≥ 0，limit 默认 20、范围 1–100 | 分块 items、total |
| DELETE | `/documents/{document_id}` | 文档编号 | 204 |
| POST | `/documents/batch-delete` | ids 数组，1–200 项，重复 ID 去重执行 | 每项 id、deleted、error |

文档列表的 q 是来源相对路径的子串搜索，文件名包含在该路径中。页面筛选类型值为 `md`、`txt`、`pdf`、`docx`。分块接口先读取并按 `chunk_index` 排序，再分页返回。

上传示例在项目根目录执行，文件路径按本机实际情况修改。

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/knowledge/imports `
  -F "files=@E:/资料/产品说明.md" `
  -F 'paths=["资料/产品说明.md"]' `
  -F "request_key=manual-import-001"
```

批量删除请求正文示例如下，实际使用返回的文档编号。

```json
{
  "ids": [
    "0123456789abcdef0123456789abcdef",
    "fedcba9876543210fedcba9876543210"
  ]
}
```

一般错误映射为 `404` 资源不存在、`422` 输入或操作状态校验失败、`502` 底层服务操作异常、`503` 管理器未就绪。批量删除通过每项 `deleted` 和 `error` 表达部分失败。格式不支持、空文件和单文件超限可在已创建任务的 `rejected` 明细中反馈。

## 历史数据来源核实与登记

迁移工具根据向量中的 source 寻找候选 Markdown 原文，使用旧分块行为重新生成文本，再以保留重复次数的内容比较核实来源。

| 核实结果 | 含义与处理 |
| --- | --- |
| exact | 分块文本及重复次数完全匹配，登记文档并保存原文件哈希 |
| appended_text | 原分块能唯一对应当前原文分块，差异只包含末尾追加文字，登记来源并保存版本差异说明 |
| unverified | 缺少原文、来源存在歧义或内容不匹配，保留原向量供检索，跳过管理登记 |

建议在停止应用写入后执行迁移。先完成数据库结构迁移，再运行来源审计。以下使用占位目录，替换成真实 Markdown 根目录。

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.knowledge.legacy --source-root "E:\资料\知识库原文"
.\.venv\Scripts\python.exe -m app.knowledge.legacy --source-root "E:\资料\知识库原文" --apply
```

默认模式只读取并打印审计结果。`--apply` 将原文本和元数据保存为快照，写入核实报告、托管副本和关系数据库记录，再补充 Chroma 元数据。快照包含文本、记录 ID 和元数据，完整向量数据备份应另行覆盖 Chroma 目录。

历史 document_id 由原分块 ID 集合确定性生成，保留旧向量 ID 和文本。`appended_text` 文档的托管副本是核实时原文版本，其历史向量保留原内容，因此不把当前原文件哈希作为精确重复依据。工具重复运行时也会重新核实已登记的历史来源。

在首次实施验收中，本地集合包含 1,238 个分块、17 个 Markdown 来源。16 篇 exact，Copilot 实战文档的 27 个块中有 26 个完全一致，另一个符合追加文字条件。该结论对应当次本地审计，其他环境应依据各自原文重新执行核实。[当次审计与验收背景](../../KNOWLEDGE_MANAGEMENT.md)

## 运行与故障排查

### 安装、配置与迁移

| 项目 | 配置与位置 |
| --- | --- |
| 管理表 | `DATABASE_URL`，使用现有 `AsyncSessionLocal` |
| 知识库迁移 | `c8d214knowledge`，前置版本 `9f5e81e101c9` |
| 托管目录 | `KNOWLEDGE_DATA_DIR`，默认 app/knowledge/data |
| 单文件上限 | `KNOWLEDGE_MAX_FILE_MB`，默认 50，配置范围 1–500 |
| 单批文件数 | `KNOWLEDGE_MAX_BATCH_FILES`，默认 200，配置范围 1–1000 |
| 向量目录和集合 | app/knowledge/chroma_db，knowledge |
| 嵌入 | `OLLAMA_BASE_URL` 指向的 Ollama，模型 bge-m3 |
| PDF | 本机 MinerU 模型、推理配置及模型缓存写入权限 |

路径配置为相对路径时，相对于进程工作目录解析，建议从项目根目录启动。管理接口目前面向本地单用户，使用单应用进程运行后台消费者和 Chroma 写入。模型名称在知识库服务中固定为 bge-m3，调整嵌入模型前应制定向量重建安排。

```powershell
uv sync --locked
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe start_web.py
```

**管理 API 返回 503**

检查迁移版本、数据库连接和托管目录写入权限，修复后重启应用。管理器启动失败时 `app.state.knowledge_manager` 为空。`/health` 当前只显示 Agent 与长期记忆状态，需请求文档列表或查看启动日志判断知识库管理状态。

**入库停留在解析或向量化**

查看导入任务明细和后端日志。TXT、MD 的编码错误或 DOCX 内容损坏会进入 failed。PDF 首次加载模型可能耗时，确认 MinerU 模型完整、GPU 或 CPU 推理配置可用，并允许模型缓存锁文件写入。向量化阶段检查 Ollama 服务及 `bge-m3` 模型。解决原因后在原任务中重试。

**同一文件显示跳过，但已有文档处理失败**

失败文档仍持有内容哈希，应在原任务重试。需要从头导入时，可先删除失败文档，待删除成功后重新选择文件上传。

**删除失败或源文件仍存在**

检查文档的 delete_failed 错误和磁盘权限，再次执行删除。原始来源目录中的文件会继续保留，管理器清理的是项目托管副本。正在解析或向量化的文档完成后才能删除。

**数据库和向量状态不同步**

先停止其他写入进程，检查数据库文档状态、任务明细及 Chroma 中对应 document_id 的元数据。重新启动应用可恢复中断的入库阶段及未完成删除。备份和恢复时同步覆盖三张管理表、Chroma 目录和托管数据目录，减少跨存储版本差异。

### 验证方式

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_knowledge.py -q
.\.venv\Scripts\python.exe -m alembic check
Set-Location frontend
npm test
npm run build
```

专项测试使用临时 SQLite、真实 Chroma 和确定性嵌入，覆盖导入后检索、删除后退出检索、重复与同名处理、部分写入失败、重试、重启恢复、Markdown 与 DOCX 解析、历史来源登记以及 HTTP 接口。PDF 的真实模型解析和实际 Ollama 请求需在具备对应环境时联调。历史验收结果保存在实施记录中。[知识库实施与验收记录](../../KNOWLEDGE_MANAGEMENT.md)
