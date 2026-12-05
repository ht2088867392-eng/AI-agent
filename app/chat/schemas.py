from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    conversation_id: UUID | None = Field(
        default=None,
    )
    message: str = Field(
        min_length=1,
        max_length=10_000,
    )

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("消息不能为空")
        return value


class ChatResponse(BaseModel):
    conversation_id: UUID
    reply: str


class ChatStreamEvent(BaseModel):
    """Public execution status; never carries model prompts or tool arguments."""

    type: Literal["start", "progress", "reply", "done", "error"]
    request_id: UUID
    conversation_id: UUID
    step_id: str | None = None
    label: str | None = None
    status: Literal["running", "completed", "failed", "skipped"] | None = None
    reply: str | None = None
    message: str | None = None
