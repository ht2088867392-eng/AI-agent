import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from fastapi import Response

from app.chat.schemas import ChatRequest, ChatResponse
from app.chat.service import ChatService
from app.chat.streaming import event_stream

logger = logging.getLogger(__name__)

chat_router = APIRouter(
    prefix="/api/v1/chat",
    tags=["chat"],
)


@chat_router.post("/messages/stream")
async def stream_chat_message(payload: ChatRequest, request: Request) -> StreamingResponse:
    agent = getattr(request.app.state, "agent", None)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="聊天服务尚未准备好")
    memory_service = getattr(request.app.state, "memory_service", None)
    events = ChatService(agent, memory_service).stream_message(
        conversation_id=payload.conversation_id,
        message=payload.message,
    )
    return StreamingResponse(
        event_stream(events),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@chat_router.post(
    "/messages",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
)
async def send_chat_message(
    payload: ChatRequest,
    request: Request,
) -> ChatResponse:
    agent = getattr(request.app.state, "agent", None)
    memory_service = getattr(request.app.state, "memory_service", None)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="聊天服务尚未准备好",
        )

    try:
        conversation_id, reply = await ChatService(agent, memory_service).send_message(
            conversation_id=payload.conversation_id,
            message=payload.message,
        )
    except Exception as exc:
        logger.exception("聊天请求处理失败")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="无法生成回复",
        ) from exc

    return ChatResponse(conversation_id=conversation_id, reply=reply)


@chat_router.get(
    "/messages",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
)
def get_chat_messages():
    raise HTTPException(status_code=501, detail="请从当前浏览器的会话列表查看聊天记录")


@chat_router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: UUID, request: Request) -> Response:
    agent = getattr(request.app.state, "agent", None)
    checkpointer = getattr(agent, "checkpointer", None)
    if checkpointer is None:
        raise HTTPException(status_code=503, detail="会话存储尚未准备好")
    try:
        await checkpointer.adelete_thread(str(conversation_id))
    except Exception as exc:
        logger.exception("会话删除失败")
        raise HTTPException(status_code=502, detail="无法删除会话历史") from exc
    return Response(status_code=204)
