from __future__ import annotations

import logging
from typing import Any
from uuid import UUID, uuid4

from langchain_core.messages import ToolMessage

from app.memory.policy import MEMORY_MANAGEMENT_TOOLS


logger = logging.getLogger(__name__)


class ChatService:
    """封装调用 LangGraph 聊天 Agent 的应用服务。"""

    def __init__(self, agent: Any, memory_service: Any | None = None) -> None:
        self.agent = agent
        self.memory_service = memory_service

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
