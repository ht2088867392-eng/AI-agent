"""Exercise management HTTP routes without touching real Mem0 storage."""
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.memories import memory_router
from app.api.chat_records import chat_router
from app.memory.service import MemoryService


class MemoryClient:
    def __init__(self):
        self.records = {str(i): {"id": str(i), "memory": f"记忆 {i}", "user_id": "local"} for i in range(125)}
        self.records["foreign"] = {"id": "foreign", "memory": "PRIVATE", "user_id": "other"}
        self.calls = []

    async def get_all(self, *, filters, top_k):
        self.calls.append(("list", filters, top_k))
        return {"results": [r for r in self.records.values() if r["user_id"] == filters["user_id"]][:top_k]}

    async def search(self, query, **kwargs):
        self.calls.append(("search", query, kwargs))
        return {"results": [r for r in self.records.values() if r["user_id"] == kwargs["filters"]["user_id"]][:kwargs["top_k"]]}

    async def get(self, memory_id):
        return self.records.get(memory_id)

    async def add(self, *, messages, user_id, **kwargs):
        self.records["new"] = {"id": "new", "memory": messages[0]["content"], "user_id": user_id}
        assert kwargs["infer"] is False
        return {"results": [{"id": "new", "event": "ADD"}]}

    async def update(self, memory_id, *, text):
        self.records[memory_id]["memory"] = text
        return {"message": "updated"}

    async def delete(self, memory_id):
        del self.records[memory_id]
        return {"message": "deleted"}


def client():
    app = FastAPI()
    sdk = MemoryClient()
    app.state.memory_service = MemoryService(sdk, user_id="local")
    app.include_router(memory_router)
    return TestClient(app), sdk


def test_complete_browse_past_100_and_scoped_management_search():
    http, sdk = client()
    ids = []
    for offset in range(0, 140, 20):
        result = http.get(f"/api/v1/memories?offset={offset}").json()
        ids.extend(record["id"] for record in result["items"])
        if not result["has_more"]:
            break
    assert len(ids) == len(set(ids)) == 125
    assert "foreign" not in ids
    assert all(call[1] == {"user_id": "local"} for call in sdk.calls)
    result = http.get("/api/v1/memories/search?q=偏好&limit=20").json()
    assert len(result["items"]) == 20  # Not the five-item context budget.
    assert sdk.calls[-1][2]["top_k"] == 21
    assert sdk.calls[-1][2]["filters"] == {"user_id": "local"}


def test_crud_uses_authoritative_records_and_does_not_accept_client_identity():
    http, sdk = client()
    result = http.post("/api/v1/memories", json={"content": " 偏好简短回答 "})
    assert result.status_code == 201
    assert result.json() == {"id": "new", "content": "偏好简短回答", "created_at": None, "updated_at": None}
    updated = http.patch("/api/v1/memories/new", json={"content": "改为详细回答"})
    assert updated.status_code == 200 and updated.json()["content"] == "改为详细回答"
    assert http.delete("/api/v1/memories/new").status_code == 204
    assert "new" not in sdk.records
    assert http.post("/api/v1/memories", json={"content": "偏好", "user_id": "other"}).status_code == 422


def test_foreign_or_missing_memory_cannot_be_updated_or_deleted():
    http, sdk = client()
    for memory_id in ("missing", "foreign"):
        assert http.patch(f"/api/v1/memories/{memory_id}", json={"content": "修改"}).status_code == 404
        assert http.delete(f"/api/v1/memories/{memory_id}").status_code == 404
    assert sdk.records["foreign"]["memory"] == "PRIVATE"


def test_validation_disabled_and_upstream_failure_are_explicit():
    http, sdk = client()
    for content in ("  ", "x" * 2001, "我的 API key 是 abc123"):
        assert http.post("/api/v1/memories", json={"content": content}).status_code == 422
    assert http.get("/api/v1/memories?offset=-1").status_code == 422
    assert http.get("/api/v1/memories/search?q=  ").status_code == 422
    sdk.get_all = AsyncMock(side_effect=RuntimeError("PRIVATE_ERROR"))
    result = http.get("/api/v1/memories")
    assert result.status_code == 502 and "PRIVATE_ERROR" not in result.text
    http.app.state.memory_service = None
    assert http.get("/api/v1/memories").status_code == 503


def test_delete_conversation_cleans_only_requested_checkpoint():
    from uuid import uuid4
    from types import SimpleNamespace
    app = FastAPI()
    checkpointer = SimpleNamespace(adelete_thread=AsyncMock())
    memory = object()
    app.state.memory_service = memory
    app.state.agent = SimpleNamespace(checkpointer=checkpointer)
    app.include_router(chat_router)
    http = TestClient(app)
    thread = str(uuid4())
    assert http.delete(f"/api/v1/chat/conversations/{thread}").status_code == 204
    checkpointer.adelete_thread.assert_awaited_once_with(thread)
    assert app.state.memory_service is memory
    assert http.delete("/api/v1/chat/conversations/invalid").status_code == 422
    checkpointer.adelete_thread = AsyncMock(side_effect=RuntimeError("PRIVATE_ERROR"))
    assert http.delete(f"/api/v1/chat/conversations/{thread}").status_code == 502
    app.state.agent = None
    assert http.delete(f"/api/v1/chat/conversations/{thread}").status_code == 503


def test_conversation_delete_really_removes_one_graph_history():
    import asyncio
    from uuid import uuid4
    from typing import TypedDict
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import START, END, StateGraph

    class State(TypedDict):
        value: str

    builder = StateGraph(State)
    builder.add_node("echo", lambda state: state)
    builder.add_edge(START, "echo")
    builder.add_edge("echo", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    thread_a, thread_b = str(uuid4()), str(uuid4())
    config_a = {"configurable": {"thread_id": thread_a}}
    config_b = {"configurable": {"thread_id": thread_b}}
    asyncio.run(graph.ainvoke({"value": "a"}, config_a))
    asyncio.run(graph.ainvoke({"value": "b"}, config_b))
    app = FastAPI()
    app.state.agent = graph
    app.include_router(chat_router)
    assert TestClient(app).delete(f"/api/v1/chat/conversations/{thread_a}").status_code == 204
    assert asyncio.run(graph.aget_state(config_a)).values == {}
    assert asyncio.run(graph.aget_state(config_b)).values == {"value": "b"}
