import asyncio
import json
import math
from pathlib import Path
from openai import AsyncOpenAI
from ragas.llms import llm_factory
# Ragas 0.4 的数据集与实验接口，以及新版指标集合。
from ragas import Dataset, experiment
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)

from ragas.embeddings import BaseRagasEmbedding

from app.knowledge.service import KnowledgeService
from app.models import get_ds_model_client, get_ollama_embedding, DEEPSEEK_API_KEY, DEEPSEEK_URL, DEEPSEEK_CHAT_MODEL
from langchain_core.prompts import ChatPromptTemplate
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain


class OllamaRagasEmbeddings(BaseRagasEmbedding):
    """将现有 Ollama Embeddings 客户端适配到 Ragas 现代嵌入接口。"""

    def __init__(self, embeddings):
        super().__init__()
        self.embeddings = embeddings

    def embed_text(self, text, **kwargs):
        return self.embeddings.embed_query(text)

    async def aembed_text(self, text, **kwargs):
        return await self.embeddings.aembed_query(text)


# 将测试 JSON 载入 Ragas Dataset，作为实验输入。
testset_path = (
    Path(__file__).resolve().parents[3]
    / "scripts"
    / "ragas_testset_10.json"
)
# 测试集提供问题和参考答案；实际回答及检索上下文会在实验时动态生成。
testset = json.loads(testset_path.read_text(encoding="utf-8"))

# 创建本地 CSV 后端的数据集，实验结果将保存在当前 Ragas 目录下。
dataset = Dataset(
    name="ragas_testset_10",
    backend="local/csv",
    root_dir=str(Path(__file__).resolve().parent),
)

# 只将评估所需的问题与参考答案写入输入数据集。
for sample in testset:
    dataset.append({
        "user_input": sample["user_input"],
        "reference": sample["reference"],
    })

dataset.save()


knowledge = KnowledgeService()

# 定义 RAG 回答格式：答案必须依据检索上下文，缺少依据时明确表示不知道。
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "你是一个知识库助手。请只根据检索上下文回答问题。"
        "如果上下文没有答案，请说明不知道。上下文：{context}",
    ),
    ("user", "{input}"),
])

# 固定本轮检索数量，方便在实验结果中与其他 k 值进行比较。
retriever = knowledge.search(k=6)  # 显式记录本轮使用的 k
# 将检索到的文档拼入提示词，再调用生成模型形成完整 RAG 链。
combine_chain = create_stuff_documents_chain(get_ds_model_client(temperature=0), prompt)
rag_chain = create_retrieval_chain(retriever, combine_chain)

# 评估模型用于 LLM 判分，温度设为 0 以减少评分波动。
# 答案相关性还需要嵌入模型计算生成问题与原问题的相似度。
client = AsyncOpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_URL,
)
evaluator_llm = llm_factory(
    DEEPSEEK_CHAT_MODEL,
    client=client,
    temperature=0,
    max_tokens=4096,
)
evaluator_embeddings = OllamaRagasEmbeddings(get_ollama_embedding())

# 初始化四项 RAG 指标：忠实度、答案相关性、上下文召回率和上下文精度。
faithfulness = Faithfulness(llm=evaluator_llm)
answer_relevancy = AnswerRelevancy(
    llm=evaluator_llm,
    embeddings=evaluator_embeddings,
)
context_recall = ContextRecall(llm=evaluator_llm)
context_precision = ContextPrecision(llm=evaluator_llm)


def calc_context_f1(precision, recall):
    """计算单题上下文精确率与召回率的调和平均。"""
    if precision is None or recall is None:
        return None
    if not math.isfinite(precision) or not math.isfinite(recall):
        return None

    denominator = precision + recall
    if denominator == 0:
        return 0.0
    return 2 * precision * recall / denominator


@experiment()
async def run_ragas(row):
    # 对当前测试问题运行 RAG，取得生成答案和实际参与生成的检索文档。
    # chain.invoke 是同步调用；放进线程，避免阻塞异步实验循环。
    rag_output = await asyncio.to_thread(
        rag_chain.invoke,
        {"input": row["user_input"]},
    )

    response = rag_output["answer"]
    retrieved_contexts = [
        doc.page_content for doc in rag_output["context"]
    ]

    # 指标共享同一组输入：问题、模型回答、实际召回上下文和参考答案。
    faith_result = await faithfulness.ascore(
        user_input=row["user_input"],
        response=response,
        retrieved_contexts=retrieved_contexts,
    )

    relevance_result = await answer_relevancy.ascore(
        user_input=row["user_input"],
        response=response,
    )

    recall_result = await context_recall.ascore(
        user_input=row["user_input"],
        retrieved_contexts=retrieved_contexts,
        reference=row["reference"],
    )

    precision_result = await context_precision.ascore(
        user_input=row["user_input"],
        retrieved_contexts=retrieved_contexts,
        reference=row["reference"],
    )

    # 将原始测试字段、RAG 输出、各指标分数及评分理由一并写入实验结果。
    return {
        **row,
        "response": response,
        "retrieved_contexts": retrieved_contexts,

        "faithfulness": faith_result.value,
        "faithfulness_reason": faith_result.reason,

        "answer_relevancy": relevance_result.value,
        "answer_relevancy_reason": relevance_result.reason,

        "context_recall": recall_result.value,
        "context_recall_reason": recall_result.reason,

        "context_precision": precision_result.value,
        "context_precision_reason": precision_result.reason,

        "context_f1": calc_context_f1(
            precision_result.value,
            recall_result.value,
        ),

        "retrieval_k": 6,
    }


if __name__ == "__main__":
    # 运行实验并把每题 F1 与其他指标一同保存到实验结果中。
    experiment_result = asyncio.run(
        run_ragas.arun(dataset, name="ragas_k6_baseline")
    )
    results = experiment_result.to_pandas()

    print(f"\n测试题数：{len(dataset)}")
    print(f"成功返回结果：{len(results)}")

    if results.empty:
        print("没有可汇总的评测结果，请检查前面的错误信息。")
    else:
        metrics = {
            "faithfulness": "忠实度",
            "answer_relevancy": "答案相关性",
            "context_recall": "上下文召回率",
            "context_precision": "上下文精度",
            "context_f1": "逐题上下文 F1",
        }

        print("\n最终评测指标：")
        for key, label in metrics.items():
            # 排除缺失值、NaN 和无穷大。
            values = [
                value
                for value in results[key]
                if value is not None and math.isfinite(value)
            ]

            if values:
                average = sum(values) / len(values)
                print(
                    f"{label}平均值：{average:.4f}"
                    f"（有效题数：{len(values)}/{len(dataset)}）"
                )
            else:
                print(f"{label}：无有效评分")