"""User-requested long-term memory management tools."""
from __future__ import annotations

from langchain.tools import tool

from app.memory.service import MemoryNotFoundError, MemoryService


def build_memory_tools(memory_service: MemoryService):
    """Bind memory tools to a server-scoped service; the model never supplies user_id."""

    @tool
    async def search_user_memories(query: str) -> list[dict]:
        """Find the current user's saved memories for an explicit memory-management request."""
        return await memory_service.search(query)

    @tool
    async def list_user_memories() -> list[dict]:
        """List saved memories when the user asks what the assistant remembers."""
        return await memory_service.list_memories()

    @tool
    async def remember_user_memory(content: str) -> dict:
        """Save a durable fact after the user explicitly asks the assistant to remember it."""
        try:
            result = await memory_service.remember(content)
        except ValueError as exc:
            return {"saved": False, "message": str(exc)}
        items = (
            result.get("results", [])
            if isinstance(result, dict)
            else result if isinstance(result, list) else []
        )
        return {
            "saved": bool(items),
            "memories": items,
            "message": "已保存记忆。" if items else "没有提取到可保存的记忆。",
        }

    @tool
    async def update_user_memory(memory_id: str, content: str) -> dict:
        """Update one memory found by search after the user explicitly corrects it."""
        try:
            await memory_service.update(memory_id, content)
        except (MemoryNotFoundError, ValueError) as exc:
            return {"updated": False, "message": str(exc)}
        return {"updated": True, "memory_id": memory_id}

    @tool
    async def forget_user_memory(memory_id: str) -> dict:
        """Delete one specifically identified memory after the user asks to forget it."""
        try:
            await memory_service.delete(memory_id)
        except MemoryNotFoundError as exc:
            return {"deleted": False, "message": str(exc)}
        return {"deleted": True, "memory_id": memory_id}

    return [
        search_user_memories,
        list_user_memories,
        remember_user_memory,
        update_user_memory,
        forget_user_memory,
    ]
