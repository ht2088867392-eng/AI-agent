from pathlib import Path
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma

from app.knowledge.pdf_parser_chunking.service import get_documents
from app.knowledge.structure_aware_chunking import _load_and_chunk

# 持久化向量库
PERSIST_DIR = str(Path(__file__).parent / "chroma_db")
COLLECTION_NAME = "knowledge"


class KnowledgeService:
    def __init__(self):
        self.embeddings_model = OllamaEmbeddings(model="bge-m3")

    def detect_file_type(self, path: str | Path) -> str:
        """根据扩展名判断文件类型，返回处理器标识。"""
        suffix_map = {
            '.md': 'markdown',
            '.pdf': 'pdf',
            '.txt': 'text',
            '.docx': 'word',
        }
        ext = Path(path).suffix.lower()  # '.pdf'，无扩展名时为 ''
        if ext not in suffix_map:
            raise ValueError(f"不支持的文件类型: {path}")
        return suffix_map[ext]

    def build(self, md_path: str | Path):
        """
        构建向量库并持久化到磁盘（只在首次或文档更新时调用）。
        :param md_path:需要向量化文件的绝对路径
        """
        file_type = self.detect_file_type(md_path)
        print(f"文件类型：{file_type}")
        # pdf文档向量化
        if file_type == "pdf":
            documents = get_documents(md_path)
        # md文档向量化
        else:
            documents = _load_and_chunk(md_path)
        # from_documents + persist_directory：向量自动落盘
        Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings_model,
            persist_directory=PERSIST_DIR,
            collection_name=COLLECTION_NAME,
        )

    def get_vectorstore(self) -> Chroma:
        """加载磁盘上已存在的向量库（不重复写入）。"""
        print("已加载向量库")
        return Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=self.embeddings_model,
            persist_directory=PERSIST_DIR,
        )

    def search(self, k: int = 6):
        """从已落盘的向量库检索。"""
        retriever = self.get_vectorstore().as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        )
        return retriever


if __name__ == "__main__":
    from langchain_core.prompts import PromptTemplate
    from app.agent.agent import model

    service = KnowledgeService()

    # 首次（或 md 有更新时）才建库落盘；之后这行可注释掉
    # service.build("E:/笔记/我的脑图/AI应用开发学习/提示词模板范例.md")

    # 之后每次运行直接加载磁盘向量检索
    document = service.search().invoke("智能体里怎么使用提示词")
    # for doc in documents:
    #     print(doc.page_content, "\n---")

    prompt = PromptTemplate(
        template="你是一个知识库助手，请根据通过RAG技术从知识库中检索出的内容，回答用户的问题。请确保答案来自知识库中的信息。问题：{question}，检索到的内容：{context}",
        input_variables=["question", "context"]
    )
    print(model.invoke(prompt.format(question="智能体里怎么使用提示词", context=document.page_content)))
