"""Long-term memory business service backed by Mem0 OSS."""
from __future__ import annotations

from typing import Any

from app.memory.policy import MemoryPolicy


class MemoryNotFoundError(LookupError):
    """Raised when a requested memory is missing or belongs to another user."""


class MemoryService:
    """Apply user-scoped memory rules and hide Mem0 response details from callers."""

    def __init__(
        self,
        client: Any,
        *,
        user_id: str,
        search_limit: int = 5,
        search_threshold: float = 0.3,
        context_char_limit: int = 4_000,
        auto_capture: bool = True,
    ) -> None:
        if not user_id.strip():
            raise ValueError("长期记忆必须配置非空 MEMORY_USER_ID")
        self.client = client
        self.user_id = user_id.strip()
        self.search_limit = search_limit
        self.search_threshold = search_threshold
        self.context_char_limit = context_char_limit
        self.policy = MemoryPolicy(auto_capture=auto_capture)

    async def search(self, query: str, *, limit: int | None = None) -> list[dict[str, Any]]:
        """Return memories semantically related to a query, scoped to this user."""
        query = query.strip()
        if not query:
            return []

        response = await self.client.search(
            query,
            top_k=max(1, min(limit or self.search_limit, self.search_limit)),
            threshold=self.search_threshold,
            filters={"user_id": self.user_id},
        )
        results = response.get("results", []) if isinstance(response, dict) else []
        return [self._normalize(item) for item in results if self._memory_text(item)]

    async def context_for(self, query: str) -> str:
        """Format a small, bounded block for the existing context assembler."""
        memories = await self.search(query)
        lines = []
        for item in memories:
            line = f"- [memory_id: {item['id']}] {item['memory']}"
            remaining = self.context_char_limit - sum(len(part) + 1 for part in lines)
            if remaining <= 0:
                break
            if len(line) > remaining:
                line = line[:remaining]
            lines.append(line)
        return "\n".join(lines)

    async def add_turn(self, user_message: str, *, memory_tool_used: bool = False) -> dict[str, Any] | None:
        """Let Mem0 extract durable facts from this user turn after policy checks."""
        if not self.policy.should_capture_turn(
            user_message,
            memory_tool_used=memory_tool_used,
        ):
            return None

        # Only pass user-authored text. Assistant/tool statements are not evidence
        # of user facts and must not be promoted into persistent memory.
        return await self.client.add(
            messages=[{"role": "user", "content": user_message.strip()}],
            user_id=self.user_id,
            metadata={"source": "user_chat"},
            infer=True,
        )

    async def remember(self, content: str) -> dict[str, Any]:
        """Store a fact after the user explicitly asks the assistant to remember it."""
        content = content.strip()
        if not content:
            raise ValueError("记忆内容不能为空")
        if self.policy.has_sensitive_data(content):
            raise ValueError("内容疑似包含密码、密钥或其他敏感信息，不能保存")

        return await self.client.add(
            messages=[{"role": "user", "content": content}],
            user_id=self.user_id,
            metadata={"source": "explicit_user_request"},
            infer=False,
        )

    async def list_memories(self, *, limit: int = 20) -> list[dict[str, Any]]:
        response = await self.client.get_all(
            filters={"user_id": self.user_id},
            top_k=max(1, min(limit, 100)),
        )
        results = response.get("results", []) if isinstance(response, dict) else []
        return [self._normalize(item) for item in results if self._memory_text(item)]

    async def update(self, memory_id: str, content: str) -> dict[str, Any]:
        content = content.strip()
        if not content:
            raise ValueError("记忆内容不能为空")
        if self.policy.has_sensitive_data(content):
            raise ValueError("内容疑似包含敏感信息，不能保存")
        await self._require_owned(memory_id)
        return await self.client.update(memory_id, text=content)

    async def browse(self, *, limit: int = 20, offset: int = 0, query: str = "") -> dict[str, Any]:
        """Page management results independently of the context injection budget.

        Mem0 OSS 2.2 exposes top_k rather than offset. Fetch a growing prefix
        including one look-ahead item, then slice; never truncate browsing at 100.
        """
        if limit < 1 or limit > 100 or offset < 0:
            raise ValueError("无效的分页参数")
        size = offset + limit + 1
        if query.strip():
            response = await self.client.search(query.strip(), top_k=size,
                threshold=self.search_threshold, filters={"user_id": self.user_id})
        else:
            response = await self.client.get_all(filters={"user_id": self.user_id}, top_k=size)
        records = [self._normalize(item) for item in response.get("results", []) if self._memory_text(item)]
        return {"items": records[offset:offset + limit], "has_more": len(records) > offset + limit}

    async def get_memory(self, memory_id: str) -> dict[str, Any]:
        return self._normalize(await self._require_owned(memory_id))

    async def create_memory(self, content: str) -> dict[str, Any]:
        response = await self.remember(content)
        results = response.get("results", [])
        created = next((item for item in results if item.get("id") and item.get("event") == "ADD"), None)
        if created is None:
            raise RuntimeError("Mem0 did not confirm memory creation")
        return await self.get_memory(created["id"])

    async def edit_memory(self, memory_id: str, content: str) -> dict[str, Any]:
        await self.update(memory_id, content)
        return await self.get_memory(memory_id)

    async def delete(self, memory_id: str) -> dict[str, Any]:
        await self._require_owned(memory_id)
        return await self.client.delete(memory_id)

    async def _require_owned(self, memory_id: str) -> dict[str, Any]:
        memory = await self.client.get(memory_id)
        if not memory or memory.get("user_id") != self.user_id:
            raise MemoryNotFoundError("找不到属于当前用户的这条记忆")
        return memory

    @staticmethod
    def _memory_text(item: Any) -> str:
        if not isinstance(item, dict):
            return ""
        return str(item.get("memory") or item.get("text") or "").strip()

    @classmethod
    def _normalize(cls, item: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": str(item.get("id", "")),
            "memory": cls._memory_text(item),
            "score": item.get("score"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
        }
