import os
import json
from datetime import datetime
import torch
import doclayout_yolo.nn.tasks
from mineru.render import render_content_list
from mineru.parser.writer import FileBasedDataWriter
from mineru.parser import parse, ParseResult
from pathlib import Path
from dotenv import load_dotenv

from langchain_core.documents import Document

torch.serialization.add_safe_globals([doclayout_yolo.nn.tasks.YOLOv10DetectionModel])
load_dotenv()


# 内容提取相关，分块
class MinerURAGSystem:
    """
    整体流程：PDF文件 → MinerU解析 → json结构化内容 → 自定义文本/表格切块 → DashScope向量化 → Chroma持久化存储 → 向量检索
    """
    def process_documents(self, input_path, output_dir=None):

        output_dir = str(output_dir or Path(__file__).parent / "processed")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        processed_files = []
        pdf_file_name = Path(input_path).stem
        output_path = os.path.join(output_dir, pdf_file_name)

        # 4.0 核心调用：parse 直接接收文件路径，返回 ParseResult
        result: ParseResult = parse(
            path=input_path,
            tier="standard",  # 档位：flash/basic/standard/advanced
            ocr_mode="auto",  # 核心修正点：使用 ocr_mode 控制解析模式
            image_analysis=True  # 默认开启图像分析
        )

        # 方式一：直接使用 ParseResult 获取结构化内容 (推荐)
        # content_list 是一个 list[dict]，可以直接使用
        os.makedirs(output_path, exist_ok=True)
        result.save(FileBasedDataWriter(str(output_path)))
        content_list = render_content_list(result.middle_json)

        # 如果需要将结果持久化到磁盘，可以手动保存
        content_file = os.path.join(output_path, "content_list.json")
        os.makedirs(output_path, exist_ok=True)
        with open(content_file, 'w', encoding='utf-8') as f:
            json.dump(content_list, f, ensure_ascii=False, indent=2)
        processed_files.append(content_file)


        return processed_files

    # 切块——  数据，分块大小
    def _split_into_chunks(self, content_data, chunk_size, overlap):
        chunks = []
        current_chunk = []
        current_length = 0
        #  提前文档数据： 加了一点判断-- 标题 非标题的存储
        for item in content_data:
            if item.get('type') == 'text':
                text = item.get('text', '')
                if not text:
                    continue
                if item.get('text_level', 0) > 0:
                    if current_chunk:
                        chunks.append(
                            {'text': ' '.join(current_chunk), 'metadata': {'chunk_type': 'text', 'has_title': True}})
                    current_chunk = [f"## {text}"]
                    current_length = len(text)
                elif current_length + len(text) > chunk_size and current_chunk:
                    chunks.append({'text': ' '.join(current_chunk), 'metadata': {'chunk_type': 'text'}})
                    current_chunk = [text]
                    current_length = len(text)
                else:
                    current_chunk.append(text)
                    current_length += len(text)

            elif item.get('type') == 'table':
                if current_chunk:
                    chunks.append({'text': ' '.join(current_chunk), 'metadata': {'chunk_type': 'text'}})
                    current_chunk = []
                    current_length = 0

                table_body = item.get('table_body', '')
                if table_body:
                    if len(table_body) <= chunk_size:
                        chunks.append({
                            'text': table_body,
                            'metadata': {
                                'chunk_type': 'table',
                                'page_idx': item.get('page_idx', 0),
                                'has_caption': len(item.get('table_caption', [])) > 0,
                                'has_footnote': len(item.get('table_footnote', [])) > 0
                            }
                        })
                    else:
                        table_chunks = self._split_table_into_chunks(table_body, chunk_size)
                        for i, chunk in enumerate(table_chunks):
                            chunks.append({
                                'text': chunk,
                                'metadata': {
                                    'chunk_type': 'table',
                                    'page_idx': item.get('page_idx', 0),
                                    'table_chunk_index': i,
                                    'total_table_chunks': len(table_chunks)
                                }
                            })
        if current_chunk:
            chunks.append({'text': ' '.join(current_chunk), 'metadata': {'chunk_type': 'text'}})
        return chunks

    # 表格切块
    def _split_table_into_chunks(self, table_html, chunk_size):
        chunks = []
        if table_html.startswith('<table>'):
            table_content = table_html[7:-8]
        else:
            table_content = table_html
        rows = table_content.split('<tr>')
        table_head = rows[1]
        current_chunk = '<table>' + table_head
        print('表头:', current_chunk)

        current_chunk_size = len(current_chunk)
        for row in rows[2:]:
            row_content = '<tr>' + row
            if current_chunk_size + len(row_content) > chunk_size and current_chunk != '<table>':
                current_chunk += '</table>'
                chunks.append(current_chunk)
                current_chunk = '<table>' + table_head + row_content
                current_chunk_size = len(current_chunk)
            else:
                current_chunk += row_content
                current_chunk_size += len(row_content)

        if current_chunk != '<table>' + table_head:
            current_chunk += '</table>'
            chunks.append(current_chunk)
        return chunks

    # 组装Document对象
    def chunk_and_embed(self, content_files, chunk_size=512, overlap=50):
        documents = []
        for file_path in content_files:
            with open(file_path, 'r', encoding='utf-8') as f:
                content_data = json.load(f)
            doc_metadata = {
                'source': os.path.basename(file_path),
                'file_type': 'pdf',
                'processing_date': datetime.now().isoformat()
            }
            text_chunks = self._split_into_chunks(content_data, chunk_size, overlap)
            for i, chunk in enumerate(text_chunks):
                documents.append(
                    Document(
                        page_content=chunk['text'],
                        metadata={**doc_metadata, **chunk['metadata']},
                    )
                )

        return documents


# 获取Document对象列表，用于向量化
def get_documents(my_path, output_dir=None):
    """
        获取Document对象列表，用于向量化
    Args:
        my_path: 需要向量化的PDF所在目录路径
    Returns:
        Document对象列表

    """
    processed_files = MinerURAGSystem().process_documents(input_path=my_path, output_dir=output_dir)
    documents = MinerURAGSystem().chunk_and_embed(processed_files)
    return documents
