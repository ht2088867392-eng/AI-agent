"""Create knowledge document and durable import tables."""
from alembic import op
import sqlalchemy as sa

revision = "c8d214knowledge"
down_revision = "9f5e81e101c9"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("knowledge_documents",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("relative_path", sa.Text(), nullable=False),
        sa.Column("file_type", sa.String(10), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("content_hash", sa.String(64), unique=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("legacy", sa.Boolean(), nullable=False),
        sa.Column("source_verified", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_knowledge_documents_status", "knowledge_documents", ["status"])
    op.create_table("knowledge_import_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("request_key", sa.String(64), nullable=False, unique=True),
        sa.Column("manifest_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("knowledge_import_items",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("job_id", sa.String(32), sa.ForeignKey("knowledge_import_jobs.id"), nullable=False),
        sa.Column("document_id", sa.String(32), sa.ForeignKey("knowledge_documents.id")),
        sa.Column("relative_path", sa.Text(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("attempts", sa.Integer(), nullable=False))
    op.create_index("ix_knowledge_import_items_job_id", "knowledge_import_items", ["job_id"])


def downgrade():
    op.drop_table("knowledge_import_items")
    op.drop_table("knowledge_import_jobs")
    op.drop_table("knowledge_documents")
