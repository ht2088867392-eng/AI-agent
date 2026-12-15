# 视频观看记录模块

## 1. 模块目标

视频模块记录浏览器扩展上报的观看进度，并允许 Agent 查询最近观看的视频、按标题查找记录和从上次进度打开视频。当前默认续播 URL 针对 Bilibili 的 `t` 查询参数，但记录模型保留了 `platform` 字段，便于后续扩展其他平台。

## 2. 代码入口

| 文件 | 职责 |
| --- | --- |
| `app/video/schemas.py` | 视频创建、进度上报和响应模型 |
| `app/video/service.py` | 数据库查询、创建/更新、进度格式化和续播 URL |
| `app/db/models.py` | `VideoRecord` SQLModel 表定义 |
| `app/api/video_records.py` | 扩展上报进度的 HTTP API |
| `app/tools/video_tools.py` | Agent 使用的视频查询和打开工具 |
| `app/browser-extension/` | 浏览器端采集播放进度并调用 API |

## 3. 数据模型

`video_records` 表的核心字段：

| 字段 | 说明 |
| --- | --- |
| `title` | 视频标题 |
| `platform` | 视频平台 |
| `platform_video_id` | 平台内视频 ID |
| `url` | 视频地址 |
| `progress_seconds` | 最近一次播放进度，单位为秒 |
| `duration_seconds` | 视频总时长，可为空 |
| `position_text` | 面向用户显示的时间文本 |
| `last_watched_at` | 最近观看时间 |

`platform` 与 `platform_video_id` 构成唯一约束 `uq_video_platform_video_id`；`last_watched_at` 有索引，用于查询最近观看记录。

## 4. 请求流程

```mermaid
sequenceDiagram
    participant E as 浏览器扩展
    participant A as FastAPI
    participant V as VideoService
    participant D as DATABASE_URL

    E->>A: POST /api/v1/video-records/progress
    A->>A: 校验 X-Extension-Token
    A->>V: report_progress(payload, session)
    V->>D: 按 platform + platform_video_id 查询
    alt 不存在
        V->>D: 插入记录
    else 已存在
        V->>D: 更新进度和观看时间
    end
    V-->>A: record + created
    A-->>E: VideoProgressResponse
```

### 并发首次上报

查询和插入之间存在竞态，因此数据库唯一约束是最终保障。若并发请求导致 `IntegrityError`，服务会回滚失败事务并重新查询已经存在的记录。

## 5. Agent 工具

| 工具 | 用途 |
| --- | --- |
| `find_title_video(name)` | 按标题包含关系查找最近一条记录 |
| `find_latest_video()` | 查询最近观看的视频 |
| `open_video(url, progress_seconds)` | 添加续播时间并在默认浏览器打开 |

典型的“继续上次观看”流程是：

1. Agent 调用 `find_latest_video()`。
2. 从结果取得 `url` 和 `progress_seconds`。
3. 用户确实要求打开或继续播放时，调用 `open_video()`。
4. 根据工具返回的 `opened` 状态向用户说明结果，不能无依据声称浏览器已经打开。

## 6. API

### `POST /api/v1/video-records/progress`

请求必须携带：

```http
X-Extension-Token: <browser_extension_token>
```

请求和响应字段以 `app/video/schemas.py` 为准。接口用于扩展上报，不是网页聊天接口；视频查询和打开主要通过 Agent 工具完成。

## 7. 故障排查

- **401**：检查扩展请求是否发送 `X-Extension-Token`，以及 `.env` 中的 `browser_extension_token`。
- **数据库连接失败**：检查 `DATABASE_URL`、数据库服务和 Alembic migration。
- **重复记录**：检查数据库是否执行了包含唯一约束的 migration，不要只依赖应用层查询。
- **续播时间不生效**：检查 URL 是否可解析，以及 `progress_seconds` 是否大于 0。
- **Agent 查询不到记录**：确认扩展已经成功上报，并检查上报使用的平台和视频 ID 是否稳定。
