"""Persistent document and import bookkeeping."""
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import BigInteger, Column, Text
from sqlmodel import Field, SQLModel


def new_id() -> str:
    return uuid4().hex


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class KnowledgeDocument(SQLModel, table=True):
    __tablename__ = "knowledge_documents"
    id: str = Field(default_factory=new_id, primary_key=True, max_length=32)
    filename: str = Field(max_length=255)
    relative_path: str = Field(sa_column=Column(Text, nullable=False))
    file_type: str = Field(max_length=10)
    size_bytes: int = Field(default=0, sa_type=BigInteger)
    content_hash: str | None = Field(default=None, max_length=64, unique=True)
    status: str = Field(default="queued", max_length=24, index=True)
    chunk_count: int = 0
    error: str | None = Field(default=None, sa_column=Column(Text))
    legacy: bool = False
    source_verified: bool = True
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class KnowledgeImportJob(SQLModel, table=True):
    __tablename__ = "knowledge_import_jobs"
    id: str = Field(default_factory=new_id, primary_key=True, max_length=32)
    request_key: str = Field(max_length=64, unique=True)
    manifest_hash: str = Field(max_length=64)
    created_at: datetime = Field(default_factory=now)


class KnowledgeImportItem(SQLModel, table=True):
    __tablename__ = "knowledge_import_items"
    id: str = Field(default_factory=new_id, primary_key=True, max_length=32)
    job_id: str = Field(foreign_key="knowledge_import_jobs.id", index=True, max_length=32)
    document_id: str | None = Field(default=None, foreign_key="knowledge_documents.id", max_length=32)
    relative_path: str = Field(sa_column=Column(Text, nullable=False))
    status: str = Field(default="queued", max_length=24)
    error: str | None = Field(default=None, sa_column=Column(Text))
    attempts: int = 0
