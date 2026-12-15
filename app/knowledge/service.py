"""Shared Chroma access for ingestion and the Agent's retriever API."""
from pathlib import Path
from threading import RLock
from typing import Any
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_ollama import OllamaEmbeddings

PERSIST_DIR = str(Path(__file__).parent / "chroma_db")
COLLECTION_NAME = "knowledge"


class KnowledgeRetriever(BaseRetriever):
    service: Any
    k: int = 6

    def _get_relevant_documents(self, query: str, *, run_manager) -> list[Document]:
        return self.service.retrieve(query, self.k)


class KnowledgeService:
    def __init__(self, *, persist_directory=PERSIST_DIR, embeddings=None, base_url="http://localhost:11434"):
        self.embeddings_model = embeddings or OllamaEmbeddings(model="bge-m3", base_url=base_url)
        self.persist_directory = str(persist_directory)
        self._store = None
        self.lock = RLock()
        self.blocked_ids = set()

    def get_vectorstore(self) -> Chroma:
        with self.lock:
            if self._store is None:
                self._store = Chroma(collection_name=COLLECTION_NAME,
                    embedding_function=self.embeddings_model, persist_directory=self.persist_directory)
            return self._store

    @property
    def collection(self):
        return self.get_vectorstore()._collection

    def detect_file_type(self, path: str | Path) -> str:
        from app.knowledge.ingestion import SUPPORTED_EXTENSIONS
        suffix = Path(path).suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"不支持的文件类型: {suffix}")
        return {".md": "markdown", ".txt": "text", ".pdf": "pdf", ".docx": "word"}[suffix]

    def write(self, document_id: str, filename: str, relative_path: str, documents: list[Document], progress):
        for start in range(0, len(documents), 32):
            batch = documents[start:start + 32]
            texts = [doc.page_content for doc in batch]
            embeddings = self.embeddings_model.embed_documents(texts)
            metadatas = []
            for index, doc in enumerate(batch, start):
                metadata = {key: value for key, value in doc.metadata.items()
                            if isinstance(value, (str, int, float, bool))}
                metadata.update(document_id=document_id, source=filename, relative_path=relative_path,
                                chunk_index=index, kb_state="staging")
                metadatas.append(metadata)
            with self.lock:
                self.collection.upsert(ids=[f"{document_id}:{i}" for i in range(start, start + len(batch))],
                    documents=texts, metadatas=metadatas, embeddings=embeddings)
            progress(start + len(batch))

    def set_state(self, document_id: str, state: str):
        with self.lock:
            records = self.collection.get(where={"document_id": document_id}, include=["metadatas"])
            for start in range(0, len(records["ids"]), 256):
                self.collection.update(ids=records["ids"][start:start + 256],
                    metadatas=[{**meta, "kb_state": state} for meta in records["metadatas"][start:start + 256]])

    def delete(self, document_id: str):
        with self.lock:
            self.collection.delete(where={"document_id": document_id})

    def chunks(self, document_id: str) -> list[dict]:
        with self.lock:
            records = self.collection.get(where={"document_id": document_id}, include=["documents", "metadatas"])
        chunks = [{"id": ident, "content": text, "metadata": meta}
                  for ident, text, meta in zip(records["ids"], records["documents"], records["metadatas"])]
        return sorted(chunks, key=lambda chunk: chunk["metadata"].get("chunk_index", 0))

    def retrieve(self, query: str, k: int = 6) -> list[Document]:
        with self.lock:
            # IDs include historical records whose metadata predates management.
            records = self.collection.get(include=["metadatas"])
            eligible = [ident for ident, meta in zip(records["ids"], records["metadatas"])
                        if (meta or {}).get("kb_state", "ready") == "ready"
                        and (meta or {}).get("document_id") not in self.blocked_ids]
            if not eligible:
                return []
        embedding = self.embeddings_model.embed_query(query)
        with self.lock:
            # Recheck after embedding because a deletion may have committed meanwhile.
            records = self.collection.get(ids=eligible, include=["metadatas"])
            eligible = [ident for ident, meta in zip(records["ids"], records["metadatas"])
                        if (meta or {}).get("kb_state", "ready") == "ready"
                        and (meta or {}).get("document_id") not in self.blocked_ids]
            if not eligible:
                return []
            result = self.collection.query(query_embeddings=[embedding], ids=eligible,
                n_results=min(max(k, 1), len(eligible)), include=["documents", "metadatas"])
            return [Document(page_content=text, metadata=meta or {})
                    for text, meta in zip(result["documents"][0], result["metadatas"][0])]

    def search(self, k: int = 6):
        return KnowledgeRetriever(service=self, k=k)

    def build(self, md_path: str | Path):
        import asyncio
        from app.knowledge.manager import KnowledgeManager
        from app.db.main import AsyncSessionLocal
        from app.config import Config
        async def run():
            manager = KnowledgeManager(AsyncSessionLocal, self, Config.KNOWLEDGE_DATA_DIR)
            await manager.import_local(Path(md_path))
            await manager.drain()
        return asyncio.run(run())
