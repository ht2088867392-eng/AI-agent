# 知识库管理实施与验收

## 修正后的任务清单

| 任务 | 实施结果 | 输入与依赖 | 输出 | 验收 |
| --- | --- | --- | --- | --- |
| K01 数据模型 | 已实现 | SQLModel、现有 DATABASE_URL | 文档、导入任务、任务明细三张表，Alembic 迁移 | 迁移后 `alembic check` 无结构差异 |
| K02 解析分块 | 已实现 | MD、TXT、DOCX、PDF | 文本分块，Markdown 前言和父章节正文保留，DOCX 段落及表格提取，PDF 按文档隔离产物 | 自动化验证 MD/TXT/DOCX，实际 MinerU PDF 联调 |
| K03 文档标识 | 已实现 | Chroma、bge-m3 | document_id、chunk_index、真实 source、relative_path、kb_state | 同名不同内容独立管理，稳定 ID 重试 |
| K04 后台处理 | 已实现 | K01–K03 | 单应用进程后台消费者、失败记录、重启恢复 | 部分写入失败后重试及模拟重启测试 |
| K05 管理 API | 已实现 | K01–K04 | 上传、任务、列表、详情、分块预览、单篇及批量删除 | HTTP 集成测试 |
| K06 生命周期 | 已实现 | 迁移完成、存储目录可写 | 启动恢复，关闭时等待当前文件处理结束 | 实际应用健康检查 |
| K07 API 客户端 | 已实现 | K05 | 上传进度、请求错误、轮询及中止 | TypeScript 编译及页面联调 |
| K08 管理页面 | 已实现 | React 和现有样式 | 导航、搜索筛选、分页、详情、分块预览和删除确认 | 浏览器验证文档列表、搜索与详情分页 |
| K09 批量导入 | 已实现 | 文件选择器及目录相对路径 | 单文件、多文件、文件夹预览、进度、跳过重复与失败重试 | 子目录同名文件及部分失败测试 |
| K10 删除一致性 | 已实现 | 文档 ID 和状态 | 删除中退出检索，向量和托管文件清理，失败恢复 | 删除成功、删除失败隐藏及重试测试 |
| K11 历史兼容 | 已修正并执行 | 当前实际数据、原始 Markdown、已跟踪 PDF 解析源码 | 17 篇来源登记及 1,238 个分块元数据补齐，审计与元数据备份 | 16 篇精确匹配，1 篇允许原文追加内容，保留原向量 |
| K12 验收 | 已执行 | K01–K11 | 自动化、实际 Ollama、前端构建、页面和 PDF 联调结果 | 具体结果见下文及本次交付说明 |

## 接口

所有路径使用 `/api/v1/knowledge` 前缀。

| 方法与路径 | 输入 | 输出 |
| --- | --- | --- |
| POST `/imports` | multipart files、JSON 数组 paths、request_key | 202，任务及逐篇状态 |
| GET `/imports` | 无 | 最近 20 批任务 |
| GET `/imports/{id}` | 任务编号 | 总数、各状态数量、逐篇阶段、失败原因 |
| POST `/imports/{id}/retry` | 任务编号 | 将失败文档重新排队后的任务 |
| GET `/documents` | q、status、file_type、offset、limit | 文档列表和 total |
| GET `/documents/{id}` | 文档编号 | 来源、大小、分块数、状态、导入时间 |
| GET `/documents/{id}/chunks` | offset、limit | 分块文本、元数据和 total |
| DELETE `/documents/{id}` | 文档编号 | 204 |
| POST `/documents/batch-delete` | JSON ids 数组 | 每篇文档的删除结果与错误 |

上传完成后执行文件解析和向量化。只有整篇完成才进入可检索状态。前端在任务进行期间每两秒刷新进度。

精确文件哈希用于重复检测。重复内容关联已有文档并跳过，同名不同内容创建不同文档。上传连接中断后使用相同 request_key 可安全重试。上传被格式或大小限制拒绝时，需要重新选择合规文件。已接收但处理失败的文件在原任务中重试。

## 部署和启动

在项目根目录执行以下命令。

```powershell
uv sync --locked
.\.venv\Scripts\python.exe -m alembic upgrade head
Set-Location frontend
npm ci
npm run build
Set-Location ..
.\.venv\Scripts\python.exe -m app.server
```

本次已在当前本地数据库应用 `c8d214knowledge`，也已生成前端构建产物。启动后在左侧点击“知识库”。

配置沿用 `.env` 中的 DATABASE_URL 和 OLLAMA_BASE_URL。新增可选配置 KNOWLEDGE_DATA_DIR、KNOWLEDGE_MAX_FILE_MB 和 KNOWLEDGE_MAX_BATCH_FILES，默认分别为 app/knowledge/data、50 MB、200 个文件。使用单个应用进程，后台入库串行执行。PDF 使用本机现有 MinerU 模型与配置。

托管文件保存在 `app/knowledge/data/documents/{document_id}/`，向量继续使用 `app/knowledge/chroma_db` 中的 knowledge 集合。向量模型与原有 bge-m3 一致。

## 历史数据

再次核实后确认，PDF 解析 service.py 已被 Git 跟踪，解析产物及缓存继续忽略。当前历史数据包含 1,238 个分块和 17 个 .md 来源，未发现 source 为 content_list.json 的记录。

审计使用原来的 Markdown 分块行为，与原文逐块比较并保留重复次数。16 篇精确匹配。Copilot实战项目专题.md 的 27 个块中有 26 个完全一致，剩余块只在当前原文末尾追加内容，原分块正文是当前分块的完整前缀。该文档保存核实时的原文件副本，页面显示版本差异说明，向量保留历史内容。该文档不登记当前原文件的重复哈希，以允许导入更新版本。

历史迁移默认只审计，带 --apply 才补充文档 ID。迁移前将旧文本及元数据保存到 data/legacy-backups。原始笔记目录只读取，管理页面的删除清理项目托管的文档副本。

```powershell
.\.venv\Scripts\python.exe -m app.knowledge.legacy --source-root "E:\笔记\我的脑图\AI应用开发学习"
.\.venv\Scripts\python.exe -m app.knowledge.legacy --source-root "E:\笔记\我的脑图\AI应用开发学习" --apply
```

## 验证

知识库专项测试使用临时 SQL 数据库和真实 Chroma，嵌入采用确定性测试模型。覆盖导入前不参与检索、完成后检索、同名不同路径、重复跳过、幂等请求、删除后重导入、部分写入失败、失败重试、进程中断恢复、删除失败隐藏、解析及历史迁移。

另在当前本地 MySQL、Chroma 和 Ollama bge-m3 上完成一次真实 TXT 导入、检索、删除及重新导入验证。在本机运行 MinerU 解析单页 PDF 成功，获得 1 个分块。TXT 与 PDF 验收文档均已清理，Chroma 保持原有 1,238 个历史分块。数据库保留验收任务记录。

全量旧测试存在 9 项 Tavily 技能加载失败，测试夹具只注册了视频和知识库工具，技能目录还包含 Tavily 工具声明。已用 HEAD 原版 skill_loader.py 复现同样错误。当前知识库改动不涉及该技能加载实现。
