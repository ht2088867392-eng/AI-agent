# 技能加载与按需读取

本文详细解释 `app/agent/skill_loader.py` 和 `app/tools/skill_tools.py` 的职责、主要代码流程，以及它们如何与 Agent 配合。技能 Markdown 的格式规范另见 [`docs/skill-specification.md`](../skill-specification.md)。

## 先理解整体概念

可以把技能系统理解成一本“任务手册”：

- 技能 Markdown 是手册正文，写明某类任务应该按什么步骤处理。
- 技能目录是手册目录，只给 Agent 看技能 ID 和简介。
- `load_skill` 是查阅手册的入口，Agent 需要时传入技能 ID，取得对应正文。
- 视频工具是实际执行动作的能力，例如查询播放记录或打开视频。

因此，技能本身不是 Python 函数，也不会直接运行。它告诉模型怎么组合现有工具；真正读数据、打开浏览器等操作仍由 Python 工具实现。

```mermaid
flowchart LR
    MD[skills/video_watch.md] -->|启动时解析与校验| Loader[skill_loader.py]
    Loader --> Obj[Skill 对象]
    Obj -->|ID + 简介| Catalog[技能目录文本]
    Catalog --> Prompt[Agent 系统提示词]
    Obj -->|建立白名单索引| LoadTool[skill_tools.py: load_skill]
    User[用户请求] --> Agent[LangChain Agent]
    Prompt --> Agent
    Agent -->|需要视频流程时| LoadTool
    LoadTool -->|返回完整正文| Agent
    Agent -->|按步骤调用| Tools[find_latest_video / open_video]
    Tools --> Result[工具结果]
    Result --> Agent
```

## 两个文件分别负责什么

| 文件 | 主要职责 | 不负责什么 |
| --- | --- | --- |
| `app/agent/skill_loader.py` | 找到技能 Markdown、解析 YAML 和正文、校验配置、构造 `Skill` 对象和技能摘要 | 不调用模型，不执行视频业务，不选择用户请求对应的技能 |
| `app/tools/skill_tools.py` | 把已加载的技能做成模型可调用的 `load_skill` 工具，并按技能 ID 返回正文 | 不扫描文件夹，不解析 YAML，不执行视频查询或打开浏览器 |

## `skill_loader.py` 逐段解析

文件：`app/agent/skill_loader.py`

负责从 `app/agent/skills/` 读取顶层 Markdown 技能文件，解析 YAML front matter，校验配置，并构造不可变的 `Skill` 对象。它不调用模型，也不执行视频或其他业务操作。

### 导入和类型

```python
from __future__ import annotations
import re
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
import yaml
```

- `re` 用于识别 Markdown 开头的 YAML 区域和限制技能 ID 格式。
- `Collection` 描述可供集合操作的工具名称集合，例如 `set[str]`。
- `dataclass` 用于定义结构清楚的技能对象。
- `Path` 用于处理技能目录和文件路径。
- `yaml`（PyYAML）负责解析 front matter。项目依赖需包含 `pyyaml`。
- `from __future__ import annotations` 让类型注解延迟求值，方便使用现代注解语法。

### front matter 正则

```python
FRONTMATTER_PATTERN = re.compile(
    r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)",
    re.DOTALL,
)
```

它要求文件从 YAML front matter 开始，并捕获两个 `---` 之间的内容。捕获到的部分交给 YAML 解析器；第二个 `---` 后的文本是技能正文。

- `\A` 表示必须从整个文件的开头匹配，所以开头不能先有标题或说明。
- 第一个 `---` 表示元数据块开始。
- `(.*?)` 捕获元数据内容；非贪婪匹配在符合结束格式的分隔线处停止。
- `\r?\n` 同时兼容 Windows 和 Unix 换行符。
- 第二个 `---` 表示元数据块结束。
- `re.DOTALL` 让 `.` 可以跨行，因此 YAML 可以包含多行字段。

符合格式的文件开头：

```markdown
---
id: video_watch
version: "1.0"
description: 查询或继续观看视频
tools:
  - find_latest_video
---

正文从这里开始。
```

### 技能 ID 和元数据字段白名单

```python
SKILL_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
ALLOWED_FIELDS = {"id", "version", "description", "tools"}
```

ID 必须以小写英文字母或数字开头，后续只能包含小写字母、数字、下划线和连字符。它是稳定的技能查找键，例如 `video_watch`。

白名单用于发现错误字段或拼写错误。如果 Markdown 写成 `descripton`，加载器不会静默忽略，而会报告不支持的字段。增加 front matter 字段时，需要同步更新这里的白名单和校验逻辑。

### `SkillLoadError`

```python
class SkillLoadError(ValueError):
    """技能文件格式错误或引用了无效工具。"""
```

这是专门表示技能加载配置问题的异常。目录不存在、front matter 格式错误、缺字段、重复 ID 或引用未注册工具时都会抛出它。这样可以和数据库异常、模型调用异常区分开。

它通常在构建 Agent 时发生。如果技能配置无效，构建过程会失败，应该先修复启动错误，再让 Agent 运行。

### `Skill` 数据类

```python
@dataclass(frozen=True)
class Skill:
    id: str
    version: str
    description: str
    tools: tuple[str, ...]
    instructions: str
    source: Path
```

它是 Markdown 解析完成后的内存数据结构。以 `video_watch.md` 为例，加载后的对象概念上相当于：

```python
Skill(
    id="video_watch",
    version="1.0",
    description="查询、查看进度或继续播放视频",
    tools=("find_title_video", "find_latest_video", "open_video"),
    instructions="## 执行规则\n\n1. 用户指定标题时...",
    source=Path(".../app/agent/skills/video_watch.md"),
)
```

| 字段 | 来自哪里 | 用途 |
| --- | --- | --- |
| `id` | YAML `id` | 提示词中展示，也是 `load_skill` 的输入 |
| `version` | YAML `version` | 追踪技能说明版本 |
| `description` | YAML `description` | 作为技能目录摘要提供给模型 |
| `tools` | YAML `tools` | 校验工具名，并随技能正文一起展示给模型 |
| `instructions` | 第二个 `---` 之后的正文 | Agent 调用 `load_skill` 后获得的操作说明 |
| `source` | 扫描到的文件路径 | 追踪技能来源；当前 `load_skill` 不用它重新读文件 |

`frozen=True` 让对象字段在创建后不可重新赋值，减少运行期间无意修改技能元数据的情况。`tuple` 也让 `tools` 使用不可变序列。

### `load_skills()`：扫描整个技能目录

```python
def load_skills(
    skills_dir: Path | None = None,
    *,
    available_tools: Collection[str] | None = None,
) -> tuple[Skill, ...]:
```

参数：

- `skills_dir`：技能目录。未传时使用 `skill_loader.py` 同级的 `skills/`，也就是 `app/agent/skills/`。自定义目录主要用于测试。
- `available_tools`：Agent 实际注册的工具名称集合。传入时会检查技能声明的工具是否存在；不传则跳过这项检查。

实现步骤：

1. 没传 `skills_dir` 时计算默认目录。
2. 用 `is_dir()` 确认目录存在；不存在则抛出 `SkillLoadError`。
3. 创建 `loaded` 列表保存技能，创建 `seen_ids` 集合检查重复 ID。
4. 用 `sorted(skills_dir.glob("*.md"))` 找到第一层的 Markdown 文件，并按文件名排序。
5. 每个文件交给 `_load_one()` 解析和验证。
6. 检查解析出的技能 ID 是否重复；重复时停止并报错。
7. 全部成功后将列表转为元组返回。

返回类型是 `tuple[Skill, ...]`。例如一个文件时，结果类似 `(video_watch_skill,)`；没有 Markdown 文件时会返回空元组，而不是报错。

**扫描范围：** 这里只扫描 `skills/` 目录的顶层 `*.md`，不递归子文件夹。若希望分目录组织技能，需要扩展扫描逻辑。

### `render_skill_catalog()`：生成提示词摘要

```python
def render_skill_catalog(skills: Collection[Skill]) -> str:
    return "\n".join(
        f"- {skill.id}: {skill.description}"
        for skill in skills
    )
```

输入是已经解析的技能集合；输出是多行字符串，例如：

```text
- video_watch: 查询、查看进度或继续播放视频
```

它只包含 ID 和简介，不包含 `instructions`。Agent 可以先看到有哪些能力，但不需要在每轮请求开始时接收所有技能正文。

### `_load_one()`：解析并校验一个文件

这是内部函数，只由 `load_skills()` 调用。它按以下顺序处理单个 Markdown 文件。

#### 读取文件并找到 front matter

```python
text = path.read_text(encoding="utf-8")
match = FRONTMATTER_PATTERN.match(text)
```

读取失败会产生文件系统异常；正则匹配不到 YAML 区块时转换为 `SkillLoadError`，消息会指出文件名和 front matter 要求。

#### 解析 YAML

```python
metadata = yaml.safe_load(match.group(1))
```

`safe_load()` 将 YAML 转为普通 Python 值，例如映射、列表和字符串。YAML 语法错误会被捕获并转换成 `SkillLoadError`，同时保留原始异常 cause，方便排查。

解析结果必须是字典。如果 front matter 是空的、只有列表或其他非映射结构，就会被拒绝。

#### 检查字段集合

```python
unknown_fields = set(metadata) - ALLOWED_FIELDS
missing_fields = required_fields - set(metadata)
```

集合差集 `A - B` 的意思是“在 A 中但不在 B 中的元素”。例如，元数据多写了 `descripton`，它就会出现在 `unknown_fields`；遗漏 `tools`，它就会出现在 `missing_fields`。

当前四个必填字段为 `id`、`version`、`description` 和 `tools`。注意：代码只要求 `version` 字段存在，之后把它转成字符串；没有单独验证版本非空或符合语义版本格式。

#### 验证 ID、简介和列表

ID 必须是符合正则的字符串。简介必须是非空字符串，最后会通过 `.strip()` 去除前后空格。

```python
tools = _string_tuple(metadata["tools"], "tools", path)
```

两者都必须写成 YAML 列表：

```yaml
tools:
  - find_latest_video
```

不能写成单个标量：

```yaml
tools: find_latest_video
```

`_string_tuple()` 检查列表中每一项都是非空字符串，去掉每项两端空格，再转换为元组。`tools` 列表可以为空。

#### 验证技能声明的工具

```python
unknown_tools = set(tools) - set(available_tools)
```

例如技能声明 `find_latest_video`，而 Agent 实际工具列表没有此名称，那么差集就包含该名称，加载器会报错。这能发现技能文档和 Python 工具改名后不一致的问题。

这项验证只说明工具名存在，**并不限制 Agent 只能调用这些工具**。当前 Agent 把所有业务工具统一注册给 `create_agent()`；技能的 `tools` 是校验信息和给模型看的操作提示，不是代码级权限系统。

#### 提取正文并构造对象

```python
instructions = text[match.end():].strip()
```

`match.end()` 是匹配区块之后的位置，所以这里拿到第二个 `---` 后的全部文本。正文去掉首尾空白后必须非空。

最后，加载器把校验过的值传入 `Skill(...)` 并返回。之后 `load_skill` 使用的是这个对象里的正文，不会重新打开文件。

### `_string_tuple()`：验证字符串列表

```python
def _string_tuple(value: object, field: str, path: Path) -> tuple[str, ...]:
```

这个辅助函数用于校验 `tools` 列表，避免重复写相同的校验代码。它依次检查：

1. `value` 必须是 Python `list`，对应 YAML 列表。
2. 每个项目必须是字符串。
3. 每个字符串去掉空格后不能是空字符串。
4. 返回去掉两端空格的 tuple。

例如 `tools: [" open_video "]` 最终成为 `("open_video",)`。

## `skill_tools.py` 逐段解析

文件：`app/tools/skill_tools.py`

这个文件解决的问题是：如何把 Python 中已有的 `Skill` 对象变成 Agent 可以调用的工具。

### `build_load_skill_tool()` 与索引

```python
def build_load_skill_tool(skills: Iterable[Skill]):
    skills_by_id = {skill.id: skill for skill in skills}
```

函数接收 `load_skills()` 返回的技能集合，并建立从 ID 到对象的字典：

```python
{
    "video_watch": Skill(...),
    "memory": Skill(...),
}
```

模型传入 ID 后，程序可以用字典快速查找。字典只包含已加载的技能，因此它也是 `load_skill` 的白名单。

### 用 `@tool` 暴露给 Agent

```python
@tool("load_skill")
def load_skill(skill_id: str) -> str:
    """Load the full instructions for a skill from the available skill catalog."""
```

LangChain 的 `@tool` 会把函数包装为 Agent 可用的工具：

- 工具名为 `load_skill`。
- 参数 schema 根据函数签名生成，参数是字符串 `skill_id`。
- docstring 描述工具用途，模型可据此判断何时调用。
- 返回类型是字符串，工具结果会交还给模型。

模型发出的工具调用参数大致如下：

```json
{"skill_id": "video_watch"}
```

### 处理未知 ID

```python
skill = skills_by_id.get(skill_id)
if skill is None:
    available = ", ".join(sorted(skills_by_id)) or "none"
    return f"Unknown skill ID. Available skills: {available}."
```

查找失败时，工具返回可用 ID。它不会把模型提供的值当作路径来打开，也不会原样回显未知输入。比如传入 `../../.env` 只会得到未知 ID 提示，不会尝试读取 `.env`。

### 返回技能内容

```python
allowed_tools = ", ".join(skill.tools) or "none"
return (
    f"Skill: {skill.id} (version {skill.version})\n"
    f"Description: {skill.description}\n"
    f"Tools intended for this skill: {allowed_tools}\n\n"
    f"{skill.instructions}"
)
```

返回值包含技能 ID、版本、简介、声明的工具名和完整正文。模型随后可依据正文继续调用业务工具。

`allowed_tools` 只是把 Markdown 中声明的名称展示给模型。这个函数没有过滤或动态注册 Python 工具，也没有执行技能正文中的代码。

### 为什么 `build_load_skill_tool()` 要返回工具

它返回装饰后的 `load_skill` 函数。Agent 构建代码可以这样使用：

```python
load_skill_tool = build_load_skill_tool(skills)
agent = create_agent(
    model=model,
    tools=[*video_tools, load_skill_tool],
    system_prompt=prompt,
)
```

闭包让 `load_skill` 函数能访问 `skills_by_id`，不需要每次工具调用都再传入所有技能。

## 从启动到一次技能调用

当前 `app/agent/agent.py` 的 `build_agent()` 负责连接这两个文件：

```python
skills = load_skills(
    available_tools={tool.name for tool in tools}
)
catalog = render_skill_catalog(skills)
prompt = BASE_PROMPT + "\n技能目录：\n" + catalog

agent = create_agent(
    model=model,
    tools=[*tools, build_load_skill_tool(skills)],
    system_prompt=prompt,
    checkpointer=checkpointer,
)
```

一次“继续上次看的视频”请求可以拆成这些阶段：

1. **构建 Agent：** 程序加载技能文件到内存，校验 front matter 和工具引用。
2. **准备目录：** 系统提示词加入 `- video_watch: 查询、查看进度或继续播放视频`，但不加入视频技能的全部规则。
3. **用户提问：** 模型根据请求和目录判断 `video_watch` 相关。
4. **读取技能说明：** 模型调用 `load_skill`，参数为 `{"skill_id": "video_watch"}`。
5. **返回正文：** 工具从内存字典取得对应 `Skill`，把完整规则作为工具结果交给模型。
6. **执行任务：** 模型按技能规则调用 `find_latest_video()`；找到记录且用户要求继续时，再调用 `open_video(url, progress_seconds)`。
7. **回复用户：** 模型依据工具返回值说明结果。

## 一个容易混淆的点：按需进入上下文，不是按需读磁盘

当前实现是**按需把技能正文交给模型**，但不是按需从磁盘读取文件：

- `build_agent()` 调用 `load_skills()` 时，会把 `skills/` 下所有 Markdown 正文读入内存，保存在 `Skill.instructions`。
- 系统提示词只放技能 ID 和简介，所以所有正文不会一开始就占用模型上下文。
- 模型调用 `load_skill` 时，工具从内存对象取正文并返回；它不会再次读取磁盘。

这样实现简单，而且能在 Agent 构建时一次发现所有技能配置错误。代价是正文仍占用应用进程内存；修改技能文件后需要重新构建 Agent（本项目通常是重启助手）才能生效，当前没有热更新。

所以这里的“按需”是正文**按需进入模型上下文**，不是文件**按需从磁盘读取**。

## 安全和权限边界

- `load_skill` 根据内存白名单中的 ID 查找对象，不把模型输入拼成文件路径。
- ID 格式校验和重复 ID 检查减少配置歧义。
- `yaml.safe_load()` 用于解析普通 YAML 数据，不执行任意 Python 对象。
- 技能 Markdown 是给模型看的指引，不是权限边界；模型可能不完全遵循文字规则。
- Agent 当前把全部视频工具和 `load_skill` 一起注册。技能的 `tools` 字段不会限制 Agent 的实际工具权限。
- 需要硬性限制时，应在对应工具代码中校验 URL、路径、参数和用户权限，不能只依赖技能正文。
- 加载器只检查声明的工具名是否存在，不验证模型是否按正确参数调用，也不保证模型会遵循技能流程。

## 常见问题

### `tools` 为什么不会限制工具？

`tools` 用于启动时检查名称是否已注册，并在 `load_skill` 返回内容中显示。真正可调用的工具由 `create_agent(tools=[...])` 决定；当前 Agent 注册了所有业务工具。因此 `tools` 是技能声明和模型提示，不是访问控制。

### 修改 Markdown 后为什么没有变化？

Agent 构建时已经把正文读进内存。保存 Markdown 不会更新现存 `Skill` 对象；重启助手或重新构建 Agent 后才会重新加载。

### `load_skill` 会执行 Markdown 里的代码吗？

不会。工具只把 Markdown 正文作为字符串返回给模型。技能正文应描述自然语言流程；实际执行由单独注册的 Python 工具完成。

## 测试

`tests/test_skill_loading.py` 覆盖三个关键行为：

1. 技能目录摘要包含技能 ID 和简介，但不包含正文。
2. `load_skill("video_watch")` 返回技能正文；未知 ID（包括类似路径的输入）被拒绝。
3. 技能声明未注册的工具时，加载器报错。

运行命令：

```powershell
pytest tests/test_skill_loading.py -q
```

这些是离线单元测试，不调用 DeepSeek、数据库或浏览器。
