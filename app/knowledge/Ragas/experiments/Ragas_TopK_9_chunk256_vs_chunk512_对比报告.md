# Ragas Top-K=9，chunk=256 与 chunk=512 对比报告

比较对象是 Top-K 都为 9、分块策略相同、分块上限分别为 256 和 512 字符的两次运行。按问题文本对齐 10 道相同测试题。

## 总体指标

| 指标 | chunk=256 | chunk=512 | 变化（512 - 256） |
| --- | ---: | ---: | ---: |
| Faithfulness | 0.986 | 0.951 | -0.035 |
| Answer Relevancy | 0.865 | 0.872 | +0.007 |
| Context Recall | 1.000 | 1.000 | +0.000 |
| Context Precision | 0.760 | 0.881 | +0.121 |
| Context F1 | 0.846 | 0.933 | +0.087 |

## 主要结果

1. Context Recall 两次均为 1.000，本测试集上 chunk=512 没有继续提高参考答案覆盖。
2. Context Precision 从 0.760 升至 0.881，变化 +0.121。chunk=512 运行的检索上下文与参考答案匹配得分更高。
3. Context F1 从 0.846 升至 0.933，变化 +0.087。本轮综合检索指标更偏向 chunk=512。
4. Answer Relevancy 变化为 +0.007，Faithfulness 变化为 -0.035。chunk=512 的回答相关性略高，Faithfulness 略低。

## 运行配置核对

| 项目 | chunk=256 | chunk=512 |
| --- | --- | --- |
| 运行编号 | 20261214T041120Z_093b9603 | 20261215T054232Z_ff73ec6e |
| Top-K | 9 | 9 |
| chunk_max_chars | 256 | 512 |
| index_version 标识 | md17-sha256-f939b6dc981d | md17-chunk512-chroma-7510eba8-17be-4384-ae46-075c89174a4 |
| 分块策略 | markdown_structure | markdown_structure |
| 块重叠 | 20 | 20 |
| 最小块大小 | 20 | 20 |
| 标题切分级别 | 6 | 6 |
| 嵌入模型 | bge-m3 | bge-m3 |
| 生成模型 | deepseek-v4.1-flash-1017 | deepseek-v4.1-flash-1017 |
| 生成温度 | 0.7 | 0.7 |
| 评估模型 | gpt-6.2-sol | gpt-6.2-sol |
| 评估推理强度 | low | low |
| 提示词版本 | rag-grounded-answer-v1 | rag-grounded-answer-v1 |
| Ragas 版本 | 0.4.4 | 0.4.4 |

## 解释范围

两次配置除 chunk_max_chars 与 index_version 标识外，记录的其他关键设置一致。两个 index_version 字符串不同，且它们是配置中的标识，不能单凭该字段确认底层文档集合、分块产物和向量库版本完全可比。生成温度为 0.7，单次运行间也可能出现模型采样波动。
因此，结果支持“这两次实际运行中 chunk=512 的 Context Precision 和 Context F1 较高”这一观察，但还不能把全部分数变化严格归因于 chunk 大小。要做更强的因果比较，应从同一批源文件分别按两种 chunk 大小构建索引，并固定模型与评测条件，重复运行后比较。

## 逐题得分对比

| 题号 | 问题 | P256 | P512 | ΔP | R256 | R512 | F1 256 | F1 512 | Faithfulness 256 | Faithfulness 512 | Relevancy 256 | Relevancy 512 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 用摘要索引做 RAG 时，检索命中的摘要会直接交给模型作答吗？按笔记里的流程说明怎么处理。 | 0.333 | 1.000 | +0.667 | 1.000 | 1.000 | 0.500 | 1.000 | 1.000 | 1.000 | 0.803 | 0.738 |
| 2 | 我把文档切得很碎，检索时又只取少量结果。为什么可能漏掉关键前提？如果用 LangChain 的 RecursiveCharacterTextSplitter，默认会按什么顺序尝试切分？ | 1.000 | 0.917 | -0.083 | 1.000 | 1.000 | 1.000 | 0.957 | 1.000 | 1.000 | 0.854 | 0.889 |
| 3 | 多个命中的小块都属于同一节，但单看命中的片段容易漏掉前提。按笔记里的父子索引方案，检索时用哪一级块，生成时传什么给模型？ | 0.778 | 0.833 | +0.056 | 1.000 | 1.000 | 0.875 | 0.909 | 0.857 | 1.000 | 0.763 | 0.764 |
| 4 | 全文检索和向量检索主要有什么区别？ | 0.580 | 0.732 | +0.152 | 1.000 | 1.000 | 0.734 | 0.845 | 1.000 | 1.000 | 0.976 | 0.959 |
| 5 | BM25 和向量相似度的分数不在一个尺度上。为什么直接加权可能有问题？如果两路分数难以校准，RRF 依据什么融合结果？ | 0.792 | 1.000 | +0.208 | 1.000 | 1.000 | 0.884 | 1.000 | 1.000 | 0.875 | 0.879 | 0.882 |
| 6 | HNSW 查询时把 efSearch 调大，召回和查询延迟通常会怎么变？ | 1.000 | 1.000 | +0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.943 | 0.963 |
| 7 | LlamaIndex 的索引已用笔记中的默认本地存储方式持久化。程序重启后，如何从磁盘加载这个索引？ | 0.625 | 0.722 | +0.097 | 1.000 | 1.000 | 0.769 | 0.839 | 1.000 | 1.000 | 0.809 | 0.880 |
| 8 | LangChain 的 PromptTemplate 和 ChatPromptTemplate 分别适合什么用途？ | 0.623 | 0.895 | +0.273 | 1.000 | 1.000 | 0.767 | 0.945 | 1.000 | 0.833 | 0.892 | 0.911 |
| 9 | FastAPI 的商品创建接口有两条请求体约束：价格大于 0，商品描述最多 300 字符。在 Pydantic 模型中分别怎么设置？ | 1.000 | 1.000 | +0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.856 | 0.834 |
| 10 | 召回片段没覆盖参考答案中的关键条件，模型还补了上下文里没有的细节。用 Ragas 的哪两项指标分别检查这两个问题？ | 0.873 | 0.713 | -0.160 | 1.000 | 1.000 | 0.932 | 0.833 | 1.000 | 0.800 | 0.879 | 0.900 |

## 逐题变化说明

### 第 1 题

**问题**：用摘要索引做 RAG 时，检索命中的摘要会直接交给模型作答吗？按笔记里的流程说明怎么处理。

- chunk=256：Recall 1.000，Precision 0.333，F1 0.500，Faithfulness 1.000，Answer Relevancy 0.803，召回片段数 9。
- chunk=512：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.738，召回片段数 9。
- 判断：chunk=512 的 Context Precision 提升较明显。

### 第 2 题

**问题**：我把文档切得很碎，检索时又只取少量结果。为什么可能漏掉关键前提？如果用 LangChain 的 RecursiveCharacterTextSplitter，默认会按什么顺序尝试切分？

- chunk=256：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.854，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.917，F1 0.957，Faithfulness 1.000，Answer Relevancy 0.889，召回片段数 9。
- 判断：两次检索覆盖相同，分数变化较小。

### 第 3 题

**问题**：多个命中的小块都属于同一节，但单看命中的片段容易漏掉前提。按笔记里的父子索引方案，检索时用哪一级块，生成时传什么给模型？

- chunk=256：Recall 1.000，Precision 0.778，F1 0.875，Faithfulness 0.857，Answer Relevancy 0.763，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.833，F1 0.909，Faithfulness 1.000，Answer Relevancy 0.764，召回片段数 9。
- 判断：两次检索覆盖相同，分数变化较小。

### 第 4 题

**问题**：全文检索和向量检索主要有什么区别？

- chunk=256：Recall 1.000，Precision 0.580，F1 0.734，Faithfulness 1.000，Answer Relevancy 0.976，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.732，F1 0.845，Faithfulness 1.000，Answer Relevancy 0.959，召回片段数 9。
- 判断：chunk=512 的 Context Precision 提升较明显。

### 第 5 题

**问题**：BM25 和向量相似度的分数不在一个尺度上。为什么直接加权可能有问题？如果两路分数难以校准，RRF 依据什么融合结果？

- chunk=256：Recall 1.000，Precision 0.792，F1 0.884，Faithfulness 1.000，Answer Relevancy 0.879，召回片段数 9。
- chunk=512：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 0.875，Answer Relevancy 0.882，召回片段数 9。
- 判断：chunk=512 的 Context Precision 提升较明显。

### 第 6 题

**问题**：HNSW 查询时把 efSearch 调大，召回和查询延迟通常会怎么变？

- chunk=256：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.943，召回片段数 9。
- chunk=512：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.963，召回片段数 9。
- 判断：两次检索覆盖相同，分数变化较小。

### 第 7 题

**问题**：LlamaIndex 的索引已用笔记中的默认本地存储方式持久化。程序重启后，如何从磁盘加载这个索引？

- chunk=256：Recall 1.000，Precision 0.625，F1 0.769，Faithfulness 1.000，Answer Relevancy 0.809，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.722，F1 0.839，Faithfulness 1.000，Answer Relevancy 0.880，召回片段数 9。
- 判断：chunk=512 的综合检索得分有所提升。

### 第 8 题

**问题**：LangChain 的 PromptTemplate 和 ChatPromptTemplate 分别适合什么用途？

- chunk=256：Recall 1.000，Precision 0.623，F1 0.767，Faithfulness 1.000，Answer Relevancy 0.892，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.895，F1 0.945，Faithfulness 0.833，Answer Relevancy 0.911，召回片段数 9。
- 判断：chunk=512 的 Context Precision 提升较明显。

### 第 9 题

**问题**：FastAPI 的商品创建接口有两条请求体约束：价格大于 0，商品描述最多 300 字符。在 Pydantic 模型中分别怎么设置？

- chunk=256：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.856，召回片段数 9。
- chunk=512：Recall 1.000，Precision 1.000，F1 1.000，Faithfulness 1.000，Answer Relevancy 0.834，召回片段数 9。
- 判断：两次检索覆盖相同，分数变化较小。

### 第 10 题

**问题**：召回片段没覆盖参考答案中的关键条件，模型还补了上下文里没有的细节。用 Ragas 的哪两项指标分别检查这两个问题？

- chunk=256：Recall 1.000，Precision 0.873，F1 0.932，Faithfulness 1.000，Answer Relevancy 0.879，召回片段数 9。
- chunk=512：Recall 1.000，Precision 0.713，F1 0.833，Faithfulness 0.800，Answer Relevancy 0.900，召回片段数 9。
- 判断：chunk=512 的 Context Precision 下降较明显。
