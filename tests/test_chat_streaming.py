import asyncio
import json
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, ToolMessage

from app.api.chat_records import chat_router
from app.chat.schemas import ChatStreamEvent
from app.chat.service import ChatService
from app.chat.streaming import event_stream
from app.memory.policy import MemoryPolicy


class EventAgent:
    def __init__(self, *, tool="knowledge_search", output=None, fail=False):
        self.calls = []
        self.tool = tool
        self.output = output
        self.fail = fail

    async def ainvoke(self, *args, **kwargs):
        raise AssertionError("The streaming path must not call ainvoke")

    async def astream_events(self, value, **options):
        self.calls.append((value, options))
        yield {"event": "on_chat_model_start", "run_id": "model-1", "name": "private-model", "data": {"input": "PRIVATE_PROMPT"}}
        if self.fail:
            raise RuntimeError("SECRET_PROVIDER_ERROR")
        yield {"event": "on_chat_model_end", "run_id": "model-1", "data": {"output": AIMessage(content="", tool_calls=[{"name": self.tool, "args": {}, "id": "call-1"}])}}
        yield {"event": "on_tool_start", "run_id": "tool-1", "name": self.tool, "data": {"input": "PRIVATE_TOOL_ARGUMENT"}}
        yield {"event": "on_tool_end", "run_id": "tool-1", "name": self.tool, "data": {"output": self.output}}
        yield {"event": "on_chat_model_start", "run_id": "model-2", "data": {}}
        yield {"event": "on_chat_model_end", "run_id": "model-2", "data": {"output": AIMessage(content="完整答案")}}
        yield {"event": "on_chain_end", "run_id": "root", "parent_ids": [], "data": {"output": {"messages": [AIMessage(content="完整答案")]}}}


class Memory:
    def __init__(self, *, search_error=False, save_error=False, results=None, auto_capture=True):
        self.policy = MemoryPolicy(auto_capture=auto_capture)
        self.search_error = search_error
        self.save_error = save_error
        self.results = results or []
        self.saved = []

    async def context_for(self, message):
        if self.search_error:
            raise RuntimeError("SECRET_SEARCH_ERROR")
        return "用户偏好中文"

    async def add_turn(self, message, *, memory_tool_used=False):
        self.saved.append((message, memory_tool_used))
        if self.save_error:
            raise RuntimeError("SECRET_WRITE_ERROR")
        return {"results": self.results}


def collect(service, message="请查询知识库", conversation_id=None):
    async def run():
        return [event async for event in service.stream_message(conversation_id=conversation_id, message=message)]
    return asyncio.run(run())


def test_stream_runs_agent_once_and_reports_real_tool_lifecycle_without_private_data():
    agent = EventAgent()
    conversation_id = uuid4()
    events = collect(ChatService(agent), conversation_id=conversation_id)
    assert events[0].type == "start"
    assert [event.type for event in events][-2:] == ["reply", "done"]
    tools = [event for event in events if event.step_id == "tool-tool-1"]
    assert [event.status for event in tools] == ["running", "completed"]
    assert tools[0].label == "检索知识库"
    assert all(event.conversation_id == conversation_id for event in events)
    assert len({event.request_id for event in events}) == 1
    assert len(agent.calls) == 1
    assert agent.calls[0][1]["config"]["configurable"]["thread_id"] == str(conversation_id)
    assert agent.calls[0][1]["version"] == "v2"
    serialized = "".join(event.model_dump_json() for event in events)
    assert "PRIVATE_" not in serialized


@pytest.mark.parametrize("output,expected", [
    ({"opened": False}, "failed"),
    ({"found": False}, "completed"),
    ({"saved": False}, "skipped"),
    (ToolMessage(content="PRIVATE_TOOL_ERROR", tool_call_id="call-1", status="error"), "failed"),
])
def test_tool_results_determine_progress_status(output, expected):
    events = collect(ChatService(EventAgent(tool="open_video", output=output)))
    end = next(event for event in events if event.step_id == "tool-tool-1" and event.status != "running")
    assert end.status == expected
    assert events[-1].type == "done"
    assert "PRIVATE_TOOL_ERROR" not in "".join(event.model_dump_json() for event in events)


def test_reply_is_yielded_before_memory_write_and_no_new_memory_is_reported_truthfully():
    memory = Memory()
    service = ChatService(EventAgent(), memory)

    async def run():
        events = []
        async for event in service.stream_message(conversation_id=None, message="我喜欢中文"):
            if event.type == "reply":
                assert not memory.saved
            events.append(event)
        return events

    events = asyncio.run(run())
    assert memory.saved == [("我喜欢中文", False)]
    assert events[-2].step_id == "memory-save"
    assert events[-2].status == "skipped"
    assert events[-1].type == "done"


def test_memory_failures_keep_answer_and_surface_nonfatal_progress_warnings():
    events = collect(ChatService(EventAgent(), Memory(search_error=True, save_error=True)))
    failures = {event.step_id for event in events if event.status == "failed"}
    assert failures == {"memory-search", "memory-save"}
    assert next(event.reply for event in events if event.type == "reply") == "完整答案"
    assert events[-1].type == "done"
    assert "SECRET_" not in "".join(event.model_dump_json() for event in events)


@pytest.mark.parametrize("auto_capture,tool", [(False, "knowledge_search"), (True, "forget_user_memory")])
def test_memory_disabled_or_management_turn_does_not_trigger_another_capture(auto_capture, tool):
    memory = Memory(auto_capture=auto_capture)
    events = collect(ChatService(EventAgent(tool=tool), memory))
    assert not memory.saved
    assert next(event for event in events if event.step_id == "memory-save").status == "skipped"


def test_agent_failure_has_one_terminal_safe_error_and_no_memory_write():
    memory = Memory()
    events = collect(ChatService(EventAgent(fail=True), memory))
    assert events[-1].type == "error"
    assert not any(event.type in {"reply", "done"} for event in events)
    assert not memory.saved
    assert "SECRET_PROVIDER_ERROR" not in "".join(event.model_dump_json() for event in events)


def test_sse_heartbeat_does_not_cancel_work_and_closing_stream_cleans_up_pending_task():
    async def run():
        released = asyncio.Event()

        async def slow_events():
            try:
                await asyncio.sleep(60)
                yield ChatStreamEvent(type="start", request_id=uuid4(), conversation_id=uuid4())
            finally:
                released.set()

        stream = event_stream(slow_events(), heartbeat_seconds=.001)
        assert await anext(stream) == ": keep-alive\n\n"
        assert not released.is_set()
        await stream.aclose()
        assert released.is_set()

    asyncio.run(run())


def test_disconnected_stream_cancels_active_agent_and_does_not_start_memory_write():
    async def run():
        closed = asyncio.Event()

        class BlockingAgent:
            async def astream_events(self, value, **options):
                try:
                    yield {"event": "on_chat_model_start", "run_id": "blocking-model", "data": {}}
                    await asyncio.sleep(60)
                finally:
                    closed.set()

        memory = Memory()
        stream = event_stream(ChatService(BlockingAgent(), memory).stream_message(
            conversation_id=None, message="断开测试",
        ), heartbeat_seconds=.001)
        while True:
            frame = await anext(stream)
            if frame.startswith(":"):
                break
        assert not closed.is_set()
        await stream.aclose()
        assert closed.is_set()
        assert not memory.saved

    asyncio.run(run())


def test_stream_route_validates_requests_returns_sse_and_does_not_leak_provider_errors():
    app = FastAPI()
    app.include_router(chat_router)
    app.state.agent = EventAgent()
    with TestClient(app) as client:
        response = client.post("/api/v1/chat/messages/stream", json={"message": "测试"})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        assert events[0]["type"] == "start"
        assert events[-1]["type"] == "done"
        assert client.post("/api/v1/chat/messages/stream", json={"message": "  "}).status_code == 422
        app.state.agent = None
        assert client.post("/api/v1/chat/messages/stream", json={"message": "测试"}).status_code == 503


def test_stream_route_returns_safe_terminal_error_after_headers_are_sent():
    app = FastAPI()
    app.include_router(chat_router)
    app.state.agent = EventAgent(fail=True)
    with TestClient(app) as client:
        response = client.post("/api/v1/chat/messages/stream", json={"message": "测试"})
        assert response.status_code == 200
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        assert events[-1]["type"] == "error"
        assert "SECRET_PROVIDER_ERROR" not in response.text


def test_legacy_chat_route_still_returns_original_json_contract():
    class LegacyAgent:
        async def ainvoke(self, value, **options):
            return {"messages": [AIMessage(content="旧接口回复")]}

    app = FastAPI()
    app.include_router(chat_router)
    app.state.agent = LegacyAgent()
    conversation_id = str(uuid4())
    with TestClient(app) as client:
        response = client.post("/api/v1/chat/messages", json={"conversation_id": conversation_id, "message": "你好"})
    assert response.status_code == 200
    assert response.json() == {"conversation_id": conversation_id, "reply": "旧接口回复"}
