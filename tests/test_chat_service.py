import asyncio
from uuid import UUID

import pytest

from app.chat.schemas import ChatRequest
from app.chat.service import ChatService


class FakeMessage:
    def __init__(self, content: str) -> None:
        self.content = content


class FakeAgent:
    def __init__(self) -> None:
        self.calls = []

    async def ainvoke(self, input_value, *, config):
        self.calls.append((input_value, config))
        return {"messages": [FakeMessage("test reply")]}


class ContextAwareFakeAgent:
    def __init__(self) -> None:
        self.calls = []

    async def ainvoke(self, input_value, *, config, context):
        self.calls.append((input_value, config, context))
        return {"messages": [FakeMessage("test reply")]}


class ToolUsingFakeAgent(ContextAwareFakeAgent):
    def __init__(self, prior_tool_messages=(), current_tool_used=True):
        super().__init__()
        self.prior_tool_messages = prior_tool_messages
        self.current_tool_used = current_tool_used

    async def ainvoke(self, input_value, *, config, context):
        from langchain_core.messages import HumanMessage, ToolMessage

        self.calls.append((input_value, config, context))
        messages = [
            *self.prior_tool_messages,
            HumanMessage(
                content=input_value["messages"][0]["content"],
                id=input_value["messages"][0]["id"],
            ),
        ]
        if self.current_tool_used:
            messages.append(
                ToolMessage(content="{}", tool_call_id="call-1", name="forget_user_memory")
            )
        messages.append(FakeMessage("处理完成。"))
        return {"messages": messages}


class FakeMemoryService:
    def __init__(self) -> None:
        self.calls = []

    async def context_for(self, query):
        self.calls.append(("search", query))
        return "用户偏好中文回答"

    async def add_turn(self, message, *, memory_tool_used=False):
        self.calls.append(("add", message, memory_tool_used))


def test_chat_service_assigns_separate_thread_ids():
    agent = FakeAgent()
    service = ChatService(agent)

    first_id, first_reply = asyncio.run(
        service.send_message(conversation_id=None, message="hello")
    )
    second_id, second_reply = asyncio.run(
        service.send_message(conversation_id=None, message="hello again")
    )

    assert first_id != second_id
    assert isinstance(first_id, UUID)
    assert first_reply == second_reply == "test reply"
    assert agent.calls[0][1]["configurable"]["thread_id"] == str(first_id)
    assert agent.calls[1][1]["configurable"]["thread_id"] == str(second_id)


def test_chat_service_reuses_existing_conversation_id():
    agent = FakeAgent()
    service = ChatService(agent)
    conversation_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    returned_id, _ = asyncio.run(
        service.send_message(
            conversation_id=conversation_id,
            message="continue",
        )
    )

    assert returned_id == conversation_id
    assert agent.calls[0][1]["configurable"]["thread_id"] == str(conversation_id)


def test_chat_service_retrieves_memory_for_context_and_saves_user_turn():
    agent = ContextAwareFakeAgent()
    memory_service = FakeMemoryService()
    service = ChatService(agent, memory_service)

    conversation_id, reply = asyncio.run(
        service.send_message(conversation_id=None, message="继续刚才的方案")
    )

    assert reply == "test reply"
    assert memory_service.calls == [
        ("search", "继续刚才的方案"),
        ("add", "继续刚才的方案", False),
    ]
    assert agent.calls[0][2] == {"memory_context": "用户偏好中文回答"}
    assert agent.calls[0][1]["configurable"]["thread_id"] == str(conversation_id)


def test_prior_memory_tool_use_does_not_suppress_capture_on_current_turn():
    from langchain_core.messages import ToolMessage

    agent = ToolUsingFakeAgent(prior_tool_messages=[
        ToolMessage(content="{}", tool_call_id="old", name="forget_user_memory"),
    ], current_tool_used=False)
    memory_service = FakeMemoryService()

    asyncio.run(ChatService(agent, memory_service).send_message(
        conversation_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        message="我偏好简洁回答",
    ))

    assert memory_service.calls[-1] == ("add", "我偏好简洁回答", False)


def test_current_memory_tool_use_skips_automatic_capture():
    agent = ToolUsingFakeAgent()
    memory_service = FakeMemoryService()

    asyncio.run(ChatService(agent, memory_service).send_message(
        conversation_id=UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),
        message="请忘记我的语言偏好",
    ))

    assert memory_service.calls[-1] == ("add", "请忘记我的语言偏好", True)


def test_chat_request_rejects_blank_message_and_invalid_conversation_id():
    with pytest.raises(ValueError):
        ChatRequest(message="   ")

    with pytest.raises(ValueError):
        ChatRequest(conversation_id="not-a-uuid", message="hello")


def test_chat_request_strips_message_whitespace():
    request = ChatRequest(message="  hello  ")

    assert request.message == "hello"
