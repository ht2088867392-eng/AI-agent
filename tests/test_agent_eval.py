from __future__ import annotations

import asyncio
import json

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import Field

from app.agent.agent import build_agent


VIDEO = {
    "found": True,
    "title": "Python 入门",
    "url": "https://example.test/video",
    "progress_seconds": 125,
    "position_text": "02:05",
}


class RecordingFakeModel(FakeMessagesListChatModel):
    observed_messages: list[list[BaseMessage]] = Field(default_factory=list)

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.observed_messages.append(list(messages))
        return super()._generate(
            messages,
            stop=stop,
            run_manager=run_manager,
            **kwargs,
        )


def _tool_call(name: str, args: dict, call_id: str) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{
            "name": name,
            "args": args,
            "id": call_id,
            "type": "tool_call",
        }],
    )


def _video_tools(
    events: list[tuple],
    *,
    video_result: dict | None = None,
    opened: bool = True,
):
    query_result = VIDEO if video_result is None else video_result

    @tool
    async def find_title_video(name: str) -> dict:
        """按标题查询视频记录。"""
        events.append(("find_title_video", name))
        return query_result

    @tool
    async def find_latest_video() -> dict:
        """查询最近观看的视频。"""
        events.append(("find_latest_video",))
        return query_result

    @tool
    def open_video(url: str, progress_seconds: int = 0) -> dict:
        """在测试中记录打开请求，不启动浏览器。"""
        events.append(("open_video", url, progress_seconds))
        return {"opened": opened, "url": url, "progress_seconds": progress_seconds}

    @tool
    def knowledge_search(query: str) -> list:
        """测试占位工具，返回空知识库结果。"""
        events.append(("knowledge_search", query))
        return []

    return [find_title_video, find_latest_video, open_video, knowledge_search]


def _agent(
    responses: list[BaseMessage],
    events: list[tuple],
    *,
    budget=32_000,
    video_result: dict | None = None,
    opened: bool = True,
):
    fake_model = RecordingFakeModel(responses=responses)
    agent = build_agent(
        InMemorySaver(),
        chat_model=fake_model,
        business_tools=_video_tools(
            events,
            video_result=video_result,
            opened=opened,
        ),
        input_token_budget=budget,
    )
    return agent, fake_model


def _call(name: str, events: list[tuple]) -> list[tuple]:
    return [event for event in events if event[0] == name]


def test_progress_query_does_not_open_video():
    events: list[tuple] = []
    agent, _ = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-1"),
        _tool_call("find_latest_video", {}, "query-1"),
        AIMessage(content="最近观看的是 Python 入门，进度 02:05。"),
    ], events)

    asyncio.run(agent.ainvoke(
        {"messages": [HumanMessage(content="上次的视频看到哪了？")]},
        config={"configurable": {"thread_id": "eval-progress"}},
    ))

    assert [event[0] for event in events] == ["find_latest_video"]
    assert not _call("open_video", events)


def test_continue_video_opens_exact_query_result():
    events: list[tuple] = []
    agent, _ = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-1"),
        _tool_call("find_latest_video", {}, "query-1"),
        _tool_call(
            "open_video",
            {"url": VIDEO["url"], "progress_seconds": VIDEO["progress_seconds"]},
            "open-1",
        ),
        AIMessage(content="已从 02:05 继续播放 Python 入门。"),
    ], events)

    asyncio.run(agent.ainvoke(
        {"messages": [HumanMessage(content="继续播放上次的视频")]},
        config={"configurable": {"thread_id": "eval-continue"}},
    ))

    assert [event[0] for event in events] == ["find_latest_video", "open_video"]
    assert events[-1] == ("open_video", VIDEO["url"], VIDEO["progress_seconds"])


def test_missing_video_does_not_open_video():
    events: list[tuple] = []
    agent, _ = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-1"),
        _tool_call("find_latest_video", {}, "query-1"),
        AIMessage(content="没有找到观看记录。"),
    ], events, video_result={
        "found": False,
        "message": "当前没有任何观看记录。",
    })

    result = asyncio.run(agent.ainvoke(
        {"messages": [HumanMessage(content="继续播放上次的视频")]},
        config={"configurable": {"thread_id": "eval-no-video"}},
    ))

    assert [event[0] for event in events] == ["find_latest_video"]
    assert not _call("open_video", events)
    assert "没有找到" in result["messages"][-1].content


def test_open_failure_result_is_passed_back_to_model():
    events: list[tuple] = []
    agent, fake_model = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-1"),
        _tool_call("find_latest_video", {}, "query-1"),
        _tool_call(
            "open_video",
            {"url": VIDEO["url"], "progress_seconds": VIDEO["progress_seconds"]},
            "open-1",
        ),
        AIMessage(content="系统没有确认浏览器已成功打开。"),
    ], events, opened=False)

    result = asyncio.run(agent.ainvoke(
        {"messages": [HumanMessage(content="继续播放上次的视频")]},
        config={"configurable": {"thread_id": "eval-open-failure"}},
    ))

    assert [event[0] for event in events] == ["find_latest_video", "open_video"]
    assert events[-1] == ("open_video", VIDEO["url"], VIDEO["progress_seconds"])
    open_result = next(
        message for message in result["messages"]
        if isinstance(message, ToolMessage) and message.name == "open_video"
    )
    assert json.loads(open_result.content)["opened"] is False
    assert any(
        isinstance(message, ToolMessage) and message.name == "open_video"
        and json.loads(message.content)["opened"] is False
        for call_messages in fake_model.observed_messages
        for message in call_messages
    )


def test_trimmed_history_keeps_current_video_tool_flow():
    events: list[tuple] = []
    agent, fake_model = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-1"),
        _tool_call("find_latest_video", {}, "query-1"),
        _tool_call(
            "open_video",
            {"url": VIDEO["url"], "progress_seconds": VIDEO["progress_seconds"]},
            "open-1",
        ),
        AIMessage(content="已继续播放。"),
    ], events, budget=4_000)
    old_marker = "OLD_HISTORY_MARKER " + ("较早对话内容 " * 1_500)

    asyncio.run(agent.ainvoke(
        {"messages": [
            HumanMessage(content=old_marker),
            AIMessage(content="这是早期回复。"),
            HumanMessage(content="继续播放上次的视频"),
        ]},
        config={"configurable": {"thread_id": "eval-trimmed-continue"}},
    ))

    assert [event[0] for event in events] == ["find_latest_video", "open_video"]
    assert events[-1] == ("open_video", VIDEO["url"], VIDEO["progress_seconds"])
    assert fake_model.observed_messages
    assert all(
        old_marker not in str(message.content)
        for call_messages in fake_model.observed_messages
        for message in call_messages
    )
    assert any(
        isinstance(message, ToolMessage) and message.name == "find_latest_video"
        for call_messages in fake_model.observed_messages
        for message in call_messages
    )


def test_runtime_memory_context_is_added_to_each_model_request():
    events: list[tuple] = []
    agent, fake_model = _agent([AIMessage(content="记得你的偏好。")], events)

    asyncio.run(agent.ainvoke(
        {"messages": [HumanMessage(content="我喜欢中文回复")]},
        config={"configurable": {"thread_id": "eval-memory-context"}},
        context={"memory_context": "用户偏好中文回答"},
    ))

    assert fake_model.observed_messages
    assert any(
        "用户偏好中文回答" in str(message.content)
        for message in fake_model.observed_messages[0]
    )


def test_streaming_progress_uses_real_agent_tool_events_and_checkpoint():
    from uuid import uuid4

    from app.chat.service import ChatService

    calls = []
    agent, _ = _agent([
        _tool_call("load_skill", {"skill_id": "video_watch"}, "skill-stream-1"),
        _tool_call("find_latest_video", {}, "query-stream-1"),
        AIMessage(content="最近视频看到 02:05。"),
        _tool_call("find_latest_video", {}, "query-stream-2"),
        AIMessage(content="仍然是 Python 入门，02:05。"),
    ], calls)
    conversation_id = uuid4()

    async def run():
        service = ChatService(agent)
        first = [event async for event in service.stream_message(
            conversation_id=conversation_id, message="上次视频看到哪里？",
        )]
        second = [event async for event in service.stream_message(
            conversation_id=conversation_id, message="再查一下",
        )]
        state = await agent.aget_state({"configurable": {"thread_id": str(conversation_id)}})
        return first, second, state

    first, second, state = asyncio.run(run())
    assert [event.type for event in first][-2:] == ["reply", "done"]
    assert next(event.reply for event in first if event.type == "reply") == "最近视频看到 02:05。"
    assert next(event.reply for event in second if event.type == "reply") == "仍然是 Python 入门，02:05。"
    assert [event[0] for event in calls] == ["find_latest_video", "find_latest_video"]
    assert any(event.label == "读取技能说明" and event.status == "completed" for event in first)
    assert any(event.label == "查询最近观看记录" and event.status == "running" for event in first)
    assert sum(message.type == "human" for message in state.values["messages"]) == 2
