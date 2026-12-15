"""Document management HTTP API."""
import json
import logging
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, Response, UploadFile

from app.knowledge.schemas import DocumentIds

logger = logging.getLogger(__name__)
knowledge_router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


def manager(request: Request):
    result = getattr(request.app.state, "knowledge_manager", None)
    if result is None:
        raise HTTPException(503, "知识库管理服务未就绪，请检查数据库迁移和后端日志")
    return result


async def call(operation):
    try:
        return await operation()
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        logger.exception("知识库管理操作失败")
        raise HTTPException(502, "知识库操作失败，请检查后端日志后重试") from exc


@knowledge_router.post("/imports", status_code=202)
async def import_documents(request: Request, files: Annotated[list[UploadFile], File()],
                           paths: Annotated[str, Form()],
                           request_key: Annotated[str, Form(min_length=1, max_length=64)]):
    try:
        values = json.loads(paths)
        if not isinstance(values, list) or not all(isinstance(path, str) for path in values):
            raise ValueError()
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, "paths 应为文件相对路径组成的 JSON 数组") from exc
    try:
        return await call(lambda: manager(request).import_files(files, values, request_key))
    finally:
        for upload in files:
            await upload.close()


@knowledge_router.get("/imports")
async def list_imports(request: Request):
    return await call(lambda: manager(request).jobs())


@knowledge_router.get("/imports/{job_id}")
async def import_progress(job_id: str, request: Request):
    return await call(lambda: manager(request).job(job_id))


@knowledge_router.post("/imports/{job_id}/retry")
async def retry_import(job_id: str, request: Request):
    return await call(lambda: manager(request).retry(job_id))


@knowledge_router.get("/documents")
async def list_documents(request: Request, q: str = Query("", max_length=255),
                         status: str = "", file_type: str = "", offset: int = Query(0, ge=0),
                         limit: int = Query(20, ge=1, le=100)):
    return await call(lambda: manager(request).list_documents(
        q=q, status=status, file_type=file_type, offset=offset, limit=limit))


@knowledge_router.post("/documents/batch-delete")
async def batch_delete(payload: DocumentIds, request: Request):
    result = []
    service = manager(request)
    for ident in dict.fromkeys(payload.ids):
        try:
            await service.delete(ident)
            result.append({"id": ident, "deleted": True, "error": None})
        except Exception as exc:
            logger.exception("批量删除文档失败 %s", ident)
            result.append({"id": ident, "deleted": False,
                "error": str(exc) if isinstance(exc, (ValueError, LookupError)) else "清理失败，可再次删除重试"})
    return {"items": result}


@knowledge_router.get("/documents/{document_id}")
async def document_details(document_id: str, request: Request):
    return await call(lambda: manager(request).document(document_id))


@knowledge_router.get("/documents/{document_id}/chunks")
async def document_chunks(document_id: str, request: Request,
                          offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)):
    import asyncio
    service = manager(request)
    await call(lambda: service.document(document_id))
    chunks = await call(lambda: asyncio.to_thread(service.vectors.chunks, document_id))
    return {"items": chunks[offset:offset + limit], "total": len(chunks)}


@knowledge_router.delete("/documents/{document_id}", status_code=204)
async def delete_document(document_id: str, request: Request):
    await call(lambda: manager(request).delete(document_id))
    return Response(status_code=204)
