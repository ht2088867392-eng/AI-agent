"""Durable import queue and document management, owned by one app process."""
import asyncio
import hashlib
import logging
import shutil
from pathlib import Path, PurePosixPath

from sqlalchemy import func
from sqlmodel import select

from app.knowledge.ingestion import SUPPORTED_EXTENSIONS, parse_document
from app.knowledge.models import KnowledgeDocument, KnowledgeImportItem, KnowledgeImportJob, new_id, now

logger = logging.getLogger(__name__)
ACTIVE = {"queued", "parsing", "indexing"}


def validate_path(value: str) -> str:
    value = value.replace("\\", "/")
    path = PurePosixPath(value)
    if not value or path.is_absolute() or any(part in {"..", "."} or ":" in part for part in value.split("/")):
        raise ValueError("文件相对路径无效")
    if len(path.name) > 255 or len(value) > 2000:
        raise ValueError("文件路径过长")
    return str(path)


class KnowledgeManager:
    def __init__(self, sessions, vectors, data_dir, *, max_file_mb=50, max_files=200):
        self.sessions = sessions
        self.vectors = vectors
        self.root = Path(data_dir).resolve()
        self.max_bytes = max_file_mb * 1024 * 1024
        self.max_files = max_files
        self.mutations = asyncio.Lock()
        self.wake = asyncio.Event()
        self.stopping = False
        self.progress = {}
        self.task = None

    def directory(self, document_id: str) -> Path:
        if len(document_id) != 32 or any(c not in "0123456789abcdef" for c in document_id):
            raise ValueError("无效文档编号")
        return self.root / "documents" / document_id

    async def start(self):
        self.root.mkdir(parents=True, exist_ok=True)
        async with self.sessions() as session:
            # A missing migration fails explicitly before accepting uploads.
            documents = (await session.exec(select(KnowledgeDocument))).all()
            self.vectors.blocked_ids = {doc.id for doc in documents if doc.status != "ready"}
            for doc in documents:
                if doc.status in ACTIVE:
                    doc.status = "queued"
                    session.add(doc)
                    items = (await session.exec(select(KnowledgeImportItem).where(
                        KnowledgeImportItem.document_id == doc.id,
                        KnowledgeImportItem.status.in_(ACTIVE)))).all()
                    for item in items:
                        item.status = "queued"
                        session.add(item)
                elif doc.status == "ready":
                    await asyncio.to_thread(self.vectors.set_state, doc.id, "ready")
            await session.commit()
        self.task = asyncio.create_task(self.run(), name="knowledge-import-worker")
        self.wake.set()

    async def stop(self):
        self.stopping = True
        self.wake.set()
        if self.task:
            # Finish the current file before shutting down model/file operations.
            await self.task

    async def run(self):
        while not self.stopping:
            self.wake.clear()
            try:
                await self.drain()
            except Exception:
                logger.exception("知识库后台任务失败，将在下一次唤醒后重试")
            if not self.stopping:
                try:
                    await asyncio.wait_for(self.wake.wait(), timeout=5)
                except TimeoutError:
                    pass

    async def import_local(self, path: Path):
        from starlette.datastructures import UploadFile
        with path.open("rb") as handle:
            return await self.import_files([UploadFile(handle, filename=path.name)], [path.name], new_id())

    async def import_files(self, files, paths: list[str], request_key: str):
        if not files or len(files) > self.max_files or len(paths) != len(files):
            raise ValueError(f"每批需上传 1–{self.max_files} 个文件，路径数量需与文件一致")
        paths = [validate_path(path) for path in paths]
        if len(set(paths)) != len(paths):
            raise ValueError("同一批次内的文件相对路径不能重复")
        # Stream into independent staging files. Never use a client path on disk.
        staging = self.root / "staging" / new_id()
        staging.mkdir(parents=True)
        entries = []
        try:
            for index, (upload, relative_path) in enumerate(zip(files, paths)):
                destination = staging / str(index)
                digest = hashlib.sha256()
                size = 0
                error = None
                with destination.open("wb") as output:
                    while chunk := await upload.read(1024 * 1024):
                        size += len(chunk)
                        if size > self.max_bytes:
                            error = f"文件超过 {self.max_bytes // 1024 // 1024} MB 限制"
                            break
                        digest.update(chunk)
                        output.write(chunk)
                if Path(relative_path).suffix.lower() not in SUPPORTED_EXTENSIONS:
                    error = "支持的格式为 MD、TXT、PDF、DOCX"
                if size == 0:
                    error = "文件为空"
                entries.append((relative_path, destination, digest.hexdigest(), size, error))
            manifest = hashlib.sha256(repr([(e[0], e[2], e[3]) for e in entries]).encode()).hexdigest()
            async with self.mutations:
                async with self.sessions() as session:
                    existing = (await session.exec(select(KnowledgeImportJob).where(
                        KnowledgeImportJob.request_key == request_key))).first()
                    if existing:
                        if existing.manifest_hash != manifest:
                            raise ValueError("相同请求编号不能用于不同的文件清单")
                        return await self.job(existing.id)
                    job = KnowledgeImportJob(request_key=request_key, manifest_hash=manifest)
                    session.add(job)
                    await session.flush()
                    for relative_path, source, digest, size, error in entries:
                        item = KnowledgeImportItem(job_id=job.id, relative_path=relative_path)
                        if error:
                            item.status, item.error = "rejected", error
                        else:
                            duplicate = (await session.exec(select(KnowledgeDocument).where(
                                KnowledgeDocument.content_hash == digest))).first()
                            if duplicate:
                                item.document_id = duplicate.id
                                item.status = "skipped"
                                item.error = "内容已存在，可在原导入任务中重试失败文档" if duplicate.status != "ready" else "相同内容已存在"
                            else:
                                document = KnowledgeDocument(filename=PurePosixPath(relative_path).name,
                                    relative_path=relative_path, file_type=Path(relative_path).suffix.lower()[1:],
                                    size_bytes=size, content_hash=digest)
                                session.add(document)
                                await session.flush()
                                directory = self.directory(document.id)
                                directory.mkdir(parents=True, exist_ok=True)
                                shutil.copyfile(source, directory / ("original." + document.file_type))
                                item.document_id = document.id
                                self.vectors.blocked_ids.add(document.id)
                        session.add(item)
                        await session.flush()
                    await session.commit()
                self.wake.set()
                return await self.job(job.id)
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    async def list_documents(self, *, q="", status="", file_type="", offset=0, limit=20):
        async with self.sessions() as session:
            statement = select(KnowledgeDocument).where(KnowledgeDocument.status != "deleted")
            if q:
                statement = statement.where(KnowledgeDocument.relative_path.contains(q, autoescape=True))
            if status:
                statement = statement.where(KnowledgeDocument.status == status)
            if file_type:
                statement = statement.where(KnowledgeDocument.file_type == file_type)
            total = (await session.exec(select(func.count()).select_from(statement.subquery()))).one()
            rows = (await session.exec(statement.order_by(KnowledgeDocument.created_at.desc(),
                KnowledgeDocument.id).offset(offset).limit(limit))).all()
            return {"items": [self.document_view(row) for row in rows], "total": total}

    def document_view(self, doc):
        result = doc.model_dump(exclude={"content_hash"})
        result["indexed_chunks"] = self.progress.get(doc.id, doc.chunk_count)
        return result

    async def document(self, document_id):
        async with self.sessions() as session:
            doc = await session.get(KnowledgeDocument, document_id)
            if not doc or doc.status == "deleted":
                raise LookupError("找不到这篇文档")
            return self.document_view(doc)

    async def jobs(self):
        async with self.sessions() as session:
            ids = (await session.exec(select(KnowledgeImportJob.id).order_by(
                KnowledgeImportJob.created_at.desc()).limit(20))).all()
        return [await self.job(ident) for ident in ids]

    async def job(self, job_id):
        async with self.sessions() as session:
            job = await session.get(KnowledgeImportJob, job_id)
            if not job:
                raise LookupError("找不到导入任务")
            items = (await session.exec(select(KnowledgeImportItem).where(
                KnowledgeImportItem.job_id == job_id))).all()
            counts = {state: sum(item.status == state for item in items)
                      for state in ["ready", "failed", "rejected", "skipped", "queued", "parsing", "indexing"]}
            active = any(item.status in ACTIVE for item in items)
            views = []
            for item in items:
                value = item.model_dump()
                value["indexed_chunks"] = self.progress.get(item.document_id, 0)
                views.append(value)
            return {**job.model_dump(exclude={"manifest_hash", "request_key"}), "items": views,
                "counts": counts, "total": len(items), "status": "running" if active else
                "completed_with_errors" if counts["failed"] + counts["rejected"] else "completed"}

    async def retry(self, job_id):
        await self.job(job_id)
        async with self.mutations:
            async with self.sessions() as session:
                items = (await session.exec(select(KnowledgeImportItem).where(
                    KnowledgeImportItem.job_id == job_id, KnowledgeImportItem.status == "failed"))).all()
                for item in items:
                    doc = await session.get(KnowledgeDocument, item.document_id)
                    if doc and doc.status == "failed":
                        doc.status, doc.error = "queued", None
                        item.status, item.error = "queued", None
                        session.add(doc)
                        session.add(item)
                await session.commit()
        self.wake.set()
        return await self.job(job_id)

    async def phase(self, document_id, item_id, status, *, count=None, error=None):
        async with self.sessions() as session:
            doc = await session.get(KnowledgeDocument, document_id)
            item = await session.get(KnowledgeImportItem, item_id)
            doc.status, doc.error, doc.updated_at = status, error, now()
            item.status, item.error = status, error
            if count is not None:
                doc.chunk_count = count
            if status == "parsing":
                item.attempts += 1
            session.add(doc)
            session.add(item)
            await session.commit()

    async def drain(self):
        while not self.stopping:
            async with self.mutations:
                async with self.sessions() as session:
                    item = (await session.exec(select(KnowledgeImportItem).where(
                        KnowledgeImportItem.status == "queued"))).first()
                    if not item:
                        break
                    doc = await session.get(KnowledgeDocument, item.document_id)
                    if not doc or doc.status != "queued":
                        item.status = "cancelled"
                        session.add(item)
                        await session.commit()
                        continue
                    await self.phase(doc.id, item.id, "parsing", count=0)
            try:
                await asyncio.to_thread(self.vectors.delete, doc.id)
                directory = self.directory(doc.id)
                chunks = await asyncio.to_thread(parse_document,
                    directory / ("original." + doc.file_type), directory / "parsed")
                await self.phase(doc.id, item.id, "indexing", count=len(chunks))
                await asyncio.to_thread(self.vectors.write, doc.id, doc.filename, doc.relative_path,
                    chunks, lambda count: self.progress.update({doc.id: count}))
                # Keep deletion outside the visibility commit window.
                async with self.mutations:
                    await self.phase(doc.id, item.id, "ready", count=len(chunks))
                    await asyncio.to_thread(self.vectors.set_state, doc.id, "ready")
                    self.vectors.blocked_ids.discard(doc.id)
            except Exception as exc:
                logger.exception("文档导入失败 %s", doc.filename)
                await self.phase(doc.id, item.id, "failed", error=str(exc)[:1000])
            finally:
                self.progress.pop(doc.id, None)
        # Retry incomplete physical deletions after a restart or transient error.
        async with self.sessions() as session:
            ids = (await session.exec(select(KnowledgeDocument.id).where(
                KnowledgeDocument.status.in_(["deleting", "delete_failed"])))).all()
        for ident in ids:
            try:
                await self.delete(ident)
            except Exception:
                logger.exception("文档删除重试失败 %s", ident)

    async def delete(self, document_id):
        async with self.mutations:
            async with self.sessions() as session:
                doc = await session.get(KnowledgeDocument, document_id)
                if not doc:
                    raise LookupError("找不到这篇文档")
                if doc.status == "deleted":
                    return
                if doc.status in {"parsing", "indexing"}:
                    raise ValueError("文档正在处理，请完成后再删除")
                if doc.legacy and not doc.source_verified:
                    raise ValueError("历史来源尚未核实，请先运行历史来源核实工具")
                self.vectors.blocked_ids.add(doc.id)
                doc.status, doc.error = "deleting", None
                session.add(doc)
                await session.commit()
                try:
                    await asyncio.to_thread(self.vectors.set_state, doc.id, "deleting")
                    await asyncio.to_thread(self.vectors.delete, doc.id)
                    directory = self.directory(doc.id)
                    if directory.exists():
                        await asyncio.to_thread(shutil.rmtree, directory)
                    doc.status, doc.content_hash, doc.chunk_count = "deleted", None, 0
                    items = (await session.exec(select(KnowledgeImportItem).where(
                        KnowledgeImportItem.document_id == doc.id, KnowledgeImportItem.status.in_(ACTIVE)))).all()
                    for item in items:
                        item.status = "cancelled"
                        session.add(item)
                except Exception as exc:
                    doc.status, doc.error = "delete_failed", str(exc)[:1000]
                    raise
                finally:
                    doc.updated_at = now()
                    session.add(doc)
                    await session.commit()
