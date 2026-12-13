import json
from pathlib import Path
from datasets import Dataset
from ragas.metrics import (
    answer_relevancy,
    faithfulness,
    context_recall,
    context_precision,
)
from pathlib import Path
from langchain_core.prompts import ChatPromptTemplate
from app.agent.agent import model
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
# 用于将 LangChain 库中的嵌入模型（比如tonyi）
from ragas.embeddings import LangchainEmbeddingsWrapper
# 用于将 LangChain 库中的大语言模型（比如tonyi）
from ragas.llms import LangchainLLMWrapper
# 评估函数，接收数据集（包含问题、上下文、回答等）和指定的评估指标，运行评估并返回结果
from ragas import evaluate

from app.knowledge.service import KnowledgeService
from app.models import get_ds_model_client, get_ollama_embedding

knowledge = KnowledgeService()

testset_path = (
        Path(__file__).resolve().parents[3]
        / "scripts"
        / "ragas_testset_10.json"
)

with testset_path.open("r", encoding="utf-8") as file:
    testset = json.load(file)

questions = []
answers = []
contexts = []
ground_truth = []
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个知识库助手，请根据通过RAG技术从知识库中检索出的内容，"
               "回答用户的问题。请确保答案来自知识库中的信息。检索到的内容：{context}"),
    ("user", "{input}"),
])
retriever = knowledge.search()
chain1 = create_stuff_documents_chain(model, prompt)
chain2 = create_retrieval_chain(retriever, chain1)

for sample in testset:
    question = sample["user_input"]

    # 这里需要替换成你项目中实际调用 RAG 的代码。
    # 它需要返回生成的回答，以及实际检索到的文本片段。

    result = chain2.invoke({"input": question})

    questions.append(question)
    answers.append(result["answer"])
    contexts.append([doc.page_content for doc in result["context"]])  # list[str]
    ground_truth.append(sample["reference"])

llms = get_ds_model_client()
embeddings = get_ollama_embedding()
# 配器（Wrapper）转换，作用是把 LangChain 格式的模型包装成 Ragas 能使用的格式。
vllm = LangchainLLMWrapper(llms)
vllm_e = LangchainEmbeddingsWrapper(embeddings)
# 测试集
data = {
    "question": questions,  # 问题
    "answer": answers,  # 回复结果
    "contexts": contexts,  # 生成回答的原文档
    "ground_truth": ground_truth  # 期望的回答
}

# 把普通 Python 字典转换成 Ragas 可识别的 Dataset 对象。
dataset = Dataset.from_dict(data)

result = evaluate(
    dataset=dataset,
    llm=vllm,
    embeddings=vllm_e,
    # metircs修改对应的评估数据
    metrics=[
        context_precision,
        context_recall,
        faithfulness,
        answer_relevancy,
    ], raise_exceptions=False
)


def calc_f1(evaluate_result):
    context_precisions = evaluate_result["context_precision"]
    context_recalls = evaluate_result["context_recall"]
    print("context_precisions=", context_precisions)
    print("context_recalls=", context_recalls)
    context_precision_score = sum(context_precisions) / len(context_precisions)
    context_recall_score = sum(context_recalls) / len(context_recalls)
    f1_score = (2 * context_precision_score * context_recall_score) / (context_precision_score + context_recall_score)
    return round(f1_score, 4)


f1 = calc_f1(result)

df = result.to_pandas()
print(df)
print(f"F1分数：{f1}")
output_path = Path(__file__).resolve().parent / "ragas_reval_new.csv"
df.to_csv(output_path, index=True)
