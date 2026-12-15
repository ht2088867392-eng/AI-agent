# 代码阅读与设计说明

本文记录当前代码中容易被误解的设计点，帮助维护者快速理解模块边界。它不是历史验收报告；具体功能说明请参阅架构和模块文档。

## VideoService

文件：`app/video/service.py`

### 作用

`VideoService` 负责视频观看记录的增改查和续播 URL 构造。它不负责 HTTP 鉴权，也不直接决定 Agent 何时调用；这些职责分别位于 API 依赖和 Agent 工具层。

### 入口

- `app/api/video_records.py`：浏览器扩展上报播放进度。
- `app/tools/video_tools.py`：Agent 查询最近观看记录、按标题查找记录和打开视频。

### 关键数据

`VideoRecord` 使用 `(platform, platform_video_id)` 唯一约束标识同一视频，并对 `last_watched_at` 建立索引。`progress_seconds` 保存可计算的秒数，`position_text` 保存面向用户的时间文本。

### 为什么要处理 `IntegrityError`

首次上报同一视频时，两个请求可能同时查询为空并尝试插入。数据库唯一约束会让其中一个事务插入失败。服务捕获该异常、回滚事务，再查询已经由另一个请求创建的记录，从而把并发首次上报收敛到同一条记录。

### `platform_video_id` 如何保证唯一

唯一性不是由 Python 查询保证，而是由数据库约束保证：

```python
UniqueConstraint(
    "platform",
    "platform_video_id",
    name="uq_video_platform_video_id",
)
```

这允许不同平台存在相同的站内 ID，同时阻止同一平台重复创建同一视频记录。

### 鉴权边界

`/api/v1/video-records` 路由通过 `verify_extension_token` 校验 `X-Extension-Token`。Agent 内部调用 `VideoService` 时不经过 HTTP，因此也不需要这个扩展请求头；这两条入口的信任边界不同。

## 记忆与对话边界

- LangGraph checkpoint 保存短期对话状态，键是会话对应的 `thread_id`。
- Mem0 保存跨会话长期事实，由 `MemoryService` 负责用户范围、敏感信息和自动提取策略。
- 删除对话只删除 checkpoint，不删除长期记忆；删除记忆也不会删除对话。
- 流式聊天可能先返回 `reply`，再执行自动记忆提取；因此“回答已生成”和“记忆已写入”是两个独立状态。

## 知识库边界

知识库文档的管理状态保存在关系数据库，原文件保存在 `KNOWLEDGE_DATA_DIR`，向量保存在 Chroma。文档只有完成所有分块写入后才可检索。管理表和向量库不共享一个跨存储事务，因此实现了 blocked 状态、失败记录和重启恢复来降低部分写入的影响。

## 维护建议

1. 新增 API 时同步更新路由表、模块文档和 README 的入口说明。
2. 修改数据库模型时同时新增或修改 Alembic migration，并运行 `alembic check`。
3. 修改知识库状态或删除流程时，至少覆盖管理表、Chroma 和托管文件三个层面的测试。
4. 修改技能工具名称时，搜索 `app/agent/skills/`、技能加载测试和 `tools` 注册列表，避免启动时校验失败。
