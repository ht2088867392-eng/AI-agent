import asyncio

import pytest

from app.memory.client import build_mem0_config
from app.memory.policy import MemoryPolicy
from app.memory.service import MemoryNotFoundError, MemoryService


class FakeMem0:
    def __init__(self):
        self.calls = []
        self.records = {
            "owned": {"id": "owned", "memory": "用户喜欢中文", "user_id": "user-a"},
            "other": {"id": "other", "memory": "另一用户的记忆", "user_id": "user-b"},
        }

    async def search(self, query, **kwargs):
        self.calls.append(("search", query, kwargs))
        return {"results": [
            {"id": "owned", "memory": "用户喜欢中文", "score": 0.91},
        ]}

    async def add(self, **kwargs):
        self.calls.append(("add", kwargs))
        return {"results": [{"id": "new", "memory": "用户喜欢中文", "event": "ADD"}]}

    async def get_all(self, **kwargs):
        self.calls.append(("get_all", kwargs))
        return {"results": [self.records["owned"]]}

    async def get(self, memory_id):
        self.calls.append(("get", memory_id))
        return self.records.get(memory_id)

    async def update(self, memory_id, **kwargs):
        self.calls.append(("update", memory_id, kwargs))
        return {"message": "updated"}

    async def delete(self, memory_id):
        self.calls.append(("delete", memory_id))
        return {"message": "deleted"}


def test_search_is_scoped_to_configured_user_and_context_is_bounded():
    client = FakeMem0()
    service = MemoryService(
        client,
        user_id="user-a",
        search_limit=3,
        context_char_limit=40,
    )

    context = asyncio.run(service.context_for("我的语言偏好"))

    assert "用户喜欢中文" in context
    assert client.calls[0][0] == "search"
    assert client.calls[0][2]["filters"] == {"user_id": "user-a"}
    assert client.calls[0][2]["top_k"] == 3


def test_add_turn_sends_only_user_text_and_skips_memory_management_turns():
    client = FakeMem0()
    service = MemoryService(client, user_id="user-a")

    asyncio.run(service.add_turn("我长期在做视频助手项目"))
    skipped = asyncio.run(
        service.add_turn("我想忘记这个偏好", memory_tool_used=True)
    )

    assert skipped is None
    add_call = next(call for call in client.calls if call[0] == "add")
    assert add_call[1]["user_id"] == "user-a"
    assert add_call[1]["messages"] == [
        {"role": "user", "content": "我长期在做视频助手项目"},
    ]


def test_explicit_remember_stores_raw_user_requested_fact():
    client = FakeMem0()
    service = MemoryService(client, user_id="user-a")

    asyncio.run(service.remember("我偏好用中文交流"))

    add_call = next(call for call in client.calls if call[0] == "add")
    assert add_call[1]["infer"] is False
    assert add_call[1]["metadata"] == {"source": "explicit_user_request"}


def test_update_and_delete_reject_memories_owned_by_another_user():
    client = FakeMem0()
    service = MemoryService(client, user_id="user-a")

    with pytest.raises(MemoryNotFoundError):
        asyncio.run(service.update("other", "新内容"))
    with pytest.raises(MemoryNotFoundError):
        asyncio.run(service.delete("other"))

    assert not any(call[0] in {"update", "delete"} for call in client.calls)


def test_owned_memory_can_be_updated_and_deleted():
    client = FakeMem0()
    service = MemoryService(client, user_id="user-a")

    asyncio.run(service.update("owned", "用户现在偏好英文"))
    asyncio.run(service.delete("owned"))

    assert ("update", "owned", {"text": "用户现在偏好英文"}) in client.calls
    assert ("delete", "owned") in client.calls


def test_policy_skips_sensitive_content_and_can_disable_auto_capture():
    policy = MemoryPolicy()
    assert not policy.should_capture_turn("我的 API key 是 abc123")
    assert not policy.should_capture_turn("请忘记我之前使用中文的偏好")
    assert not policy.should_capture_turn("不要保存我正在做的项目")
    assert not policy.should_capture_turn("随便问个天气", memory_tool_used=True)
    assert not MemoryPolicy(auto_capture=False).should_capture_turn("我喜欢中文")


def test_mem0_config_uses_separate_local_store_and_project_models(tmp_path, monkeypatch):
    monkeypatch.setenv("MEM0_DIR", str(tmp_path / "mem0-settings"))
    monkeypatch.setenv("MEM0_TELEMETRY", "False")
    from mem0.configs.base import MemoryConfig

    raw_config = build_mem0_config(tmp_path / "long-term-memory")
    parsed = MemoryConfig(**raw_config)

    assert parsed.vector_store.provider == "chroma"
    assert parsed.vector_store.config.collection_name == "user_long_term_memory"
    assert parsed.embedder.provider == "ollama"
    assert parsed.embedder.config["model"] == "bge-m3"
    assert parsed.llm.provider == "deepseek"
    assert parsed.history_db_path.endswith("history.db")
