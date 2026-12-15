"""Audit historical source attribution before adding management metadata.

python -m app.knowledge.legacy --source-root PATH [--apply]
"""
import argparse
import asyncio
from collections import Counter, defaultdict
import hashlib
import json
import shutil
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from sqlmodel import select

from app.knowledge.models import KnowledgeDocument
from app.knowledge.structure_aware_chunking import _load_and_chunk


def verify_source(texts: list[str], candidates: list[Path]):
    verified = []
    for path in candidates:
        try:
            chunks = [doc.page_content for doc in _load_and_chunk(path, preserve_parent_text=False)]
        except (OSError, UnicodeError):
            continue
        if Counter(chunks) == Counter(texts):
            verified.append((path, "exact"))
            continue
        # Each old chunk must have a unique counterpart. Allow only appended text,
        # with multiplicities preserved, never infer ownership from filename alone.
        remaining = Counter(chunks)
        unmatched = []
        for text in texts:
            if remaining[text]:
                remaining[text] -= 1
            else:
                unmatched.append(text)
        for text in unmatched:
            matches = [chunk for chunk, count in remaining.items()
                       if count and chunk.startswith(text + "\n")]
            if len(matches) != 1:
                break
            remaining[matches[0]] -= 1
        else:
            if not +remaining and len(chunks) == len(texts):
                verified.append((path, "appended_text"))
    return verified[0] if len(verified) == 1 else (None, "unverified")


async def migrate(source_root: Path, manager, *, apply=False):
    async with manager.sessions() as session:
        legacy_ids = set((await session.exec(select(KnowledgeDocument.id).where(
            KnowledgeDocument.legacy == True, KnowledgeDocument.status != "deleted"))).all())
    with manager.vectors.lock:
        records = manager.vectors.collection.get(include=["documents", "metadatas"])
    groups = defaultdict(list)
    for ident, text, meta in zip(records["ids"], records["documents"], records["metadatas"]):
        if not (meta or {}).get("document_id") or (meta or {}).get("document_id") in legacy_ids:
            groups[(meta or {}).get("source", "未知来源")].append((ident, text, meta or {}))
    candidates = defaultdict(list)
    for path in source_root.rglob("*.md"):
        candidates[path.name].append(path)
    report = []
    for source, chunks in groups.items():
        path, verification = verify_source([row[1] for row in chunks], candidates[source])
        report.append({"source": source, "chunks": len(chunks), "verification": verification,
                       "path": str(path) if path else None})
    if not apply:
        return report
    # Persist a replayable snapshot of all original texts and metadata before writes.
    manager.root.mkdir(parents=True, exist_ok=True)
    backup = manager.root / "legacy-backups"
    backup.mkdir(exist_ok=True)
    signature = hashlib.sha256("\n".join(sorted(records["ids"])).encode()).hexdigest()[:16]
    snapshot = backup / f"metadata-{signature}.json"
    if not snapshot.exists():
        snapshot.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    for entry in report:
        source = entry["source"]
        chunks = groups[source]
        if entry["verification"] == "unverified":
            # Keep historical search working, without inventing a document boundary.
            continue
        document_id = uuid5(NAMESPACE_URL, "knowledge-legacy:" + "|".join(sorted(row[0] for row in chunks))).hex
        path = Path(entry["path"])
        directory = manager.directory(document_id)
        directory.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, directory / "original.md")
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if entry["verification"] == "exact" else None
        async with manager.sessions() as session:
            doc = await session.get(KnowledgeDocument, document_id)
            if doc is None:
                doc = KnowledgeDocument(id=document_id, filename=source,
                    relative_path=path.relative_to(source_root).as_posix(), file_type="md",
                    size_bytes=path.stat().st_size, content_hash=digest, status="ready",
                    chunk_count=len(chunks), legacy=True, source_verified=True,
                    error="来源原文有追加内容，当前向量保留历史版本；保存的原文件为核实时版本"
                          if entry["verification"] == "appended_text" else None)
                session.add(doc)
                await session.commit()
        for start in range(0, len(chunks), 256):
            batch = chunks[start:start + 256]
            with manager.vectors.lock:
                manager.vectors.collection.update(ids=[row[0] for row in batch], metadatas=[
                    {**row[2], "document_id": document_id, "chunk_index": start + index,
                     "source": source, "relative_path": doc.relative_path, "kb_state": "ready"}
                    for index, row in enumerate(batch)])
    (backup / f"audit-{signature}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


async def main():
    parser = argparse.ArgumentParser(description="核实历史来源，默认只审计；--apply 登记来源已核实的记录")
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.source_root.is_dir():
        parser.error("source-root 必须是现有文档目录")
    from app.config import Config
    from app.db.main import AsyncSessionLocal, async_engine
    from app.knowledge.manager import KnowledgeManager
    from app.knowledge.service import KnowledgeService
    manager = KnowledgeManager(AsyncSessionLocal, KnowledgeService(base_url=Config.OLLAMA_BASE_URL), Config.KNOWLEDGE_DATA_DIR)
    try:
        print(json.dumps(await migrate(args.source_root, manager, apply=args.apply), ensure_ascii=True, indent=2))
    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
