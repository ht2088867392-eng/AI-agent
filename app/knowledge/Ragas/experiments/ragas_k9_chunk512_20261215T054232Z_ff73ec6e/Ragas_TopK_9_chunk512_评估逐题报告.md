# Ragas Top-K=9、chunk=512 评估逐题报告

本报告按当前测试集顺序列出问题、参考答案、模型回答、实际召回的 9 段上下文及 Ragas 评分。

## 运行配置

- 运行编号：20261215T054232Z_ff73ec6e
- Top-K：9
- 分块大小上限：512 字符
- 分块重叠：20 字符
- 最小块大小：20 字符
- 标题切分级别：6
- 分块策略：markdown_structure
- 索引版本标识：md17-chunk512-chroma-7510eba8-17be-4384-ae46-075c89174a4
- 嵌入模型：bge-m3
- 生成模型：deepseek-v4.1-flash-1017
- 评估模型：gpt-6.2-sol
- 生成温度：0.7
- Ragas 版本：0.4.4

## 总体评估

| 指标 | 平均分 |
| --- | ---: |
| Faithfulness | 0.951 |
| Answer Relevancy | 0.872 |
| Context Recall | 1.000 |
| Context Precision | 0.881 |
| Context F1 | 0.933 |

## 指标说明

- **Faithfulness**：模型回答中的陈述是否得到召回上下文支持。
- **Answer Relevancy**：模型回答是否切合问题。
- **Context Recall**：召回上下文是否覆盖参考答案所需信息。
- **Context Precision**：相关上下文在召回结果中的排序和占比表现。
- **Context F1**：Context Precision 与 Context Recall 的调和平均。

## 第 1 题

**问题**：用摘要索引做 RAG 时，检索命中的摘要会直接交给模型作答吗？按笔记里的流程说明怎么处理。

**参考答案**

先用摘要向量检索到相关摘要，再根据摘要回溯到原始文本块，将原始文本块作为上下文交给模型。

**模型答案**

不会。笔记中的流程是：

1. 让 LLM 为每个文档块生成 summary，并把 summary 作为 embedding 存入 summary database；
2. 检索时，通过 summary database 找到最相关的 summary；
3. 再根据 summary 回溯到原始文档；
4. 将原始文本块作为上下文发送给 LLM，以获取答案。

也就是说，摘要主要用于检索定位，最终交给模型作答的是回溯得到的原始文本块，而不是摘要本身。笔记还特别提示：摘要质量非常重要，需要包含高价值表格的关键信息；如果过于简单，会丢失关键信息。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.738 | 1.000 | 1.000 | 1.000 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。 Answer Relevancy 相对偏低，可结合回答检查是否偏题或过度展开。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 摘要索引：
>
> 在处理大量文档时，如何快速准确地找到所需信息是一个常见挑战。摘要索引可以用来处理半结构化数据，比如许多文档包含多种内容类型，包括文本和表格。这种半结构化数据对于传统 RAG 来说可能具有挑战性，文本拆分可能会分解表，从而损坏检索中的数据；嵌入表可能会给语义相似性搜索带来挑战。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-17.png]]
> 基本思路：
> - 让LLM为每个块生成summary，并作为embedding存到summary database中
> - 在检索时，通过summary database找到最相关的summary，再回溯到原始文档中去
> - 将原始文本块作为上下文发送给LLM以获取答案
> 使用场景：
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-18.png]]
> 注意：摘要质量非常重要，需要包含高价值表格关键信息，太过于简单，会丢失关键信息


#### 召回片段 2

> # RAG
> ## RAG-检索增强生成
>
> - 通过先检索相关的文档，用检索出来的信息对提示词增强，再使用大模型生成答案。
> - RAG工作流程
> ![[Drawing 2026-11-16 10.16.09.excalidraw|712]]
>   
> - Naive RAG -文档解析
> 文档解析：把文档中的内容准确提取出来
> ![[Drawing 2026-11-16 10.21.11.excalidraw|712]]
> 文档解析的两种实现方式
>
> 方式一：写代码调用开源库
> 01 编写代码 (Write code) ➔ 02 调用解析库 (Call parser) ➔ 03 自定义处理 (Custom logic) ➔ 04 输出结果 (Structured output)
> 工具：Unstructured、pdfplumber、PyMuPDF
> 优势：灵活可控、方便定制、易于系统集成
> 权衡：需要开发能力，存在维护成本
> 适合：有开发资源、需要深度定制


#### 召回片段 3

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> | context_precision 低 | 检索器返回大量无关文档、向量数据库索引策略有误、相关文档排名低等                                                                  | 检索器    |
> | faithfulness 低      | 生成模型未严格遵循上下文（如提示词未明确要求“基于提供的信息回答”）、上下文过长导致信息稀释等                                                   | 生成器    |
> | answer_relevancy 低  | 生成模型未准确理解问题意图（如问题复杂时未使用链式提示分解）、上下文与问题关联性弱等                                                        | 生成器    |


#### 召回片段 4

> # RAG
>
> 一、为什么需要RAG?
> 1、知识的缺失：私有领域的知识大模型是不知道的，需要外挂知识库提供
> 2、时效性：大模型训练的数据是过时的，不知道最近发生的时事
> 3、幻觉问题：
>
> 二、什么是RAG？
> RAG：检索、增强、生成
> 	检索：在大模型回答之前，针对于大模型不知道的内容，它需要检索知识库
> 	增强：对用户提出的问题（提示词）进行增强，附带知识库中与问题相关的文档
> 	生成：将用户提出的问题 + 与问题相关的文档交给大模型生成回答
>
> 三、RAG怎么用？
> 1、RAG的分类
> 检索知识库的方法不同，RAG分为以下几类：
> 	① 基于向量检索：Naive RAG（基本做法、标准做法）
> 	② 基于文本检索：wiki、联网检索
> 	③ 基于Skill：通过Skill进行检索（已经被淘汰了）
> 	④ 基于文档索引：PageIndex RAG
> 	⑤ 基于实体：GraphRAG
> 	……
> 	PS：所谓的 XXX RAG，只是检索方式不同而已


#### 召回片段 5

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> 很多业务场景，如技术文档问答或客服，倾向于优先保证信息不遗漏，因此 “高召回率 + 中等精确率” 常常是可接受甚至追求的目标
> - 生成器依赖高质量输入： Faithfulness 和 Answer Relevancy 的表现很大程度上取决于检索器提供的上下文。  
> - 如果上下文不完整（低 Context Recall），生成器可能因缺乏信息而无法给出完整或准确的答案（影响 Answer Relevancy），甚至可能被迫“猜测”（影响 Faithfulness）。  
> - 如果上下文充满噪声（低 Context Precision），生成器可能难以聚焦关键信息，导致答案冗余、偏题（影响 Answer Relevancy），或错误地依据了不相关信息（影响 Faithfulness）。


#### 召回片段 6

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> | 指标                  | 可能的问题场景                                                                                           | 核心问题指向 |
> | ------------------- | ------------------------------------------------------------------------------------------------- | ------ |
> | context_recall 低    | 检索器未覆盖关键文档（如知识库缺失）、嵌入模型语义匹配能力不足等                                                                  | 检索器    |


#### 召回片段 7

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 查询优化
> ###### Decomposition 问题分解
>
> 痛点分析：
> 如果用户的问题很复杂，大模型需要推理分解多个步骤才能完成，但是大模型不具备推理能力怎么办
> 解决办法：
> 可以用提示词工程中的CoT策略，把用户的问题拆成一个一个小问题来理解接下来可以使用并行与串行两个策略来执行子任务：
> 并行执行是将每个子任务抛出去获得一个答案，然后再让大模型把所有子任务的答案汇总起来。
> 串行执行是依次执行子任务，然后将前一个任务生成的答案作为后一个任务的提示词的一部分。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-26.png]]


#### 召回片段 8

> # RAG
> ## RAG-检索增强生成
>
> | 档位              | 方法    | 切分依据          | 是否需要模型       |
> | --------------- | ----- | ------------- | ------------ |
> | 规则档（RULE-BASED） | 定长切分  | 固定长度          | 否            |
> | 规则档（RULE-BASED） | 分隔符切分 | 指定分隔符         | 否            |
> | 规则档（RULE-BASED） | 递归切分  | 分隔符优先级 + 长度上限 | 否            |
> | 结构档（STRUCTURE）  | 结构切分  | 文档自身的层级结构     | 否（需解析器）      |
> | 语义档（SEMANTIC）   | 语义切分  | 相邻句向量的距离      | 是（embedding） |
> | 语义档（SEMANTIC）   | 模型切分  | LLM 判定的边界或改写  | 是（LLM）       |
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-13.png]]


#### 召回片段 9

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> score = _calculate_average_precision(verdict_list)  
> print(score)  # 输出结果
> ```
> 在 RAG 应用中使用 RAGAS 评估框架获取
> faithfulness（忠实度）、answer_relevancy（答案相关性）、context_recall（上下文召回率）、context_precision（上下文精度）四个指标后，
> 需结合业务场景优先级和指标间的关联性综合分析性能瓶颈，并通过系统性优化策略提升整体效果。
> 这四个指标之间是有协同关系的，RAG 的性能是检索器和生成器协同工作的结果，指标之间存在紧密的关联：
> - 检索器是生成器的基础： Context Recall 和 Context Precision 直接决定了输入给生成器的上下文质量。  
> - 理想状态： 高召回率 + 高精确率。检索器能找到所有相关信息，且只找到相关信息。  
> - 现实权衡： 在大规模数据集中，召回率和精确率往往难以兼得。提高召回率（找全）可能牺牲精确率（引入噪声），反之亦然。


---

## 第 2 题

**问题**：我把文档切得很碎，检索时又只取少量结果。为什么可能漏掉关键前提？如果用 LangChain 的 RecursiveCharacterTextSplitter，默认会按什么顺序尝试切分？

**参考答案**

小块携带的上下文较少，Top-K 又较小时，关键前提可能落在未召回的块中。默认递归切分依次尝试两个换行、一个换行、空格，最后按单个字符切分。

**模型答案**

切得太碎、检索时又只取少量结果，可能漏掉关键前提：资料指出，切分太小虽然检索相关度高、命中率高，但会丢失上下文；模型读取该 Chunk 时缺乏前后语义背景，容易产生幻觉或回答不完整。检索阶段需要更细、更精准的语义单元，而生成阶段需要更广、更完整的知识背景，二者存在矛盾。资料中的例子是：合同中“违约要赔偿30%”的前提是“非不可抗力情形下”，如果该前提未被召回，AI 生成的答案就是错的。

RecursiveCharacterTextSplitter 默认依次尝试 `\n\n`、`\n`、空格、单个字符进行切分：先尽量保留完整段落，太长时再逐级细分。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.889 | 1.000 | 0.917 | 0.957 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> RecursiveCharacterTextSplitter（递归切割器）：默认依次尝试 `\n\n`、`\n`、空格、单个字符：先尽量保留完整段落，太长时再逐级细分。普通文档和 RAG 切块通常更适合先用它；也可通过 `from_language` 使用适合 Python 等编程语言的分隔符。  在前面我们已经了解过，除了自然语言，它也支持对特定的编程语言(‘JavaScript’、‘cpp’、‘go’、‘java’ 、‘php’、‘python’等等)的代码进行切割。[RecursiveCharacterTextSplitter]( https://reference.langchain.com/python/langchain-text-splitters/character/RecursiveCharacterTextSplitter?utm_source=openai)
> MarkdownHeaderTextSplitter：可以根据指定的一组标题来切割一个Markdown 文档。
> ```
> from langchain_text_splitters import (


#### 召回片段 2

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> text = "第一段内容……\n\n第二段内容……"
>
> # 只按指定分隔符拆分、合并
> simple = CharacterTextSplitter(
>     separator="\n\n", chunk_size=100, chunk_overlap=20
> )
> print(simple.split_text(text))
>
> # 段落太长时继续按换行、空格、字符拆分，split_text切割字符串，返回字符串
> recursive = RecursiveCharacterTextSplitter(
>     chunk_size=100, chunk_overlap=20
> )
> print(recursive.split_text(text))
>
> # 切割 Python 代码
> code_splitter = RecursiveCharacterTextSplitter.from_language(
>     language=Language.PYTHON, chunk_size=100, chunk_overlap=20
> )


#### 召回片段 3

> # Loading文档加载组件
>
> - SentenceSplitter: (重点) 推荐的默认分割器之一。它会按句子来分割文本，同时尽量保持每个块的大小 (chunk_size) 和块之间的重叠 (chunk_overlap)。
>     - TokenTextSplitter: 基于 Token 数量进行硬分割，确保每个块的 token 数在指定范围内。
>     - CodeSplitter: 专门为代码文本设计，能根据不同编程语言的语法结构进行分块。
>     - LangchainNodeParser: 允许您封装和使用来自 Langchain 生态的任何文本分割器。


#### 召回片段 4

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 在 RAG 架构中，父子索引（通常称为父文档检索）旨在解决“检索粒度”与“生成粒度”之间的矛盾。
> 切分太小（Small Chunks）：
> 虽然检索相关度高（命中率高），但丢失了上下文。当模型（LLM）读取这个 Chunk 时，由于缺乏前后的语义背景，容易产生幻觉或回答不完整。
> 切分太大（Large Chunks）：
> 包含的上下文丰富，但向量化后的噪声过多。大文本块的向量表示往往比较模糊，导致检索阶段的相关性大幅下降。
>
> 检索与生成的矛盾：
> 检索阶段需要更细、更精准的语义单元；生成阶段需要更广、更完整的知识背景。
> 例：一个合同中“违约要赔偿30%”的条款，前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的。
> 例：一个合同中“违约要赔偿30%的条款”检索粒度和理解粒度的矛盾：
> 检索需要细粒度：越细越容易匹配用户问题中的关键词（精度）。
> 生成需要粗粒度：LLM推理需要完整上下文才能正确理解（完整性）。
> 传统RAG无法兼顾二者，陷入精度 vs 完整性的两难。
> 前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的


#### 召回片段 5

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 摘要索引：
>
> 在处理大量文档时，如何快速准确地找到所需信息是一个常见挑战。摘要索引可以用来处理半结构化数据，比如许多文档包含多种内容类型，包括文本和表格。这种半结构化数据对于传统 RAG 来说可能具有挑战性，文本拆分可能会分解表，从而损坏检索中的数据；嵌入表可能会给语义相似性搜索带来挑战。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-17.png]]
> 基本思路：
> - 让LLM为每个块生成summary，并作为embedding存到summary database中
> - 在检索时，通过summary database找到最相关的summary，再回溯到原始文档中去
> - 将原始文本块作为上下文发送给LLM以获取答案
> 使用场景：
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-18.png]]
> 注意：摘要质量非常重要，需要包含高价值表格关键信息，太过于简单，会丢失关键信息


#### 召回片段 6

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> vector_store = Chroma.from_documents(docs, embedding=embeddings)
> ```
> ![[Langchain-2.png]]
> 文档转换器-切割
> LangChain为此也提供了很多现成的分割器：
> CharacterTextSplitter（单一切割器）：   基于字符(默认为"\n\n")进行切割，并通过字符数量来测量文本块的大小。使用chunk_size属性可设置文本块的大小，使用chunk_overlap 属性设置文本块之间的最大重叠。


#### 召回片段 7

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 元数据索引
>
> 元数据索引-痛点分析
> 在企业复杂的知识密集型应用中，可能会面临几百个不同来源与类型的知识文档。如果只是简单地依赖传统的文本分割与top-k检索，就会产生精度不足、知识相互干扰等问题，从而导致效果不佳。想象一下，你想在一个医学文献数据库中查找关于“糖尿病”的资料，但数据库中也充斥着大量关于其他糖尿病并发症的信息。
>
> 一个重要的优化方法是在大文档集下“分层”过滤与检索。比如元数据索引
> 元数据是对文档的一种属性描述，假设我们使用一个存储了大量科技博客文章的向量数据库。每篇文章都关联了以下标签：
> topic: 人工智能, 区块链, 云计算, 大数据  
> author: 作者A, 作者B, 作者C  
> year: 2022, 2023, 2024
> 元数据-基本思路：
> 定义元数据标签，如果文档本身没有，可以利用大模型推理出输入问题的元数据
> 通过标签先对文档进行过滤
> 结合向量检索进一步定位到最相关的前 K 个知识块
>
> LangChain 中使用SelfQueryRetriever自查询检索器实现
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-22.png]]


#### 召回片段 8

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> N：参与融合的检索列表数量（例如BM25和向量检索，则N=2；multi−query生成了3个问题，则N=3 
> rank_i(d)：文档d在第i个检索系统从的排名（从1开始计数）
> k：平滑常数，通常设置为60
> 示例：![[AI应用开发学习/附件/图片/AI应用开发学习知识点-30.png]]
> 结论： 文档A 在两个系统中都排名很高（第2和第1），所以它成为了第1名。 文档D 在一个系统中是第1名，但在另一个系统中是第4名，综合后成为第2名。 文档B和文档C排名相对靠后。
> 上下文压缩和过滤
> 痛点分析 我们划分文档块的时候，通常不知道用户的查询，这意味着，与查询最相关的信息可能隐藏在一个包含大量不相关文本的文档中，这样输入给LLM，可能会导致更昂贵的LLM调用和较差的响应
> 基本思路： -使用给定查询的上下文来压缩它们，以便只返回相关信息，而不是立即按原样返回检索到的文档![[AI应用开发学习/附件/图片/AI应用开发学习知识点-31.png]]


#### 召回片段 9

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 父子索引-基本思路：
> 1. 文档被分割成一个层级化的块结构，随后用最小的叶子块进行索引
> 2. 在检索过程中检索出top-k个叶子块
> 3. 如果存在n个叶子块都指向同一个更大的父块，那么我们就用这个父块来替换这些子块，并将父块送入大模型用于生成答案。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-19.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-20.png]]
> 注意事项：
> - 文档有清晰的结构层次
> - 需要保持上下文的完整性
> - 用户查询通常针对具体细节
> - 信息碎片化可能造成误解
>
> 应用场景：
> 1. 技术文档检索（如API文档）      
> 2. 书籍内容检索
> 3. 代码库检索
>
> 父子索引技术：让RAG同时兼顾检索精度与上下文完整性的高阶策略


---

## 第 3 题

**问题**：多个命中的小块都属于同一节，但单看命中的片段容易漏掉前提。按笔记里的父子索引方案，检索时用哪一级块，生成时传什么给模型？

**参考答案**

用较小的叶子块建立索引并检索。多个命中叶子块指向同一父块时，可用这个父块替换它们，将更完整的父块上下文交给模型。

**模型答案**

按父子索引方案：

- **检索时用最小叶子块（子块）**：用叶子块建立索引，并检索出 top-k 个叶子块，以保证检索精度。
- **生成时传父块给模型**：如果有 n 个命中的叶子块都指向同一个更大的父块，就用该父块替换这些子块，并把父块送入大模型生成答案，以补足上下文和前提。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.764 | 1.000 | 0.833 | 0.909 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 父子索引-基本思路：
> 1. 文档被分割成一个层级化的块结构，随后用最小的叶子块进行索引
> 2. 在检索过程中检索出top-k个叶子块
> 3. 如果存在n个叶子块都指向同一个更大的父块，那么我们就用这个父块来替换这些子块，并将父块送入大模型用于生成答案。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-19.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-20.png]]
> 注意事项：
> - 文档有清晰的结构层次
> - 需要保持上下文的完整性
> - 用户查询通常针对具体细节
> - 信息碎片化可能造成误解
>
> 应用场景：
> 1. 技术文档检索（如API文档）      
> 2. 书籍内容检索
> 3. 代码库检索
>
> 父子索引技术：让RAG同时兼顾检索精度与上下文完整性的高阶策略


#### 召回片段 2

> # Transformer 架构笔记
> ## 9. 自回归生成为什么是一词一词进行？
>
> Decoder-only 模型学习的是：
>
> $$
> p(x_1,x_2,\ldots,x_T)=\prod_{t=1}^{T}p(x_t|x_{<t})
> $$
>
> 也就是说，完整序列的概率被拆成许多步“根据历史预测下一个 token”。推理时通常会：
>
> 1. 输入已有上下文。
> 2. 计算下一个 token 的概率。
> 3. 按贪心、采样或束搜索等策略选择 token。
> 4. 把新 token 接回上下文。
> 5. 重复，直到达到长度上限或生成 `<eos>`。
>
> 训练时可以并行计算整个序列的各个位置，但通过因果掩码保证每个位置只能使用过去信息；推理时则必须逐步生成。
>
> ---


#### 召回片段 3

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 在 RAG 架构中，父子索引（通常称为父文档检索）旨在解决“检索粒度”与“生成粒度”之间的矛盾。
> 切分太小（Small Chunks）：
> 虽然检索相关度高（命中率高），但丢失了上下文。当模型（LLM）读取这个 Chunk 时，由于缺乏前后的语义背景，容易产生幻觉或回答不完整。
> 切分太大（Large Chunks）：
> 包含的上下文丰富，但向量化后的噪声过多。大文本块的向量表示往往比较模糊，导致检索阶段的相关性大幅下降。
>
> 检索与生成的矛盾：
> 检索阶段需要更细、更精准的语义单元；生成阶段需要更广、更完整的知识背景。
> 例：一个合同中“违约要赔偿30%”的条款，前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的。
> 例：一个合同中“违约要赔偿30%的条款”检索粒度和理解粒度的矛盾：
> 检索需要细粒度：越细越容易匹配用户问题中的关键词（精度）。
> 生成需要粗粒度：LLM推理需要完整上下文才能正确理解（完整性）。
> 传统RAG无法兼顾二者，陷入精度 vs 完整性的两难。
> 前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的


#### 召回片段 4

> # Transformer 架构笔记
> ## 11. 最容易混淆的几点
>
> 1. **Attention 不等于模型全部。** Transformer 还包括嵌入、位置表示、残差、归一化、FFN 和输出层。
> 2. **Q、K、V 不是三组人工标签。** 它们由同一个输入经过不同的可学习线性变换得到。
> 3. **多头不是把序列分成几段。** 多头通常处理同一序列，但使用不同的投影子空间。
> 4. **因果掩码只限制信息可见性。** 它不改变 token 数量，也不直接删除未来 token。
> 5. **softmax 输出的是概率分布。** 最终生成哪个 token，还取决于解码策略。
> 6. **“注意力最高”不等同于严格因果解释。** 注意力权重可以帮助理解模型行为，但不能单独证明某个 token 的因果贡献。
> 7. **训练和推理不同。** 训练可借助并行和真实目标序列；推理必须根据已经生成的内容逐步继续。
>
> ---


#### 召回片段 5

> # LangGraph 高级概念和术语
> ## Subgraphs 子图
>
> 子图是作为另一个图中的节点使用的图。这不过是古老的封装概念 在LangGraph上的应用。
> 子图允许构建由多个自身为图的组件组成的复杂系统, 使用子图的一个常见用例是构建多智能体系统。但是请注意：有子图不一定是多智能体系统，多智能体系统也不一定就用了子图。
> ![[LangGraph-4.png|521]]
> 添加子图时，主要问题是父图和子图如何通信，即它们如何在图执行期间相互传递状态。有两种情况：
> 「a」父图和子图共享模式键。在这种情况下，可以添加一个包含编译后子图的节点
> 「b」父图和子图具有不同的模式。在这种情况下，必须添加一个节点函数来调用子图。
> ![[Subgraphs.py]]
> Subgraphs同样可以将控制流（边）和状态更新（节点）结合起来使用。例如，你可能想在同一个节点中同时执行状态更新并决定下一个要前往的节点。LangGraph 通过从节点函数返回一个 Command 对象来实现。


#### 召回片段 6

> # 2.数据连接（Data connection)
> ## 2.4 检索器
>
> message = """ 仅使用提供的上下文回答下面的问题：  
> {question}  
> 上下文：  
> {context}  
> """  
> prompt_template = ChatPromptTemplate.from_messages([('human',message)])  
> # 定义这个链的时候，还不知道问题是什么，  
> # 用RunnablePassthrough允许我们将用户的具体问题在实际使用过程中进行动态传入  
> chain = {"question":RunnablePassthrough(),"context":retriever} | prompt_template | client  
>   
> #用大模型生成答案  
> resp = chain.invoke("晋升")  
> print(resp.content)
> ```


#### 召回片段 7

> # Indexing索引组件
>
> 另外，在Llamalndex中，实际上提供了非常多的Indexing组件，可以用来检索不同的数据。
> 具体参考官网:https://docs.lamaindex.ai/en/stable/module_guides/indexing/modules/
> ```
> # 嵌入模型  
> embed_model = LangchainEmbedding(  
>     DashScopeEmbeddings(  
>         model="text-embedding-v1",  
>         dashscope_api_key=os.getenv("DASHSCOPE_API_KEY"),  
>     )  
> )  
>   
> documents = SimpleDirectoryReader("../resource").load_data()  
> node_parser = SentenceSplitter(chunk_size=128, chunk_overlap=10)  
> nodes = node_parser.get_nodes_from_documents(documents)


#### 召回片段 8

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.2 输出解析器
> ### 1.2.4 自定义解释器
>
> | 运算符（Python 的 __or__ 魔术方法）被重载了，它创建了一个 RunnableSequence 对象，内部按顺序保存了这三个组件。


#### 召回片段 9

> # Transformer 架构笔记
> ## 10. 用“国王他有个女儿”串起完整流程
>
> ```text
> 文本
>   ↓
> Token 化：国王 | 他 | 有个 | 女儿
>   ↓
> 词嵌入 + 位置编码：得到 X ∈ R^(4×512)
>   ↓
> Q/K/V 投影
>   ↓
> 多头自注意力：计算 token 之间的关系
>   ↓
> 残差连接 + LayerNorm
>   ↓
> FFN：逐 token 做非线性特征变换
>   ↓
> 重复多个 Transformer block
>   ↓
> 线性层 + softmax
>   ↓
> 预测下一个 token，并循环生成
> ```
>
> 例如，“女儿”的表示可能会更关注“国王”，从而形成与人物关系相关的上下文表示。注意力权重不是固定的词典规则，而是模型根据输入和已学习参数动态计算的结果。
>
> ---


---

## 第 4 题

**问题**：全文检索和向量检索主要有什么区别？

**参考答案**

全文检索主要依靠词或短语匹配及统计特征，匹配过程较易解释；向量检索通过向量相似度匹配语义，能够匹配措辞不同但含义相近的内容。

**模型答案**

全文检索与向量检索的主要区别如下：

1. **匹配层次不同**
   - 全文检索：停留在词级或短语级匹配，依赖显式关键词的精确或模糊匹配。
   - 向量检索：基于语义级理解，能捕捉文本的深层语义关联，如同义词、上下文歧义、逻辑推理。

2. **语义理解能力不同**
   - 全文检索：无法理解语义的深层关联。例如查询“计算机”和“电脑”会被视为不同查询词，除非显式配置同义词库。
   - 向量检索：无需显式配置规则即可进行语义相似判断。例如“如何修复笔记本故障”和“电脑主板维修指南”会因语义相似被判定为高相关。

3. **技术基础与得分计算不同**
   - 全文检索：基于关键词的统计特征，如词频、逆文档频率、位置权重等，通过BM25、TF-IDF等算法计算匹配度，得分计算过程透明。
   - 向量检索：基于语义向量的空间距离计算相似度；向量是语义的黑盒表征，相似度计算结果难以直观解释。

4. **侧重点不同**
   - 全文检索：基于关键词的统计匹配，侧重精确性和可解释性。
   - 向量检索：基于语义向量的空间距离，侧重语义理解和泛化能力。

资料还指出，实际应用中两者常结合使用，形成“传统检索（关键词-精确匹配）+ 语义检索（向量-模糊匹配）”的混合架构，以兼顾效率、准确性和语义理解能力。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.959 | 1.000 | 0.732 | 0.845 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

>
>
> *向量检索*：[[向量检索算法]]
>
> 区别
> 全文检索：
>     停留在词级或短语级匹配，依赖显式关键词的精确或模糊匹配（如通配符、模糊查询），无法理解语义的深层关联。例如，查询 “计算机” 和 “电脑” 会被视为不同查询词，除非显式配置同义词库。基于关键词的统计特征（词频、逆文档频率、位置权重等），通过数学公式计算匹配度，如BM25、TF-IDF等算法，得分计算过程透明。
> 基于词向量的相似度检索：
>     基于语义级理解，能捕捉文本的深层语义关联（如同义词、上下文歧义、逻辑推理）。例如，查询 “如何修复笔记本故障” 和文档 “电脑主板维修指南” 会因语义相似被判定为高相关，无需显式配置规则。向量是语义的黑盒表征，相似度计算结果难以直观解释.
>
> 全文检索基于关键词的统计匹配，侧重精确性和可解释性；大模型相似度基于语义向量的空间距离，侧重语义理解和泛化能力。
> 在实际应用中，两者/三者常结合使用，形成 “传统检索（关键词-精确匹配）+ 语义检索（向量-模糊匹配）” 的混合架构，以兼顾效率、准确性和语义理解能力


#### 召回片段 2

>
>
> 关键字检索、全文检索和大模型中基于向量的相似度检索是信息检索领域中常用的三种技术
> *关键字检索*（简单的关键字匹配，如部分数据库的关键词搜索，检索速度快）：
> 通过在文本中查找特定的关键字来进行检索。它事先会对文本数据建立关键字索引，检索时，根据用户输入的关键字，直接在索引中查找匹配的记录，从而快速定位到包含该关键字的文本内容。
> *全文检索*（搜索更全面，更准确）：
> 对文本中的所有词汇进行索引，能够对文本内容进行全面的搜索。检索时，会对用户输入的查询语句进行分词等处理，然后在整个文本中查找与每个分词都匹配的文档。
>
> *向量检索*：[[向量检索算法]]


#### 召回片段 3

> # 向量搜索的背景与意义
>
> - 检索增强生成(RAG)：为大语言模型（LLM）从庞大的数据库中检索最相关的内容，以生成更准确的回答
> - 推荐系统（Recommendation Systems)：根据用户的向量画像，在海量商品或内容库中找到最相似的推荐项
> - 图像视频检索(lmage/Video Search）：实现“以图搜图”，根据图像的视觉特征向量找到相似的图片。


#### 召回片段 4

> # RAG
> ## RAG-检索增强生成
>
> | 关系型数据库（MySQL/PostgreSQL） | Chroma 向量库 |
> | --- | --- |
> | 数据库（Database） | 持久化目录 `PERSIST_DIR`（如 `chroma_db`） |
> | 表（Table） | 集合（Collection，如 `collection_name`） |
> | 行（Row） | 一条向量记录（embedding + document） |
> | 列 / 字段 | metadata 中的键值、向量维度 |
> | 主键 | `id` |
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-5.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-1.png]]
>
> 当向量检索效果不佳时，采用混合检索：[[混合检索]]


#### 召回片段 5

>
>
> ![[混合检索-1.png|420]]
> 为什么要用混合检索？
> 任何一种检索方式都有一定优点和缺点（局限性），当我们在构建VectorRAG(Naive RAG)时，如果发现向量检索的结果不理想的情况下，则可以考虑混合检索的方式来提升检索的效果。
> 目前来说，向量检索以外比较好的方案就是全文检索，代表就是BM25.
>
> 混合检索检索相似文件方法：


#### 召回片段 6

> # 2.数据连接（Data connection)
> ## 2.4 检索器
>
> ```
> #按相似度的分数进行排序，分数值越小，越相似（其实是L2距离）  
> #从向量数据库检索，使用chroma原始API查询   bind(k=1)表示返回相似度最高的第一个 top-K# print(vector_store.similarity_search_with_score("晋升"))  
> #  
> # exit()  
>   
> # 检索器对象：检索文档，可以根据需要对检索后的结果做各种处理  
> # VectorStoreRetriever 中allowed_search_types 参数设置检索方式：  
> # "similarity", 默认，向量相似度检索  
> # "similarity_score_threshold", 向量相似度阈值检索  
> # "mmr"  max margin relevance :一种平衡相关性和多样性的检索方式  
> # 每一组中只会选择一个结果，同组的结果丢弃掉  topk=4# 人工智能应用场景？    排1-2-5的全部是医疗相关的应用 6-8 金融相关  法律  
> # 步骤：  
> # 1.从知识库检索出一个候选文档集合


#### 召回片段 7

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### 检索优化-混合检索
>
> 检索阶段的目标是确定最相关的上下文。通常，检索基于向量搜索，它计算查询与索引数据之间的语义相似性。因此，大多数检索优化技术都围绕嵌入模型展开，比如微调嵌入模型，将嵌入模型定制为特定领域的上下文，特别是对于术语不断演化或罕见的领域。 还有其他检索技术，例如混合搜索，通常是指将向量搜索与基于关键字的搜索相结合的概念。
>
> 混合检索的核心价值：取长补短，动态适配
> 本质是根据数据特性、查询需求和场景约束，动态组合多种检索技术：
> - 向量检索：擅长捕捉语义相似性，但可能受限于向量空间的表示能力；
> - 关键词/全文检索：适合精确匹配，但对自然语言表达不友好；
> - SQL检索：利用数据库，却难以应对非结构化文本。
>
> 适用场景
> - 异构数据场景：处理多类型、多格式数据
> - 复杂查询场景：兼顾精确匹配与语义理解
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-27.png]]


#### 召回片段 8

> # Indexing索引组件
>
> 1. 索引 (Indexing) 
>   一种数据结构，它组织你的 Node，以便能够被 LLM 高效地查询。
>   VectorStoreIndex:最常用、最强大的索引类型。
> 2. Vector Embeddings (向量嵌入):
>   - 核心思想： 将文本的“语义”或“意义”转换成一串数字（向量）。
>   - 工作原理： LlamaIndex 调用一个嵌入模型（如 OpenAI 的 text-embedding-ada-002）将每个 Node 的文
> 本转换成一个向量。当用户提问时。通过问题的向量计算向量间的距离，就能找到与问题“语义           最相关”的文本块。


#### 召回片段 9

>
>
> *重排*：存在某种检索的效果明显优于另外一种检索。
> 原因：假设：bm25效果明显优于向量检索，归一化之后，bm25检索的最后几名始终是排名不会有向量检索的前几名分数高。
> 过程：
> 获取A查询的前N名
> 获取B查询的前M名。
> 然后通过重排模型对N+M的结果进行重排序计算（交叉编码等算法）得到最终的top-K。
>
> 混合检索的目标是提升检索效率，会牺牲性能。
>
> 实现代码演示：[[hybrid_search.py]]


---

## 第 5 题

**问题**：BM25 和向量相似度的分数不在一个尺度上。为什么直接加权可能有问题？如果两路分数难以校准，RRF 依据什么融合结果？

**参考答案**

两路分数的取值范围和分布可能不同，直接加权相加可能让一路占主导。RRF（倒数排名融合）依据各路结果中的名次合并结果。

**模型答案**

直接加权可能有问题，是因为 BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导，从而影响融合后的综合排名。加权融合前，应分别对两路分数做归一化，以减小尺度差异；例如使用 Min-Max 归一化。

如果两路原始分数难以校准，可以考虑 RRF（倒数排名融合）。RRF 按排名而不是原始分数来合并结果。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 0.875 | 0.882 | 1.000 | 1.000 | 1.000 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。 Faithfulness 未满分，回答中的部分内容没有充分得到上下文支持。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

>
>
> 混合检索检索相似文件方法：
>
> *加权*：建立在两种搜索的结果都具备一定的可信度的基础上，且两种搜索的差异没有想象中大。
> 归一化处理：
> BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导。加权融合前，可以分别对两路分数做归一化，以减小尺度差异。
> 例如使用 Min-Max 归一化：
> `norm(s) = (s - min(s)) / (max(s) - min(s))`
> 对同一路分数做单调归一化，通常不会改变它内部的排序；但归一化后的两路分数相加后，综合排名可能改变。
> 设 `α` 为 BM25 权重，`α ∈ [0, 1]`：
> `score(d) = α × bm25_score_norm(d) + (1 - α) × vector_score_norm(d)`
> `α` 越大，BM25 的影响越大。权重没有通用的固定默认值，应在验证集上调参，并根据目标选择 Recall@k、MRR 或 nDCG@k 等指标评估。
> 如果两路原始分数难以校准，也可以考虑 RRF（倒数排名融合），按排名而不是原始分数合并结果。


#### 召回片段 2

>
>
> *重排*：存在某种检索的效果明显优于另外一种检索。
> 原因：假设：bm25效果明显优于向量检索，归一化之后，bm25检索的最后几名始终是排名不会有向量检索的前几名分数高。
> 过程：
> 获取A查询的前N名
> 获取B查询的前M名。
> 然后通过重排模型对N+M的结果进行重排序计算（交叉编码等算法）得到最终的top-K。
>
> 混合检索的目标是提升检索效率，会牺牲性能。
>
> 实现代码演示：[[hybrid_search.py]]


#### 召回片段 3

>
>
> ![[混合检索-1.png|420]]
> 为什么要用混合检索？
> 任何一种检索方式都有一定优点和缺点（局限性），当我们在构建VectorRAG(Naive RAG)时，如果发现向量检索的结果不理想的情况下，则可以考虑混合检索的方式来提升检索的效果。
> 目前来说，向量检索以外比较好的方案就是全文检索，代表就是BM25.
>
> 混合检索检索相似文件方法：


#### 召回片段 4

>
>
> *向量检索*：[[向量检索算法]]
>
> 区别
> 全文检索：
>     停留在词级或短语级匹配，依赖显式关键词的精确或模糊匹配（如通配符、模糊查询），无法理解语义的深层关联。例如，查询 “计算机” 和 “电脑” 会被视为不同查询词，除非显式配置同义词库。基于关键词的统计特征（词频、逆文档频率、位置权重等），通过数学公式计算匹配度，如BM25、TF-IDF等算法，得分计算过程透明。
> 基于词向量的相似度检索：
>     基于语义级理解，能捕捉文本的深层语义关联（如同义词、上下文歧义、逻辑推理）。例如，查询 “如何修复笔记本故障” 和文档 “电脑主板维修指南” 会因语义相似被判定为高相关，无需显式配置规则。向量是语义的黑盒表征，相似度计算结果难以直观解释.
>
> 全文检索基于关键词的统计匹配，侧重精确性和可解释性；大模型相似度基于语义向量的空间距离，侧重语义理解和泛化能力。
> 在实际应用中，两者/三者常结合使用，形成 “传统检索（关键词-精确匹配）+ 语义检索（向量-模糊匹配）” 的混合架构，以兼顾效率、准确性和语义理解能力


#### 召回片段 5

> # RAG
> ## RAG-检索增强生成
>
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-6.png]]
>
> 向量数据库，入门使用chroma，大项目使用milvus，相似度计算方法主要采用余弦距离，l2欧氏距离
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-7.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-3.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-4.png]]


#### 召回片段 6

> # 2.数据连接（Data connection)
> ## 2.4 检索器
>
> ```
> #按相似度的分数进行排序，分数值越小，越相似（其实是L2距离）  
> #从向量数据库检索，使用chroma原始API查询   bind(k=1)表示返回相似度最高的第一个 top-K# print(vector_store.similarity_search_with_score("晋升"))  
> #  
> # exit()  
>   
> # 检索器对象：检索文档，可以根据需要对检索后的结果做各种处理  
> # VectorStoreRetriever 中allowed_search_types 参数设置检索方式：  
> # "similarity", 默认，向量相似度检索  
> # "similarity_score_threshold", 向量相似度阈值检索  
> # "mmr"  max margin relevance :一种平衡相关性和多样性的检索方式  
> # 每一组中只会选择一个结果，同组的结果丢弃掉  topk=4# 人工智能应用场景？    排1-2-5的全部是医疗相关的应用 6-8 金融相关  法律  
> # 步骤：  
> # 1.从知识库检索出一个候选文档集合


#### 召回片段 7

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### RAG商业化痛点分析
>
> 7.Incorrect Specificity：具体性也会失衡
> 核心痛点：信息粒度与用户预期的错位
> 大模型回答的详细程度若与用户预期不匹配，会出现两种极端：要么是毫无信息量的笼统答案，要么是堆砌细节的冗余回答，本质上是模型未能精准捕捉用户所需的信息粒度。
> 本质：幻觉延伸，属于高级幻觉问题，核心是模型无法精准判断用户所需的信息颗粒度
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-16.png]]


#### 召回片段 8

> # Transformer 架构笔记
> ## 11. 最容易混淆的几点
>
> 1. **Attention 不等于模型全部。** Transformer 还包括嵌入、位置表示、残差、归一化、FFN 和输出层。
> 2. **Q、K、V 不是三组人工标签。** 它们由同一个输入经过不同的可学习线性变换得到。
> 3. **多头不是把序列分成几段。** 多头通常处理同一序列，但使用不同的投影子空间。
> 4. **因果掩码只限制信息可见性。** 它不改变 token 数量，也不直接删除未来 token。
> 5. **softmax 输出的是概率分布。** 最终生成哪个 token，还取决于解码策略。
> 6. **“注意力最高”不等同于严格因果解释。** 注意力权重可以帮助理解模型行为，但不能单独证明某个 token 的因果贡献。
> 7. **训练和推理不同。** 训练可借助并行和真实目标序列；推理必须根据已经生成的内容逐步继续。
>
> ---


#### 召回片段 9

> # 2.数据连接（Data connection)
> ## 2.4 检索器
>
> # 2.从候选集中迭代的选择文档，选择一个后，计算边际相关性分数（文档本身与原始查询相似性，与已经选择的结果的相似度高则排除--惩罚冗余，鼓励多样性）  
> # 应用场景：1.摘要任务  2.问答系统  3.推荐系统  
> # 默认top-k=4  
> retriever = vector_store.as_retriever()  
> # retriever = vector_store.as_retriever(  
> #     search_type="similarity_score_threshold",  
> #     search_kwargs={  
> #         "score_threshold": 0.3,  
> #     }  
> # )  
> #  
> # result = retriever.invoke("晋升")


---

## 第 6 题

**问题**：HNSW 查询时把 efSearch 调大，召回和查询延迟通常会怎么变？

**参考答案**

调大 efSearch 会扩大搜索时的候选范围，通常能提高召回率，也会增加查询延迟。

**模型答案**

根据检索资料，HNSW 的 efSearch 是搜索期间维护的动态候选列表大小，也是最重要的查询时参数。调大 efSearch 后：

- **召回率**：通常会显著提高。因为较高的 efSearch 会探索更广泛的路径，搜索精度（召回率）随之提高。
- **查询延迟**：通常会增加。因为要探索更广泛的路径，候选队列更大，查询耗时上升。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.963 | 1.000 | 1.000 | 1.000 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### HNSW（Hierarchical Navigable Small World Graph）: 分层导航小世界
>
> *类比*: 修道路时，考察更多的备选路线方案。
> 	
> 3.  efSearch（搜索时候选队列大小） 
> 	*作用:* 在搜索期间，维护的动态候选列表大小。这是最重要的查询时参数。
> 	*影响*: 较高的 efSearch 值会探素更广泛的路径，显著提高搜索精度(召回率)，但也会增加查询延迟。
> 	*类比*: 导航时，同时考虑更多的备选路径而不是只走最短的那条。


#### 召回片段 2

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### HNSW（Hierarchical Navigable Small World Graph）: 分层导航小世界
>
> HNSW的核心思想
> HNSW(Hierarchical Navigable Small World)是一种基于图的ANN算法。它借鉴了“小世界网络”和“跳表”的思想。
> 小世界特性: 图中大部分节点不直接相连，但任何两个节点之间都可以通过很少的几步 (“六度分隔”理论) 到达。
> 层次化结构: 构建多层图。高层图节点稀疏，边连接距离远(比如: “高速公路”); 底层图节点密集，边连接距离近(比如：“本地街道”)
> ![[向量检索算法-5.png]]
> ![[向量检索算法-6.png]]
> 三大核心超参数:
> 1. M（最大连接数）:
> 	*作用*: 控制图中每个节点的邻居数量(出度)
> 	*影响*: 较高的 M 值会创建一个更稠密的图通常能提高搜索质量(召回率)，但会显著增加内存使用和索引构建时间。
> 	*类比*: 增加城市中每条街道的交叉路口数量。
> 	
> 2. efConstruction（构建时候选队列大小）
> 	*作用*: 在构建索引期间，为每个新节点寻找邻居时维护的候选列表大小。
> 	*影响*: 较高的 efConstruction 值可以构建出更高质量的图，有利于最终的搜索精度，但会大幅增加索引构建时间。


#### 召回片段 3

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### IVF与HNSW的区别
>
> ![[向量检索算法-7.png]]
> [[IndexFlatL2_IVF_HNSW.py]]


#### 召回片段 4

> # 向量数据库常用算法：
>
> *暴力搜索(最近邻KNN:K-NearestNeighbor)*
> ![[向量检索算法-1.png|332]]
> 最近邻算法(KNW)通过计算查询点与数据库中每一个点的距离，找出最近的k个邻居。虽然结果精确，但在大规模数据集上速度极慢，不适用于实时应用。
> *近似最近邻 (ANN：Approximate Nearest Neighbor）*
> IVF（倒排文件索引）                                                    HNSW（分层导航小世界）
> ![[向量检索算法-2.png|336]]![[向量检索算法-3.png|253]]
> 近似最近邻算法(ANN)在速度和精度之间做了权衡，不保证找到绝对最近的邻居，但能在极短的时间内找到非常接近的结果。在RAG检索等场景下，这种速度上的提升远比微小的准确性损失更重要。


#### 召回片段 5

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> 对于由问题检索得到的一系列上下文，后检索策略关注如何优化它们与查询问题的集成。 这一过程主要包括重新排序和压缩上下文。重新排列检索到的信息，将最相关的内容予以定位标记，这种策略已经在LlamaIndex2、LangChain等框架中得以实施。
> 有时直接将所有相关文档输入到大型语言模型（LLMs）可能导致信息过载，为了缓解这一点，后检索工作集中选择必要的信息，强调关键部分，并限制了了相应的上下文长度。


#### 召回片段 6

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 查询优化
> ###### Multi-Query 多查询召回
>
> Multi-Query多查询召回-痛点分析
> 当用户没有正确书写查询语句，或者LLM不能够正确理解用户查询语句的含义时，此时LLM生成的答案可能就不够完整和全面。
> 解决办法：
> 当用户输入查询语句(自然语言)时，我们让大模型(LLM)基于用户的问题再生成多个查询语句，这些生成的查询语句是对用户查询语句的补充，它们是从不同的视角来补充用户的查询语句，然后每条查询语句都会从向量数据库中检索到一批相关文档，最后所有的相关文档都会被喂给LLM，这样LLM就会生成比较完整和全面的答案。这样就可以避免因为查询语句的差异而导致结果不正确
> Multi-Query多查询召回-基本思路:
> 利用 LLM 生成 N 个与原始查询相关的问题
> 将所有问题（加上原始查询）发送给检索系统。
> 通过这种方法，可以从向量库中检索到更多文档。
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-25.png]]


#### 召回片段 7

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> 很多业务场景，如技术文档问答或客服，倾向于优先保证信息不遗漏，因此 “高召回率 + 中等精确率” 常常是可接受甚至追求的目标
> - 生成器依赖高质量输入： Faithfulness 和 Answer Relevancy 的表现很大程度上取决于检索器提供的上下文。  
> - 如果上下文不完整（低 Context Recall），生成器可能因缺乏信息而无法给出完整或准确的答案（影响 Answer Relevancy），甚至可能被迫“猜测”（影响 Faithfulness）。  
> - 如果上下文充满噪声（低 Context Precision），生成器可能难以聚焦关键信息，导致答案冗余、偏题（影响 Answer Relevancy），或错误地依据了不相关信息（影响 Faithfulness）。


#### 召回片段 8

>
>
> 混合检索检索相似文件方法：
>
> *加权*：建立在两种搜索的结果都具备一定的可信度的基础上，且两种搜索的差异没有想象中大。
> 归一化处理：
> BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导。加权融合前，可以分别对两路分数做归一化，以减小尺度差异。
> 例如使用 Min-Max 归一化：
> `norm(s) = (s - min(s)) / (max(s) - min(s))`
> 对同一路分数做单调归一化，通常不会改变它内部的排序；但归一化后的两路分数相加后，综合排名可能改变。
> 设 `α` 为 BM25 权重，`α ∈ [0, 1]`：
> `score(d) = α × bm25_score_norm(d) + (1 - α) × vector_score_norm(d)`
> `α` 越大，BM25 的影响越大。权重没有通用的固定默认值，应在验证集上调参，并根据目标选择 Recall@k、MRR 或 nDCG@k 等指标评估。
> 如果两路原始分数难以校准，也可以考虑 RRF（倒数排名融合），按排名而不是原始分数合并结果。


#### 召回片段 9

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 在 RAG 架构中，父子索引（通常称为父文档检索）旨在解决“检索粒度”与“生成粒度”之间的矛盾。
> 切分太小（Small Chunks）：
> 虽然检索相关度高（命中率高），但丢失了上下文。当模型（LLM）读取这个 Chunk 时，由于缺乏前后的语义背景，容易产生幻觉或回答不完整。
> 切分太大（Large Chunks）：
> 包含的上下文丰富，但向量化后的噪声过多。大文本块的向量表示往往比较模糊，导致检索阶段的相关性大幅下降。
>
> 检索与生成的矛盾：
> 检索阶段需要更细、更精准的语义单元；生成阶段需要更广、更完整的知识背景。
> 例：一个合同中“违约要赔偿30%”的条款，前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的。
> 例：一个合同中“违约要赔偿30%的条款”检索粒度和理解粒度的矛盾：
> 检索需要细粒度：越细越容易匹配用户问题中的关键词（精度）。
> 生成需要粗粒度：LLM推理需要完整上下文才能正确理解（完整性）。
> 传统RAG无法兼顾二者，陷入精度 vs 完整性的两难。
> 前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的


---

## 第 7 题

**问题**：LlamaIndex 的索引已用笔记中的默认本地存储方式持久化。程序重启后，如何从磁盘加载这个索引？

**参考答案**

先用 StorageContext.from_defaults(persist_dir=存储目录) 恢复存储上下文，再将它传给 load_index_from_storage，并传入嵌入模型。

**模型答案**

程序重启后，使用之前持久化的同一目录 `PERSIST_DIR`，通过 `StorageContext.from_defaults(persist_dir=...)` 创建存储上下文，再用 `load_index_from_storage(...)` 加载索引：

```python
storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)
index = load_index_from_storage(storage_context, embed_model=embed_model)
```

其中 `PERSIST_DIR` 是之前调用 `index.storage_context.persist(persist_dir=PERSIST_DIR)` 时使用的目录，例如 `"./storage"`。

加载后即可继续使用：

```python
query_engine = index.as_query_engine(llm=dashscope_llm)
response = query_engine.query("LlamaIndex是什么？")
print(response)
```

资料中也说明：当存储目录已存在时，应“直接加载”已有索引；从磁盘加载之前通过 `persist()` 保存的默认存储时，可使用 `StorageContext.from_defaults(persist_dir="目录")`。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.880 | 1.000 | 0.722 | 0.839 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # Storing数据存储组件
>
> storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)  
>     # 指定嵌入模型  
>     index = load_index_from_storage(storage_context, embed_model=embed_model)  
>   
> # 无论哪种方式，现在 index 都已准备好  
> query_engine = index.as_query_engine(llm=dashscope_llm)  
> response = query_engine.query("LlamaIndex是什么？")  
> print(response)


#### 召回片段 2

> # Storing数据存储组件
>
> storage_context = StorageContext.from_defaults(vector_store=vector_store)  
>   
> # 5. 构建索引，数据会自动存入 ChromaDB# LlamaIndex 在生成向量嵌入后，会自动将这些向量和相关的文本数据通过 vector_store 适配器存入 ChromaDB 中。  
> index = VectorStoreIndex.from_documents(  
>     documents, storage_context=storage_context, embed_model=embed_model  
> )  
>   
> # --- 从已有的 ChromaDB 数据加载索引 (演示如何复用) ---  
> # 如果您下次运行程序，并且 ChromaDB 中已经有了数据，您可以这样做来加载索引：  
> # 首先，像上面一样重新初始化 db, chroma_collection, 和 vector_store# 然后，可以直接从 vector_store 构建 VectorStoreIndex，它会自动从 ChromaDB 中拉取数据


#### 召回片段 3

> # Storing数据存储组件
>
> ```
> #  本地磁盘持久化  
> PERSIST_DIR = "./storage"  
>   
> if not os.path.exists(PERSIST_DIR):  
>     # 如果存储目录不存在，则加载数据并创建索引  
>     print("创建新索引并持久化...")  
>     documents = SimpleDirectoryReader(input_dir="../resource", required_exts=[".txt"]).load_data()  
>     index = VectorStoreIndex.from_documents(documents,embed_model=embed_model)  
>     # 持久化到磁盘  
>     index.storage_context.persist(persist_dir=PERSIST_DIR)  
> else:  
>     # 如果存储目录已存在，则直接加载  
>     print("从磁盘加载已有索引...")


#### 召回片段 4

> # Storing数据存储组件
>
> # loaded_index = VectorStoreIndex.from_vector_store(vector_store)  
>   
> query_engine = index.as_query_engine(llm=dashscope_llm)  
> response = query_engine.query("LlamaIndex是什么？")  
> print(response)


#### 召回片段 5

>
>
> LlamaIndex是一个用于LLM应用程序的数据框架，用于注入，结构化，并访问私有或者特定领域数据
> LLamaIndex官网参考:https://www.llamaindex.ai/
> 官方文档:https://docs.llamaindex.ai/en/stable/
> LlamaIndex采用组件化方式，将大语言模型、向量数据库、索引、数据源等组件进行组合，实现大模型与数据源的交互。
> ![[AI应用开发学习/附件/图片/LLamalndex框架-1.png]]


#### 召回片段 6

> # Storing数据存储组件
>
> llamalndex提供了配置和管理存储器的核心对象：StorageContext (存储上下文)
> 可以把它看作是以上存储组件的“容器”或“管理器”。
> 创建方式：
>     - StorageContext.from_defaults(): 这是最常用的创建方式。您可以不带任何参数调用它，此时它会使用所有存储组件的默认内存实现 (SimpleDocumentStore, SimpleIndexStore, SimpleVectorStore)。
>     - 您也可以在 from_defaults() 中传入您自己实例化的特定存储对象来覆盖默认值，例如：StorageContext.from_defaults(vector_store=my_chroma_vector_store,docstore=my_mongo_doc_store)。
>     - 当您需要从磁盘加载之前通过 persist() 保存的默认存储时，可以使用StorageContext.from_defaults(persist_dir="目录")。


#### 召回片段 7

> # Loading文档加载组件
>
> Llamalndex处理本地数据最基本的方式就是把本地文档加载成Document，再把文档内容拆分成Node。这些Node就是Llamalindex处理本地数据的基本单位。
>
> Document 对象主要包含以下一些重要的属性：
>   - text: 这个属性存储了文档的主要文本内容。
>   - metadata: 字典类型，你可以用它来存储关于这个文档的任意附加信息。
>   - relationships: 字典类型，用来描述这个 Document 与其他 Document 或 Node 之间的关系。
>   - doc_id: 这是每个 Document 的唯一标识符。


#### 召回片段 8

> # Loading文档加载组件
>
> ```
> from llama_index.core import SimpleDirectoryReader  
> # 加载目录中的文件。SimpleDirectoryReader能够处理非常多常见的文档，包括docx、md、pdf、pptx等多种文档内容。  
> reader = SimpleDirectoryReader(input_dir="../resource", required_exts=[".txt"])  
> documents =reader.load_data()  
> print(documents)  
> print(len(documents))
> ```


#### 召回片段 9

> # Indexing索引组件
>
> # 使用默认的 Embedding Model 生成嵌入,默认是使用openAI相关模型。  
> # show_progress=True 会显示一个进度条，对于大数据量处理时很有用。  
> # 方式一：可以直接从 documents 创建,需要指定嵌入模型  
> # index = VectorStoreIndex.from_documents(documents,embed_model=embed_model, show_progress=True)  
>   
> # 方式二：从 nodes 创建,需要指定嵌入模型  
> index = VectorStoreIndex(nodes,embed_model=embed_model, show_progress=True)
> ```


---

## 第 8 题

**问题**：LangChain 的 PromptTemplate 和 ChatPromptTemplate 分别适合什么用途？

**参考答案**

PromptTemplate 用于构建含变量占位符的字符串提示词；ChatPromptTemplate 用于组合不同角色的消息模板，并将其传给聊天模型。

**模型答案**

根据检索资料：

- **PromptTemplate**：是提示词模板，通过 `{{ 关键字 }}` 占位符和 `.format()` 动态生成提示词。资料中的示例用于翻译、一句话介绍主题等较简单的提示场景；单轮任务（如问答、摘要）资料推荐使用语法简单的 `LangchainPromptTemplate`。
- **ChatPromptTemplate**：用于组合各种角色的消息模板，并传入聊天模型。资料明确它适合**多轮对话（如聊天机器人）**，支持角色区分和上下文管理。

因此，可概括为：**PromptTemplate 适合简单、单轮的提示词生成；ChatPromptTemplate 适合需要角色区分和多轮上下文管理的聊天场景。**

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 0.833 | 0.911 | 1.000 | 0.895 | 0.945 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。 Faithfulness 未满分，回答中的部分内容没有充分得到上下文支持。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # Prompt组件
>
> 提示词模板PromptTemplate
> 在提示词模板中，通过{{ 关键字 }} 作为占位符，模板对象.format()进行赋值，从而动态生成提示词，常用的模板：
> 1.ChatPromptTemplate 
> 2.LangchainPromptTemplate
> 3.RichPromptTemplate
> 优势：
>   1.清晰易懂的提示    2. 增强可重用性   3. 维护成本更低
>   
> ·单轮任务（如问答、摘要）：
> 	 使用LangchainPromptTemplate，语法简单，与LangChain 兼容。
> 多轮对话（如聊天机器人）：
> 	 使用ChatPromptTemplate，支持角色区分和上下文管理。
> ·复杂逻辑或动态提示（如条件分支、多步骤任务）：
> 	 使用RichPromptTemplate，灵活组合逻辑和模板。


#### 召回片段 2

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.1 提示词模版：
> ### 常见提示词模板
> #### 1.1.2 聊天提示模板
>
> ChatPromptTemplate: 常用的Chat提示模板，用于组合各种角色的消息模板，传入聊天模型。
> ```
> from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate, AIMessagePromptTemplate
> # 设置对话提示词模板，设置角色  
> prompt = ChatPromptTemplate.from_messages([  
>     # ("system", "你是一个翻译助手，请将以下内容翻译成{language}"),  
>     SystemMessagePromptTemplate.from_template("你是一个翻译助手，请将以下内容翻译成{language}"),  
>     # ("human", "{text}"),  
>     HumanMessagePromptTemplate.from_template("{text}")


#### 召回片段 3

> # 4.记忆（Momory)
>
> LangChain提供了专门的消息历史组件ChatMessageHistory和自动会话历史管理组件RunnableWithMessageHistory
> ```
> chat_template = ChatPromptTemplate.from_messages(  
>     [        SystemMessagePromptTemplate.from_template("你是人工智能助手"),  
>         # 作用就是向提示词中插入一段上下文消息  
>         # ("placeholder", "{messages}"),  
>         MessagesPlaceholder(variable_name="messages"),  #QA QA  
>         # HumanMessagePromptTemplate.from_template("{input}"),    ]  
> )  
>   
> client = get_ali_model_client()  
>   
> parser = StrOutputParser()


#### 召回片段 4

> # LangServe 入门指南
> ## 三、快速开始
> ### 3.1 部署一个简单的链服务
>
> 以下是一个将简单提示模板部署为服务的完整示例：
>
> python运行
>
> ```python
> # main.py
> from fastapi import FastAPI
> from langchain.prompts import PromptTemplate
> from langchain.llms import OpenAI
> from langchain.chains import LLMChain
> from langserve import add_routes
>
> # 初始化 LangChain 组件
> prompt = PromptTemplate(
>     input_variables=["question"],
>     template="请回答以下问题：{question}"
> )
> llm = OpenAI(temperature=0.7)
> chain = LLMChain(llm=llm, prompt=prompt)


#### 召回片段 5

> # 2.数据连接（Data connection)
> ## 2.5 RAG上链的使用
>
> """  
> prompt_template = ChatPromptTemplate.from_messages(  
>     [        ("system", system_prompt),  
>         ("human", "{input}")  
>     ]  
> )


#### 召回片段 6

> # 4.记忆（Momory)
>
> # 没有手动插入上下文  
> prompt_template = ChatPromptTemplate.from_messages(  
>     [        SystemMessagePromptTemplate.from_template("你是一个聊天助手，用中文回答所有的问题"),  
>         HumanMessagePromptTemplate.from_template("{input}"),  
>         # ("human", "{input}"),  
>     ]  
> )  
> parser = StrOutputParser()  
> # 以链的形式  
> chain = prompt_template | client | parser


#### 召回片段 7

> # 3.链 (chains)
> ## 3.2 链的调用方法
>
> prompt = PromptTemplate(template="你是一个翻译助手，请讲以下内容翻译成{language}:{text}")
> parser = StrOutputParser()
> # 链的调用   在langchain中  "|" 是一个链的调用符  
> chain = prompt | model | parser  
> result = chain.invoke({"language": "中文", "text": "I am a programmer"})  
> print(result)
> ```
> - batch: 接受批量输入返回输出列表
> ```
> # 1. 创建LCEL链  
> chain = (  
>     ChatPromptTemplate.from_template("用一句话介绍{topic}")  
>     | ChatTongyi()  
>     | StrOutputParser()  
> )  
>   
> # 2. 准备批量输入  
> topics = ["人工智能", "区块链", "量子计算", "基因编辑"]


#### 召回片段 8

> # 1.模型包装器（模型输入/输出（model I/O））
>
> LangChain 提供通用接口调用不同类型的语言模型，这个通用接口被称为模型包装器。LangChain支持的模型有三大类：
> 1. 非对话模型（LLM）包装器
> 	也叫文本补全模型，接收文本字符串作为输入，并返回一个补全字符串作为输出。
> 	它基于Transformer架构，通过大规模训练数据学习语言规律，适用于文本生成、摘要、翻译、代码生成等任务。
> 	可以理解为只能一问一答。OpenAI的文本补全模型（如GPT-3、text-davinci-003）是通用文本生成工具，而聊天模型（如GPT-3.5 Turbo）是对话专用模型
> 	OpenAI的文本补全类型API在2023年7月进行了最后一次更新，该API现在只能用于访问较旧的历史遗留模型。而且目前国内的大模型厂商普遍对该API也未提供支持。所以该包装器我们不予学习和考虑。
> 2. 对话聊天模型（Chat Model）包装器
> 	主要代表Open AI的ChatGPT系列模型。这些
> 	模型通常由语言模型支持，但它们的API更加结构化。
> 	是专门为多轮对话设计的模型，其核心目标是模拟人与AI之间的自然交互。


#### 召回片段 9

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.1 提示词模版：
> ### 常见提示词模板
> #### 1.1.3 少样本提示模板
>
> FewShotPromptTemplate：提示模板部分格式化、管道提示模板 PipelinePrompt等等。
> ```
> from langchain_core.prompts import PromptTemplate, FewShotPromptTemplate
> # 创建示例  
> examples = [  
>     {"sinput": "2+2", "soutput": "4", "sdescription": "加法运算"},  
>     {"sinput": "5-2", "soutput": "3", "sdescription": "减法运算"},  
> ]  
>   
> # 配置一个提示模板，用来一个示例格式化  
> examples_prompt_tmplt_txt = "算式： {sinput} 值： {soutput} 类型： {sdescription} "  
> # 这是一个提示模板的实例，用于设置每个示例的格式  
> # prompt_sample = PromptTemplate.from_template(examples_prompt_tmplt_txt)


---

## 第 9 题

**问题**：FastAPI 的商品创建接口有两条请求体约束：价格大于 0，商品描述最多 300 字符。在 Pydantic 模型中分别怎么设置？

**参考答案**

在请求体模型中，用 Field(..., gt=0) 约束必填的 price，用 Field(None, max_length=300) 约束 description 的最大长度。

**模型答案**

在 Pydantic 模型中分别这样设置：

```python
from pydantic import BaseModel, Field

class Item(BaseModel):
    name: str
    description: str = Field(
        None,
        title="The description of the item",
        max_length=300
    )
    price: float = Field(
        ...,
        gt=0,
        description="The price must be greater than zero"
    )
    tax: float = None
```

- 商品描述最多 300 字符：`description` 使用 `Field(..., max_length=300)`。
- 价格大于 0：`price` 使用 `Field(..., gt=0)`，其中 `gt=0` 表示必须大于 0。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.834 | 1.000 | 1.000 | 1.000 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.3 请求体验证
>
> python运行
>
> ```python
> from pydantic import Field
>
> class Item(BaseModel):
>     name: str
>     description: str = Field(None, title="The description of the item", max_length=300)
>     price: float = Field(..., gt=0, description="The price must be greater than zero")
>     tax: float = None
> ```


#### 召回片段 2

> # FastAPI 框架入门教程
> ## 四、路径操作（路由）
> ### 4.3 请求体（POST）
>
> python运行
>
> ```python
> from pydantic import BaseModel
>
> class Item(BaseModel):
>     name: str
>     price: float
>     is_offer: bool = None
>
> @app.post("/items/")
> async def create_item(item: Item):
>     return item
> ```
>
>
>
> - 使用 Pydantic 模型定义请求体结构。
> - FastAPI 自动进行数据解析、验证和序列化。


#### 召回片段 3

> # FastAPI 框架入门教程
> ## 四、路径操作（路由）
> ### 4.2 查询参数
>
> python运行
>
> ```python
> @app.get("/items/")
> async def read_items(skip: int = 0, limit: int = 10):
>     return {"skip": skip, "limit": limit}
> ```
>
>
>
> - 查询参数`skip`和`limit`是可选的，默认值分别为 0 和 10。


#### 召回片段 4

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.1 查询参数验证
>
> python运行
>
> ```python
> from fastapi import Query
>
> @app.get("/items/")
> async def read_items(
>     q: str = Query(
>         None, 
>         min_length=3, 
>         max_length=50, 
>         regex="^fixedquery$"
>     )
> ):
>     results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
>     if q:
>         results.update({"q": q})
>     return results
> ```


#### 召回片段 5

> # FastAPI 框架入门教程
> ## 六、响应处理
> ### 6.1 响应模型
>
> python运行
>
> ```python
> class Item(BaseModel):
>     name: str
>     description: str = None
>     price: float
>     tax: float = None
>
> @app.post("/items/", response_model=Item)
> async def create_item(item: Item):
>     return item
> ```


#### 召回片段 6

> # FastAPI 框架入门教程
> ## 七、依赖注入
> ### 7.1 简单依赖
>
> python运行
>
> ```python
> async def common_parameters(q: str = None, skip: int = 0, limit: int = 100):
>     return {"q": q, "skip": skip, "limit": limit}
>
> @app.get("/items/")
> async def read_items(commons: dict = Depends(common_parameters)):
>     return commons
> ```


#### 召回片段 7

> # FastAPI 框架入门教程
> ## 十五、最佳实践
> ### 15.2 配置管理
>
> python运行
>
> ```python
> from pydantic import BaseSettings
>
> class Settings(BaseSettings):
>     app_name: str = "Awesome API"
>     admin_email: str
>     items_per_user: int = 50
>
>     class Config:
>         env_file = ".env"
>
> settings = Settings()
> ```


#### 召回片段 8

> # FastAPI 框架入门教程
> ## 七、依赖注入
> ### 7.2 类作为依赖
>
> python运行
>
> ```python
> class CommonQueryParams:
>     def __init__(self, q: str = None, skip: int = 0, limit: int = 100):
>         self.q = q
>         self.skip = skip
>         self.limit = limit
>
> @app.get("/items/")
> async def read_items(commons: CommonQueryParams = Depends()):
>     return commons
> ```


#### 召回片段 9

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.2 路径参数验证
>
> python运行
>
> ```python
> from fastapi import Path
>
> @app.get("/items/{item_id}")
> async def read_items(
>     item_id: int = Path(..., title="The ID of the item to get", gt=0, le=1000),
>     q: str = None
> ):
>     results = {"item_id": item_id}
>     if q:
>         results.update({"q": q})
>     return results
> ```


---

## 第 10 题

**问题**：召回片段没覆盖参考答案中的关键条件，模型还补了上下文里没有的细节。用 Ragas 的哪两项指标分别检查这两个问题？

**参考答案**

用 Context Recall 检查检索上下文是否覆盖参考答案中的关键条件，用 Faithfulness 检查生成的细节是否得到检索上下文支持。

**模型答案**

- **召回片段没覆盖参考答案中的关键条件**：用 **Context Recall（上下文召回率）** 检查，它反映检索器是否覆盖了关键文档/信息。  
- **模型补了上下文里没有的细节**：用 **Faithfulness（忠实度）** 检查，它反映生成模型是否严格遵循上下文、是否产生了无依据内容。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 0.800 | 0.900 | 1.000 | 0.713 | 0.833 |

**评估解读**：参考答案所需信息已被覆盖，上下文精度表现较好。 Faithfulness 未满分，回答中的部分内容没有充分得到上下文支持。

### 实际召回上下文（9 段）

以下是系统本轮实际检索并传入生成模型的原始片段。

#### 召回片段 1

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> score = _calculate_average_precision(verdict_list)  
> print(score)  # 输出结果
> ```
> 在 RAG 应用中使用 RAGAS 评估框架获取
> faithfulness（忠实度）、answer_relevancy（答案相关性）、context_recall（上下文召回率）、context_precision（上下文精度）四个指标后，
> 需结合业务场景优先级和指标间的关联性综合分析性能瓶颈，并通过系统性优化策略提升整体效果。
> 这四个指标之间是有协同关系的，RAG 的性能是检索器和生成器协同工作的结果，指标之间存在紧密的关联：
> - 检索器是生成器的基础： Context Recall 和 Context Precision 直接决定了输入给生成器的上下文质量。  
> - 理想状态： 高召回率 + 高精确率。检索器能找到所有相关信息，且只找到相关信息。  
> - 现实权衡： 在大规模数据集中，召回率和精确率往往难以兼得。提高召回率（找全）可能牺牲精确率（引入噪声），反之亦然。


#### 召回片段 2

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> 同时对于context_recall和context_precision这两个指标，如果各有高低，比较难判断的时候，我们还会引入F1分数进行综合评估，F1分数用来平衡精确度和召回率，目标是找到适合特定应用需求的最佳平衡，是精确度和召回率的调和平均值：
> $$
> F1\text{分数}=2\times\frac{\text{准确率}\times\text{召回率}}{\text{准确率}+\text{召回率}}
>
> $$
>
> 指标等级标准


#### 召回片段 3

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> | 指标                  | 可能的问题场景                                                                                           | 核心问题指向 |
> | ------------------- | ------------------------------------------------------------------------------------------------- | ------ |
> | context_recall 低    | 检索器未覆盖关键文档（如知识库缺失）、嵌入模型语义匹配能力不足等                                                                  | 检索器    |


#### 召回片段 4

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> 很多业务场景，如技术文档问答或客服，倾向于优先保证信息不遗漏，因此 “高召回率 + 中等精确率” 常常是可接受甚至追求的目标
> - 生成器依赖高质量输入： Faithfulness 和 Answer Relevancy 的表现很大程度上取决于检索器提供的上下文。  
> - 如果上下文不完整（低 Context Recall），生成器可能因缺乏信息而无法给出完整或准确的答案（影响 Answer Relevancy），甚至可能被迫“猜测”（影响 Faithfulness）。  
> - 如果上下文充满噪声（低 Context Precision），生成器可能难以聚焦关键信息，导致答案冗余、偏题（影响 Answer Relevancy），或错误地依据了不相关信息（影响 Faithfulness）。


#### 召回片段 5

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> | 四个指标均低              | 系统性问题，很可能是检索质量极差（Recall 和 Precision 都低），导致生成器输入混乱，进而影响 Faithfulness 和 Relevancy。也可能是问题本身超出系统能力范围。 | 检索器优先  |


#### 召回片段 6

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> | context_precision 低 | 检索器返回大量无关文档、向量数据库索引策略有误、相关文档排名低等                                                                  | 检索器    |
> | faithfulness 低      | 生成模型未严格遵循上下文（如提示词未明确要求“基于提供的信息回答”）、上下文过长导致信息稀释等                                                   | 生成器    |
> | answer_relevancy 低  | 生成模型未准确理解问题意图（如问题复杂时未使用链式提示分解）、上下文与问题关联性弱等                                                        | 生成器    |


#### 召回片段 7

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 系统性优化路径与策略：从基础到协同
>
> 提升context_recall（上下文召回率）
> 检索器增强：
> 混合检索：结合BM25（关键词匹配）和向量检索，例如在医疗场景中，使用BM25召回包含特定症状术语的文档，再用向量检索补充相关病例。
> 查询改写：通过 LLM 将用户问题扩展为多个同义词或子问题，例如将 “如何治疗糖尿病” 改写为 “糖尿病的药物治疗方案” 和 “饮食管理方法”，提升检索覆盖范围。
> 知识库优化：
> 数据清洗：去除重复或低质量文档（如网页爬取的广告内容），确保检索空间的有效性。
> 增量更新：定期补充新数据（如行业报告、政策文件），并重新构建索引，避免知识滞后。
>
> 提升context_precision（上下文精度）
> 重排序技术，对检索结果进行二次排序，例如在法律场景中，优先展示与案件类型匹配的法律条文。
> 分块策略优化，语义分块、调整块大小、动态分块。
> 调整检索参数: 优化 Top-K、相似度阈值、 通过实验确定混合检索权重的最优权重、平衡召回率和精度等。


#### 召回片段 8

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> dataset = Dataset.from_dict(data)  
>   
> result = evaluate(  
>     dataset=dataset,  
>     llm=vllm,  
>     embeddings=vllm_e,  
>     # metircs修改对应的评估数据  
>     metrics=[  
>         context_precision,  
>         context_recall,  
>         faithfulness,  
>         answer_relevancy,  
>     ], raise_exceptions=False  
> )  
>   
> df = result.to_pandas()  
> print(df)  
> df.to_csv('ragas_reval.csv', index=True)
> ```
> Ragas 的 Context Precision（上下文精度）是一种衡量检索系统返回的上下文（文本块集合）中与查询相关的文本块比例的指标。


#### 召回片段 9

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
>
> $$
>
> 指标等级标准
>
> | 指标                  |     高 |       中 |     低 |  满分 |
> | ------------------- | ----: | ------: | ----: | --: |
> | `context_recall`    | ≥ 0.8 | 0.5～0.8 | < 0.5 | 1.0 |
> | `context_precision` | ≥ 0.7 | 0.4～0.7 | < 0.4 | 1.0 |
> | `faithfulness`      | ≥ 0.9 | 0.7～0.9 | < 0.7 | 1.0 |
> | `answer_relevancy`  | ≥ 0.9 | 0.7～0.9 | < 0.7 | 1.0 |
> |                     |       |         |       |     |
>
> 诊断性能瓶颈：对症下药的前提


---
