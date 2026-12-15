# 项目文档索引

这里存放 AI Agent 的架构、模块设计、开发规范和验收记录。根目录 [`README.md`](../README.md) 适合首次使用者；本目录更适合维护代码、排查问题和扩展功能。

## 快速导航

| 文档 | 适用场景 |
| --- | --- |
| [`architecture.md`](architecture.md) | 理解组件关系、启动生命周期、请求链路和数据存储边界 |
| [`models/knowledge.md`](models/knowledge.md) | 开发或排查知识库导入、解析、向量检索、删除和恢复 |

| [`models/video.md`](models/video.md) | 理解视频扩展上报、观看记录和 Agent 视频工具 |
| [`skill-specification.md`](skill-specification.md) | 新增或修改 Agent 技能 Markdown |
| [`models/skill-loading.md`](models/skill-loading.md) | 理解技能加载器、`load_skill` 和 Agent 调用流程 |
| [`review-notes.md`](review-notes.md) | 查看容易混淆的设计点和维护建议 |

## 按任务查文档

### 我要启动项目

先看根目录 README 的[安装、配置和启动](../README.md#安装与配置)，再看[项目架构](architecture.md)了解启动时会初始化哪些服务。

### 我要新增 Agent 技能

阅读 [`skill-specification.md`](skill-specification.md) 的格式规范，再阅读 [`models/skill-loading.md`](models/skill-loading.md) 的加载流程和权限边界。新增后运行技能加载测试。

### 我要修改知识库

先阅读 [`models/knowledge.md`](models/knowledge.md)，重点关注文档状态、后台任务、Chroma 元数据、删除一致性和重启恢复。

### 我要修改视频记录

阅读 [`models/video.md`](models/video.md) 和 [`review-notes.md`](review-notes.md)，确认 API 鉴权、数据库唯一约束与 Agent 工具入口没有被混淆。

## 文档维护约定

- 文档中的路径、环境变量、API 和状态名称应与代码保持一致。
- 只描述已经实现的行为；规划中的功能应明确标注为“计划”或“未实现”。
- 代码重构涉及组件关系、存储位置或接口时，应同步更新架构图和对应模块文档。
- 验收结果应记录执行日期、命令、环境和结果；不要把一次性测试数字写成永久保证。
- Mermaid 图用于表达关系和流程，复杂接口字段以代码和 OpenAPI `/docs` 为准。
