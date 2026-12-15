# Agent 技能文档规范

本文档说明本项目 `app/agent/skills/` 下技能 Markdown 文件的格式、校验规则和运行方式。规范以 `app/agent/skill_loader.py` 与 `app/tools/skill_tools.py` 的当前实现为准。

## 文件位置与命名

- 每个技能使用一个独立的 `.md` 文件。
- 技能文件放在 `app/agent/skills/`；加载器只扫描该目录的顶层 `*.md` 文件，不递归子目录。
- 文件名建议与 `id` 一致，例如 `obsidian_search.md` 对应 `id: obsidian_search`，便于维护。当前加载器不强制文件名与 `id` 一致。
- 所有文件使用 UTF-8 编码。
- 开头不要放空行、标题或 UTF-8 BOM，否则 front matter 匹配失败。

## 文件结构

文件必须以 YAML front matter 开头，前后各用一行 `---` 分隔。第二个 `---` 后是非空 Markdown 正文。

```markdown
---
id: obsidian_search
version: "1.0"
description: 搜索 Obsidian 笔记并回答相关问题
tools:
  - obsidian_knowledge_search
---

## 执行规则

1. 先调用 `obsidian_knowledge_search` 检索相关笔记。
2. 根据检索结果回答，并注明笔记来源。
3. 没有找到相关内容时，明确说明，不要编造笔记内容。
```

上例中的 `obsidian_knowledge_search` 是规划中的工具名，仅用于展示格式；当前 Agent 尚未注册该工具，不能直接把此示例加入技能目录。新增实际技能时，请使用已经注册的工具，或先实现并注册对应工具。

Front matter 只允许以下字段，字段名区分大小写：

| 字段 | 必填 | 约束与用途 |
| --- | --- | --- |
| `id` | 是 | 字符串；仅允许小写英文字母、数字、`_`、`-`，且首字符必须是小写字母或数字。所有技能的 ID 必须唯一。 |
| `version` | 是 | 版本值；加载时转换为字符串。建议使用带引号的字符串，例如 `"1.0"`。 |
| `description` | 是 | 非空字符串；展示在 Agent 的技能目录中，简洁说明技能能力和适用任务。 |
| `tools` | 是 | 字符串列表；列出技能执行时预期使用的工具名。列表本身可以为空，但所列名称必须在 Agent 注册的工具中存在。 |

不得添加当前加载器不支持的 front matter 字段。`tools` 必须写成 YAML 列表，列表中的每一项都必须是非空字符串。

## 正文编写建议

正文会在 Agent 调用 `load_skill` 后整体提供给模型。建议按任务流程写成清晰、可执行的规则：

1. 说明适用范围和不适用范围。
2. 给出需要执行的步骤及其先后顺序。
3. 明确哪些情形需要调用工具，以及工具参数应来自哪里。
4. 规定无结果、错误或信息不足时如何处理。
5. 明确不能做的事，例如禁止猜测结果或声称未确认的操作已完成。

技能正文是给 Agent 的操作说明，不会注册工具，也不会改变工具权限。新增工具仍需在代码中实现，并加入 `app/agent/agent.py` 的工具列表；技能的 `tools` 应与已注册工具名一致。

## 加载与使用行为

- 构建 Agent 时，`load_skills()` 读取并校验技能文件；存在格式错误时会抛出 `SkillLoadError`。
- 当前没有热更新机制；修改技能文件后，需要重新构建 Agent（例如重启助手）才能生效。`load_skill` 读取的是构建时保存的技能对象，不会重新读取磁盘文件。
- Agent 的系统提示词中包含技能 ID 和简介目录，不包含完整正文。
- Agent 根据目录判断是否需要技能，再调用 `load_skill` 并传入对应 `id`，获取版本、简介、声明工具和完整正文。
- `tools` 元数据用于启动时检查工具名是否已注册，并向 Agent 展示技能预期使用的工具；它本身不会限制 Agent 的实际工具权限。

## 新增技能检查清单

- [ ] 在 `app/agent/skills/` 新建 `.md` 文件。
- [ ] 文件以合法 YAML front matter 开头，包含五个必填字段。
- [ ] `id` 符合格式且没有与其他技能重复。
- [ ] `tools` 中的名称已注册在 `app/agent/agent.py`；无需工具时可使用 `tools: []`。
- [ ] front matter 后有非空、可执行的 Markdown 说明。
- [ ] 运行技能加载测试：`pytest tests/test_skill_loading.py`。
