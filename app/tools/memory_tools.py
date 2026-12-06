"""供 Agent 管理用户长期记忆的工具。"""
from __future__ import annotations

from langchain.tools import tool

from app.memory.service import MemoryNotFoundError, MemoryService


def build_memory_tools(memory_service: MemoryService):
    """将记忆工具绑定到服务端限定用户的服务，用户 ID 不由模型提供。"""

    @tool
    async def search_user_memories(query: str) -> list[dict]:
        """仅在用户明确询问已保存的记忆或要求更正、删除记忆时，按关键词查找当前用户的长期记忆。不要仅为了回答普通问题而调用。"""
        return await memory_service.search(query)

    @tool
    async def list_user_memories() -> list[dict]:
        """仅当用户询问“你记得我什么”或明确要求查看长期记忆列表时调用。"""
        return await memory_service.list_memories()

    @tool
    async def remember_user_memory(content: str) -> dict:
        """仅在用户明确要求记住某项长期信息时调用。content 填写要保存的信息；根据返回的 saved 字段如实告知用户，不要在保存失败时声称已记住。"""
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
        """仅在用户明确更正已保存的信息后调用。先用搜索工具找到目标记忆并确认唯一，再传入其 memory_id 和修正后的 content；不得凭猜测选择目标。"""
        try:
            await memory_service.update(memory_id, content)
        except (MemoryNotFoundError, ValueError) as exc:
            return {"updated": False, "message": str(exc)}
        return {"updated": True, "memory_id": memory_id}

    @tool
    async def forget_user_memory(memory_id: str) -> dict:
        """仅在用户明确要求忘记或删除某项已保存的信息后调用。先搜索并确认目标唯一，再传入对应 memory_id；目标不明确时先向用户澄清。"""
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
