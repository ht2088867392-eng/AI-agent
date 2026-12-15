"""Format-specific extraction with shared text splitting."""
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.knowledge.structure_aware_chunking import _load_and_chunk

SUPPORTED_EXTENSIONS = {".md", ".txt", ".pdf", ".docx"}


def parse_document(path: Path, output_dir: Path) -> list[Document]:
    suffix = path.suffix.lower()
    if suffix == ".md":
        documents = _load_and_chunk(path)
    elif suffix == ".pdf":
        from app.knowledge.pdf_parser_chunking.service import get_documents
        documents = get_documents(path, output_dir=output_dir)
    else:
        if suffix == ".docx":
            from docx import Document as WordDocument
            parts = []
            for block in WordDocument(path).iter_inner_content():
                if hasattr(block, "text"):
                    parts.append(block.text)
                else:
                    parts.extend(" | ".join(cell.text for cell in row.cells) for row in block.rows)
            text = "\n\n".join(parts)
        elif suffix == ".txt":
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                text = path.read_text(encoding="gb18030")
        else:
            raise ValueError("支持的格式为 MD、TXT、PDF、DOCX")
        documents = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50).create_documents([text])
    documents = [doc for doc in documents if doc.page_content.strip()]
    if not documents:
        raise ValueError("未解析出可检索的文本，请检查文件内容或 OCR 配置")
    return documents
