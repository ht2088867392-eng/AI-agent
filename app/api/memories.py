"""Memory management API; identity always comes from the server service."""
import logging
from typing import Awaitable, Callable, TypeVar

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.memory.service import MemoryNotFoundError, MemoryService

logger = logging.getLogger(__name__)
memory_router = APIRouter(prefix="/api/v1/memories", tags=["memories"])
T = TypeVar("T")


class MemoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("记忆内容不能为空")
        return value.strip()


def service(request: Request) -> MemoryService:
    result = getattr(request.app.state, "memory_service", None)
    if result is None:
        raise HTTPException(503, "长期记忆服务未启用或尚未准备好")
    return result


async def call(operation: Callable[[], Awaitable[T]]) -> T:
    try:
        return await operation()
    except MemoryNotFoundError as exc:
        raise HTTPException(404, "找不到这条记忆") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        logger.exception("长期记忆管理失败")
        raise HTTPException(502, "记忆操作失败，请检查记忆服务后重试") from exc


def item(record: dict) -> dict:
    return {"id": record["id"], "content": record["memory"],
            "created_at": record.get("created_at"), "updated_at": record.get("updated_at")}


async def page(request: Request, limit: int, offset: int, query: str = "") -> dict:
    memory = service(request)
    result = await call(lambda: memory.browse(limit=limit, offset=offset, query=query))
    return {"items": [item(record) for record in result["items"]], "has_more": result["has_more"]}


@memory_router.get("")
async def list_memories(request: Request, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return await page(request, limit, offset)


@memory_router.get("/search")
async def search_memories(request: Request, q: str = Query(min_length=1, max_length=1000),
                          limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    if not q.strip():
        raise HTTPException(422, "搜索内容不能为空")
    return await page(request, limit, offset, q)


@memory_router.post("", status_code=201)
async def create_memory(payload: MemoryInput, request: Request):
    memory = service(request)
    return item(await call(lambda: memory.create_memory(payload.content)))


@memory_router.patch("/{memory_id}")
async def edit_memory(memory_id: str, payload: MemoryInput, request: Request):
    memory = service(request)
    return item(await call(lambda: memory.edit_memory(memory_id, payload.content)))


@memory_router.delete("/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, request: Request):
    memory = service(request)
    await call(lambda: memory.delete(memory_id))
    return Response(status_code=204)
