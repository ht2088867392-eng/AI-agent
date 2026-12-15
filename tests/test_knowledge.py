"""Real Chroma and SQL persistence with deterministic local embeddings."""
import asyncio
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlmodel import SQLModel, select
from sqlmodel.ext.asyncio.session import AsyncSession
from starlette.datastructures import UploadFile

from app.api.knowledge_recodes import knowledge_router
from app.knowledge.ingestion import parse_document
from app.knowledge.legacy import migrate, verify_source
from app.knowledge.manager import KnowledgeManager
from app.knowledge.models import KnowledgeDocument, KnowledgeImportItem
from app.knowledge.service import KnowledgeService
from app.knowledge.structure_aware_chunking import _load_and_chunk


class LocalEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [float(text.count("苹果") + 1), float(text.count("香蕉") + 1), float(len(text) % 17 + 1)]


async def setup(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{(tmp_path / 'records.db').as_posix()}")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    vectors = KnowledgeService(persist_directory=tmp_path / "chroma", embeddings=LocalEmbeddings())
    return KnowledgeManager(sessions, vectors, tmp_path / "data"), engine


async def upload(manager, contents, paths, key):
    files = [UploadFile(BytesIO(content), filename=Path(path).name) for content, path in zip(contents, paths)]
    return await manager.import_files(files, paths, key)


def test_import_search_duplicate_same_names_and_delete(tmp_path):
    async def scenario():
        manager, engine = await setup(tmp_path)
        try:
            job = await upload(manager, ["苹果资料".encode(), "香蕉资料".encode()],
                               ["甲/笔记.txt", "乙/笔记.txt"], "batch")
            assert job["total"] == 2
            assert manager.vectors.retrieve("苹果") == []
            await manager.drain()
            result = await manager.job(job["id"])
            assert result["counts"]["ready"] == 2
            docs = (await manager.list_documents())["items"]
            assert len({doc["id"] for doc in docs}) == 2
            assert {doc.metadata["relative_path"] for doc in manager.vectors.search().invoke("苹果")} == {"甲/笔记.txt", "乙/笔记.txt"}
            again = await upload(manager, ["苹果资料".encode(), "香蕉资料".encode()],
                                 ["甲/笔记.txt", "乙/笔记.txt"], "batch")
            assert again["id"] == job["id"]
            duplicate = await upload(manager, ["苹果资料".encode()], ["其他目录/副本.txt"], "duplicate")
            assert duplicate["counts"]["skipped"] == 1
            with pytest.raises(ValueError, match="相同请求编号"):
                await upload(manager, [b"different"], ["other.txt"], "batch")
            first_id = result["items"][0]["document_id"]
            await manager.delete(first_id)
            assert all(doc.metadata["document_id"] != first_id for doc in manager.vectors.retrieve("苹果"))
            assert not manager.directory(first_id).exists()
            await manager.delete(first_id)
            new = await upload(manager, ["苹果资料".encode()], ["笔记.txt"], "after-delete")
            assert new["items"][0]["status"] == "queued"
            assert new["items"][0]["document_id"] != first_id
        finally:
            await engine.dispose()
    asyncio.run(scenario())


def test_partial_write_failure_retry_and_restart(tmp_path, monkeypatch):
    async def scenario():
        manager, engine = await setup(tmp_path)
        try:
            job = await upload(manager, ["苹果".encode() * 3000], ["笔记.txt"], "retry")
            ident = job["items"][0]["document_id"]
            real_write = manager.vectors.write
            def fail(*args):
                real_write(args[0], args[1], args[2], args[3][:1], args[4])
                raise RuntimeError("模型暂时不可用")
            monkeypatch.setattr(manager.vectors, "write", fail)
            await manager.drain()
            assert (await manager.job(job["id"]))["counts"]["failed"] == 1
            assert manager.vectors.collection.count() == 1
            assert manager.vectors.retrieve("苹果") == []
            monkeypatch.setattr(manager.vectors, "write", real_write)
            await manager.retry(job["id"])
            async with manager.sessions() as session:
                doc = await session.get(KnowledgeDocument, ident)
                doc.status = "indexing"
                session.add(doc)
                item = (await session.exec(select(KnowledgeImportItem).where(KnowledgeImportItem.document_id == ident))).one()
                item.status = "indexing"
                session.add(item)
                await session.commit()
            restarted = KnowledgeManager(manager.sessions, manager.vectors, manager.root)
            await restarted.start()
            for _ in range(100):
                if (await restarted.job(job["id"]))["status"] != "running":
                    break
                await asyncio.sleep(.05)
            await restarted.stop()
            result = await restarted.job(job["id"])
            assert result["counts"]["ready"] == 1
            doc = await restarted.document(ident)
            assert manager.vectors.collection.count() == doc["chunk_count"]
            assert manager.vectors.retrieve("苹果")
            assert result["items"][0]["attempts"] == 2
        finally:
            await engine.dispose()
    asyncio.run(scenario())


def test_delete_failure_hides_chunks_and_can_retry(tmp_path, monkeypatch):
    async def scenario():
        manager, engine = await setup(tmp_path)
        try:
            job = await upload(manager, [b"content"], ["test.txt"], "delete")
            await manager.drain()
            ident = job["items"][0]["document_id"]
            original = manager.vectors.delete
            def fail(_):
                raise RuntimeError("disk busy")
            monkeypatch.setattr(manager.vectors, "delete", fail)
            with pytest.raises(RuntimeError):
                await manager.delete(ident)
            assert (await manager.document(ident))["status"] == "delete_failed"
            assert manager.vectors.retrieve("content") == []
            monkeypatch.setattr(manager.vectors, "delete", original)
            await manager.delete(ident)
            assert manager.vectors.collection.count() == 0
        finally:
            await engine.dispose()
    asyncio.run(scenario())


def test_format_parsing_and_parent_markdown_content(tmp_path):
    from docx import Document as WordDocument
    markdown = tmp_path / "note.md"
    markdown.write_text("前言内容\n# 父标题\n父级正文\n## 子标题\n子级正文", encoding="utf-8")
    text = "\n".join(doc.page_content for doc in parse_document(markdown, tmp_path / "parsed"))
    assert all(part in text for part in ["前言内容", "父级正文", "子级正文"])
    word = WordDocument()
    word.add_paragraph("Word 段落")
    word.add_table(rows=1, cols=1).cell(0, 0).text = "表格内容"
    path = tmp_path / "word.docx"
    word.save(path)
    text = "\n".join(doc.page_content for doc in parse_document(path, tmp_path / "parsed"))
    assert "Word 段落" in text and "表格内容" in text


def test_legacy_migration_verifies_contents_not_just_source(tmp_path):
    async def scenario():
        manager, engine = await setup(tmp_path)
        try:
            root = tmp_path / "sources"
            root.mkdir()
            path = root / "legacy.md"
            path.write_text("# 资料\n苹果历史内容", encoding="utf-8")
            docs = _load_and_chunk(path, preserve_parent_text=False)
            manager.vectors.get_vectorstore().add_documents(docs, ids=["old-record"])
            assert manager.vectors.retrieve("苹果")
            audit = await migrate(root, manager)
            assert audit[0]["verification"] == "exact"
            assert manager.vectors.collection.get()["metadatas"][0].get("document_id") is None
            await migrate(root, manager, apply=True)
            document = (await manager.list_documents())["items"][0]
            assert document["legacy"] and document["source_verified"]
            assert manager.vectors.collection.count() == 1
            assert manager.vectors.retrieve("苹果")[0].metadata["document_id"] == document["id"]
            await migrate(root, manager, apply=True)
            assert (await manager.list_documents())["total"] == 1
            await manager.delete(document["id"])
            assert manager.vectors.retrieve("苹果") == []
            assert path.exists()
            path.write_text("# 资料\n完全无关的内容", encoding="utf-8")
            assert verify_source([docs[0].page_content], [path])[0] is None
        finally:
            await engine.dispose()
    asyncio.run(scenario())


def test_http_upload_listing_details_and_partial_batch_delete(tmp_path):
    manager, engine = asyncio.run(setup(tmp_path))
    app = FastAPI()
    app.state.knowledge_manager = manager
    app.include_router(knowledge_router)
    with TestClient(app) as http:
        response = http.post("/api/v1/knowledge/imports", files=[("files", ("note.txt", b"text", "text/plain")),
            ("files", ("unsupported.exe", b"data", "application/octet-stream"))],
            data={"paths": '["folder/note.txt", "unsupported.exe"]', "request_key": "http"})
        assert response.status_code == 202
        job = response.json()
        assert job["counts"]["rejected"] == 1
        asyncio.run(manager.drain())
        listing = http.get("/api/v1/knowledge/documents?q=note&file_type=txt").json()
        assert listing["total"] == 1
        ident = listing["items"][0]["id"]
        assert http.get(f"/api/v1/knowledge/documents/{ident}").json()["relative_path"] == "folder/note.txt"
        assert http.get(f"/api/v1/knowledge/documents/{ident}/chunks").json()["items"][0]["content"] == "text"
        result = http.post("/api/v1/knowledge/documents/batch-delete", json={"ids": [ident, "missing"]}).json()
        assert [item["deleted"] for item in result["items"]] == [True, False]
        assert http.get(f"/api/v1/knowledge/documents/{ident}").status_code == 404
        assert http.get("/api/v1/knowledge/documents?offset=-1").status_code == 422
        assert http.post("/api/v1/knowledge/imports", files={"files": ("x.txt", b"x")},
            data={"paths": '["../x.txt"]', "request_key": "unsafe"}).status_code == 422
    asyncio.run(engine.dispose())
