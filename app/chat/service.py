from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from langchain_core.messages import ToolMessage

from app.memory.policy import MEMORY_MANAGEMENT_TOOLS
from app.chat.schemas import ChatStreamEvent


logger = logging.getLogger(__name__)

TOOL_LABELS = {
    "load_skill": "读取技能说明",
    "knowledge_search": "检索知识库",
    "find_title_video": "按标题查询观看记录",
    "find_latest_video": "查询最近观看记录",
    "open_video": "打开视频",
    "search_user_memories": "查找长期记忆",
    "list_user_memories": "查看长期记忆",
    "remember_user_memory": "保存指定记忆",
    "update_user_memory": "更正长期记忆",
    "forget_user_memory": "删除指定记忆",
}


class ChatService:
    """封装调用 LangGraph 聊天 Agent 的应用服务。"""

    def __init__(self, agent: Any, memory_service: Any | None = None) -> None:
        self.agent = agent
        self.memory_service = memory_service

    async def stream_message(
        self,
        *,
        conversation_id: UUID | None,
        message: str,
    ) -> AsyncIterator[ChatStreamEvent]:
        """Run the Agent once, streaming public status and one complete reply."""
        conversation_id = conversation_id or uuid4()
        request_id = uuid4()
        user_message_id = str(uuid4())

        def emit(event_type, **fields):
            return ChatStreamEvent(
                type=event_type,
                request_id=request_id,
                conversation_id=conversation_id,
                **fields,
            )

        yield emit("start")
        try:
            options = {"config": {"configurable": {"thread_id": str(conversation_id)}}}
            if self.memory_service is not None:
                yield emit("progress", step_id="memory-search", label="查找相关长期记忆", status="running")
                try:
                    memory_context = await self.memory_service.context_for(message)
                except Exception:
                    logger.exception("检索长期记忆失败，继续流式聊天")
                    memory_context = ""
                    yield emit("progress", step_id="memory-search", label="查找相关长期记忆", status="failed", message="记忆检索暂不可用，本轮继续回答")
                else:
                    yield emit("progress", step_id="memory-search", label="查找相关长期记忆", status="completed", message="已取得相关记忆" if memory_context else "未检索到相关记忆")
                options["context"] = {"memory_context": memory_context}

            model_steps = {}
            tool_steps = {}
            memory_tool_used = False
            result = None
            agent_input = {"messages": [{"id": user_message_id, "role": "user", "content": message}]}
            # astream_events emits both the real tool lifecycle and the root
            # graph result. Do not invoke the Agent again to obtain its reply.
            async for event in self.agent.astream_events(agent_input, version="v2", **options):
                kind = event.get("event")
                run_id = str(event.get("run_id", ""))
                name = event.get("name", "")
                data = event.get("data", {})
                if kind == "on_chat_model_start":
                    step_id = f"model-{run_id}"
                    model_steps[run_id] = step_id
                    yield emit("progress", step_id=step_id, label="生成回复与选择操作", status="running")
                elif kind == "on_chat_model_end" and run_id in model_steps:
                    output = data.get("output")
                    yield emit("progress", step_id=model_steps.pop(run_id), label="生成回复与选择操作", status="completed", message="已选择后续操作" if getattr(output, "tool_calls", []) else "本次模型调用已完成")
                elif kind == "on_tool_start":
                    step_id = f"tool-{run_id}"
                    label = TOOL_LABELS.get(name, "执行任务工具")
                    tool_steps[run_id] = (step_id, label)
                    memory_tool_used |= name in MEMORY_MANAGEMENT_TOOLS
                    yield emit("progress", step_id=step_id, label=label, status="running")
                elif kind in {"on_tool_end", "on_tool_error"} and run_id in tool_steps:
                    step_id, label = tool_steps.pop(run_id)
                    state, detail = _tool_progress(data.get("output"), is_error=kind == "on_tool_error")
                    yield emit("progress", step_id=step_id, label=label, status=state, message=detail)
                elif kind == "on_chain_end" and not event.get("parent_ids"):
                    result = data.get("output")

            messages = result.get("messages", []) if isinstance(result, dict) else []
            if not messages:
                raise RuntimeError("Agent 未返回消息")
            reply = _message_content(messages[-1])
            if not reply:
                raise RuntimeError("Agent 返回了空响应")
            yield emit("reply", reply=reply)

            if self.memory_service is not None:
                policy = self.memory_service.policy
                if policy.should_capture_turn(message, memory_tool_used=memory_tool_used):
                    yield emit("progress", step_id="memory-save", label="处理本轮长期记忆", status="running")
                    try:
                        saved = await self.memory_service.add_turn(message, memory_tool_used=memory_tool_used)
                    except Exception:
                        logger.exception("流式聊天的长期记忆写入失败")
                        yield emit("progress", step_id="memory-save", label="处理本轮长期记忆", status="failed", message="记忆写入失败，已生成的回复仍然有效")
                    else:
                        items = saved.get("results", []) if isinstance(saved, dict) else saved if isinstance(saved, list) else []
                        yield emit("progress", step_id="memory-save", label="处理本轮长期记忆", status="completed" if items else "skipped", message="已新增长期记忆" if items else "本轮没有新增长期记忆")
                else:
                    yield emit("progress", step_id="memory-save", label="处理本轮长期记忆", status="skipped", message="根据当前设置或本轮操作，无需自动提取")
            yield emit("done")
        except Exception:
            logger.exception("流式聊天处理失败")
            yield emit("error", message="本轮处理失败，请稍后重试。")

    async def send_message(
        self,
        *,
        conversation_id: UUID | None,
        message: str,
        thread_id: str | None = None,
    ) -> tuple[UUID, str]:
        conversation_id = conversation_id or uuid4()
        user_message_id = str(uuid4())
        agent_input = {"messages": [{
            "id": user_message_id,
            "role": "user",
            "content": message,
        }]}
        invoke_options = {
            "config": {
                "configurable": {
                    "thread_id": thread_id or str(conversation_id),
                },
            },
        }

        if self.memory_service is not None:
            try:
                memory_context = await self.memory_service.context_for(message)
            except Exception:
                logger.exception("检索长期记忆失败，继续处理本轮聊天")
                memory_context = ""
            invoke_options["context"] = {"memory_context": memory_context}

        result = await self.agent.ainvoke(agent_input, **invoke_options)

        messages = result.get("messages", [])
        if not messages:
            raise RuntimeError("Agent 未返回消息")

        reply = _message_content(messages[-1])
        if not reply:
            raise RuntimeError("Agent 返回了空响应")

        if self.memory_service is not None:
            # Checkpoint results include old turns. A memory tool used yesterday
            # must not disable automatic capture on every subsequent turn.
            current_start = next(
                (index for index, item in enumerate(messages)
                 if getattr(item, "id", None) == user_message_id),
                0,
            )
            memory_tool_used = any(
                isinstance(item, ToolMessage) and item.name in MEMORY_MANAGEMENT_TOOLS
                for item in messages[current_start:]
            )
            try:
                await self.memory_service.add_turn(
                    message,
                    memory_tool_used=memory_tool_used,
                )
            except Exception:
                # A Mem0 outage must not turn a successful chat response into an error.
                logger.exception("写入长期记忆失败；本轮聊天回复仍正常返回")

        return conversation_id, reply


def _tool_progress(output: Any, *, is_error: bool = False) -> tuple[str, str]:
    """Describe observable results without disclosing tool data or exceptions."""
    if is_error or getattr(output, "status", None) == "error":
        return "failed", "该操作失败，助手将根据结果继续处理"
    content = getattr(output, "content", output)
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except (ValueError, TypeError):
            content = None
    if isinstance(content, dict):
        if content.get("opened") is False:
            return "failed", "未能确认视频打开成功"
        if content.get("deleted") is False or content.get("updated") is False:
            return "failed", "记忆操作未成功"
        if content.get("found") is False:
            return "completed", "未找到匹配的记录"
        if content.get("saved") is False:
            return "skipped", "本次未新增记忆"
    return "completed", "已收到工具结果"


def _message_content(message: Any) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return "".join(parts)
    return str(content) if content is not None else ""
