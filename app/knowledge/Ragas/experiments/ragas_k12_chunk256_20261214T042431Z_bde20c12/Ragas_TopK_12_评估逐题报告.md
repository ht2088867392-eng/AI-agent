# Ragas Top-K=12 评估逐题报告

本报告按测试集顺序展示问题、参考答案、模型答案、实际召回上下文和 Ragas 评估。

## 运行配置

- 运行编号：20261214T042431Z_bde20c12
- Top-K：12
- Ragas 版本：0.4.4
- 生成模型：deepseek-v4.1-flash-1017
- 评估模型：gpt-6.2-sol
- 分块策略：markdown_structure，块长度上限 256 字符，重叠 20 字符
- 索引版本：md17-sha256-f939b6dc981d

## 总体评估

| 指标 | 平均分 |
| --- | ---: |
| Faithfulness | 0.930 |
| Answer Relevancy | 0.819 |
| Context Recall | 1.000 |
| Context Precision | 0.701 |
| Context F1 | 0.809 |

## 指标说明

- **Faithfulness**：模型答案中的陈述是否得到召回上下文支持。
- **Answer Relevancy**：模型答案是否切合问题。
- **Context Recall**：召回上下文是否覆盖参考答案所需信息。
- **Context Precision**：相关上下文在召回列表中的排序和占比表现。
- **Context F1**：Context Precision 与 Context Recall 的调和平均分。

## 第 1 题

**问题**：用摘要索引做 RAG 时，检索命中的摘要会直接交给模型作答吗？按笔记里的流程说明怎么处理。

**参考答案**

先用摘要向量检索到相关摘要，再根据摘要回溯到原始文本块，将原始文本块作为上下文交给模型。

**模型答案**

不会直接把命中的摘要交给模型作答。

按笔记中的流程：

1. 建立索引时，让 LLM 为每个原始文本块生成 summary，并把 summary 作为 embedding 存入 summary database。
2. 检索时，先在 summary database 中找到最相关的 summary。
3. 然后通过该 summary **回溯到原始文档**。
4. 最终把**原始文本块**作为上下文发送给 LLM，由 LLM 生成答案。

也就是说，摘要只用于检索定位，不直接作为作答上下文。笔记还提醒：摘要质量很重要，需要包含高价值表格等关键信息；如果摘要过于简单，会丢失关键信息。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.707 | 1.000 | 0.333 | 0.500 |

**评估解读**：相关信息已经召回，但上下文中存在较多噪声或相关片段排序靠后。 模型答案忠实于上下文，但与问题的贴合度相对较低。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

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


#### 召回片段 3

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 摘要索引：
>
> - 在检索时，通过summary database找到最相关的summary，再回溯到原始文档中去
> - 将原始文本块作为上下文发送给LLM以获取答案
> 使用场景：
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-18.png]]
> 注意：摘要质量非常重要，需要包含高价值表格关键信息，太过于简单，会丢失关键信息


#### 召回片段 4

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


#### 召回片段 5

> # Querying查询引擎組件
>
> #   - compact (默认): 尽可能地将 Node 文本打包进一个 LLM 调用中，以节省成本。  
> #   - refine: 逐个处理 Node，先基于第一个 Node 生成初步答案，然后用后续 Node 的逐步“精炼”和完善这个答案。LLM 调用次数较多，但答案可能更详细。  
> #   - tree_summarize: 递归地对 Node 进行总结，像一棵树一样，最终汇总成一个根答案。非常适合摘要任务。


#### 召回片段 6

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 元数据索引
>
> | 摘要索引    | 适用于需要快速检索和生成简洁上下文的场景。  | 在新闻资讯平台中，系统需要快速从海量新闻中提取关键信息，通过摘要索引可以迅速生成简洁的上下文，帮助用户快速了解新闻的核心内容。           |
> | 父子索引    | 适用于需要确保语义完整性和层次化检索的场景。 | 在法律检索系统中，用户查询法律条款时，父子索引通过分层检索精准查找相关内容，并召回对应大文档块确保上下文的完整性，避免因分块过细导致语义丢失。   |


#### 召回片段 7

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 父子索引
>
> 检索与生成的矛盾：
> 检索阶段需要更细、更精准的语义单元；生成阶段需要更广、更完整的知识背景。
> 例：一个合同中“违约要赔偿30%”的条款，前提是“非不可抗力情形下”，如果该前提未被召回，AI生成的答案就是错的。
> 例：一个合同中“违约要赔偿30%的条款”检索粒度和理解粒度的矛盾：
> 检索需要细粒度：越细越容易匹配用户问题中的关键词（精度）。
> 生成需要粗粒度：LLM推理需要完整上下文才能正确理解（完整性）。
> 传统RAG无法兼顾二者，陷入精度 vs 完整性的两难。


#### 召回片段 8

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> 基本思路： -使用给定查询的上下文来压缩它们，以便只返回相关信息，而不是立即按原样返回检索到的文档![[AI应用开发学习/附件/图片/AI应用开发学习知识点-31.png]]


#### 召回片段 9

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


#### 召回片段 10

> # RAG
> ## RAG-检索增强生成
>
> 方式一：写代码调用开源库
> 01 编写代码 (Write code) ➔ 02 调用解析库 (Call parser) ➔ 03 自定义处理 (Custom logic) ➔ 04 输出结果 (Structured output)
> 工具：Unstructured、pdfplumber、PyMuPDF
> 优势：灵活可控、方便定制、易于系统集成
> 权衡：需要开发能力，存在维护成本
> 适合：有开发资源、需要深度定制


#### 召回片段 11

> # RAG
> ## RAG-检索增强生成
>
> | Unstructured         | PDF、HTML、MD、TXT 等        | 支持多格式结构提取、拆 chunk                                                                       | 是    | 通用英文文档预处理，开源项目首选                      |


#### 召回片段 12

> # RAG
> ## RAG-检索增强生成
>
> | Marker               | PDF、IMG、PPTX、DOCX、XLSX 等 | 快速高精度转换为 Markdown/JSON/HTML，自动格式化表格与数学公式（LaTeX），提取并保存图片，自动去除页眉页脚等噪点，支持 90+ 语言。          | 是    | 批量转换电子书/科研论文、RAG 应用预处理、多语言复杂文档解析      |


---

## 第 2 题

**问题**：我把文档切得很碎，检索时又只取少量结果。为什么可能漏掉关键前提？如果用 LangChain 的 RecursiveCharacterTextSplitter，默认会按什么顺序尝试切分？

**参考答案**

小块携带的上下文较少，Top-K 又较小时，关键前提可能落在未召回的块中。默认递归切分依次尝试两个换行、一个换行、空格，最后按单个字符切分。

**模型答案**

文档切得很碎（chunk_size 小）时，产生的知识块更多、粒度更小。资料指出：知识块越小语义越精确，但携带的上下文越少，可能导致需要的重要信息不出现在检索出的顶部知识块中，特别是当 top_K 比较小时。因此若同时只取少量检索结果，关键前提就可能落在未被取回的知识块里而被漏掉。

RecursiveCharacterTextSplitter 默认依次尝试 `\n\n`、`\n`、空格、单个字符：先尽量保留完整段落，太长时再逐级细分。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.832 | 1.000 | 0.806 | 0.892 |

**评估解读**：召回上下文覆盖情况良好。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> RecursiveCharacterTextSplitter（递归切割器）：默认依次尝试 `\n\n`、`\n`、空格、单个字符：先尽量保留完整段落，太长时再逐级细分。普通文档和 RAG 切块通常更适合先用它；也可通过 `from_language` 使用适合 Python 等编程语言的分隔符。  在前面我们已经了解过，除了自然语言，它也支持对特定的编程语言(‘JavaScript’、‘cpp’、‘go’、‘java’ 、‘php’、‘python’等等)的代码进行切割


#### 召回片段 2

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> # 段落太长时继续按换行、空格、字符拆分，split_text切割字符串，返回字符串
> recursive = RecursiveCharacterTextSplitter(
>     chunk_size=100, chunk_overlap=20
> )
> print(recursive.split_text(text))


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


#### 召回片段 4

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### 评估选择合适的知识块大小
>
> 在将外部知识特别是文档进行向量化存储时，都会使用 chunk_size 这个决定把原始知识分割成多大块（ Chunk）的简单参数，而知识块也是后面从向量库中检索上下文知识的基本单位。因此chunk_size 在很大程度上会影响后面的检索与响应质量。
> （ 1） chunk_size 越小，产生的知识块越多、粒度越小。尽管知识块越小，语义越精确，但是风险是携带的上下文越少，可能导致需要的重要信息不出现在检索出的顶部知识块中（特别是当 top_K 比较小时）。


#### 召回片段 5

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> # 切割 Python 代码
> code_splitter = RecursiveCharacterTextSplitter.from_language(
>     language=Language.PYTHON, chunk_size=100, chunk_overlap=20
> )
>
> ```
> ……….
> 内置分割器： https://python.langchain.com/api_reference/text_splitters/index.html


#### 召回片段 6

> # 2.数据连接（Data connection)
> ## 2.3 嵌入模型包装器
>
> # separators  
> text_splitter = RecursiveCharacterTextSplitter(  
>     chunk_size=500, #切块大小  
>     chunk_overlap=50,  # 切块重叠大小  
>     # separators=[".", '\n', '!', '?', ';']  
> )


#### 召回片段 7

> # Loading文档加载组件
>
> - SentenceSplitter: (重点) 推荐的默认分割器之一。它会按句子来分割文本，同时尽量保持每个块的大小 (chunk_size) 和块之间的重叠 (chunk_overlap)。
>     - TokenTextSplitter: 基于 Token 数量进行硬分割，确保每个块的 token 数在指定范围内。
>     - CodeSplitter: 专门为代码文本设计，能根据不同编程语言的语法结构进行分块。


#### 召回片段 8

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


#### 召回片段 9

> # 2.数据连接（Data connection)
> ## 2.2 文档转换器
>
> vector_store = Chroma.from_documents(docs, embedding=embeddings)
> ```
> ![[Langchain-2.png]]
> 文档转换器-切割
> LangChain为此也提供了很多现成的分割器：
> CharacterTextSplitter（单一切割器）：   基于字符(默认为"\n\n")进行切割，并通过字符数量来测量文本块的大小。使用chunk_size属性可设置文本块的大小，使用chunk_overlap 属性设置文本块之间的最大重叠。


#### 召回片段 10

> # Querying查询引擎組件
>
> #   - compact (默认): 尽可能地将 Node 文本打包进一个 LLM 调用中，以节省成本。  
> #   - refine: 逐个处理 Node，先基于第一个 Node 生成初步答案，然后用后续 Node 的逐步“精炼”和完善这个答案。LLM 调用次数较多，但答案可能更详细。  
> #   - tree_summarize: 递归地对 Node 进行总结，像一棵树一样，最终汇总成一个根答案。非常适合摘要任务。


#### 召回片段 11

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> 基本思路： -使用给定查询的上下文来压缩它们，以便只返回相关信息，而不是立即按原样返回检索到的文档![[AI应用开发学习/附件/图片/AI应用开发学习知识点-31.png]]


#### 召回片段 12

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


---

## 第 3 题

**问题**：多个命中的小块都属于同一节，但单看命中的片段容易漏掉前提。按笔记里的父子索引方案，检索时用哪一级块，生成时传什么给模型？

**参考答案**

用较小的叶子块建立索引并检索。多个命中叶子块指向同一父块时，可用这个父块替换它们，将更完整的父块上下文交给模型。

**模型答案**

按资料中的父子索引方案：

- **检索时用小（叶子）块**：文档被分割成层级化块结构后，用最小的叶子块进行索引，并检索出 top-k 个叶子块。
- **生成时传给模型的是父块**：如果 n 个叶子块都指向同一个更大的父块，就用这个父块替换这些子块，并将父块送入大模型生成答案。

这样可避免单看命中小片段而漏掉前提，保持上下文完整性。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.769 | 1.000 | 0.778 | 0.875 |

**评估解读**：召回上下文覆盖情况良好。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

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


#### 召回片段 2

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


#### 召回片段 3

> # Transformer 架构笔记
> ## 9. 自回归生成为什么是一词一词进行？
>
> 训练时可以并行计算整个序列的各个位置，但通过因果掩码保证每个位置只能使用过去信息；推理时则必须逐步生成。
>
> ---


#### 召回片段 4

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


#### 召回片段 5

> # Transformer 架构笔记
> ## 11. 最容易混淆的几点
>
> 6. **“注意力最高”不等同于严格因果解释。** 注意力权重可以帮助理解模型行为，但不能单独证明某个 token 的因果贡献。
> 7. **训练和推理不同。** 训练可借助并行和真实目标序列；推理必须根据已经生成的内容逐步继续。


#### 召回片段 6

> # Transformer 架构笔记
> ## 10. 用“国王他有个女儿”串起完整流程
>
> 例如，“女儿”的表示可能会更关注“国王”，从而形成与人物关系相关的上下文表示。注意力权重不是固定的词典规则，而是模型根据输入和已学习参数动态计算的结果。
>
> ---


#### 召回片段 7

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.2 输出解析器
> ### 1.2.4 自定义解释器
>
> | 运算符（Python 的 __or__ 魔术方法）被重载了，它创建了一个 RunnableSequence 对象，内部按顺序保存了这三个组件。


#### 召回片段 8

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### 评估选择合适的知识块大小
>
> 在将外部知识特别是文档进行向量化存储时，都会使用 chunk_size 这个决定把原始知识分割成多大块（ Chunk）的简单参数，而知识块也是后面从向量库中检索上下文知识的基本单位。因此chunk_size 在很大程度上会影响后面的检索与响应质量。
> （ 1） chunk_size 越小，产生的知识块越多、粒度越小。尽管知识块越小，语义越精确，但是风险是携带的上下文越少，可能导致需要的重要信息不出现在检索出的顶部知识块中（特别是当 top_K 比较小时）。


#### 召回片段 9

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 索引优化
> ###### 元数据索引
>
> | 摘要索引    | 适用于需要快速检索和生成简洁上下文的场景。  | 在新闻资讯平台中，系统需要快速从海量新闻中提取关键信息，通过摘要索引可以迅速生成简洁的上下文，帮助用户快速了解新闻的核心内容。           |
> | 父子索引    | 适用于需要确保语义完整性和层次化检索的场景。 | 在法律检索系统中，用户查询法律条款时，父子索引通过分层检索精准查找相关内容，并召回对应大文档块确保上下文的完整性，避免因分块过细导致语义丢失。   |


#### 召回片段 10

> # 2.数据连接（Data connection)
> ## 2.4 检索器
>
> chain = {"question":RunnablePassthrough(),"context":retriever} | prompt_template | client  
>   
> #用大模型生成答案  
> resp = chain.invoke("晋升")  
> print(resp.content)
> ```


#### 召回片段 11

> # LangGraph 高级概念和术语
> ## Subgraphs 子图
>
> 子图是作为另一个图中的节点使用的图。这不过是古老的封装概念 在LangGraph上的应用。
> 子图允许构建由多个自身为图的组件组成的复杂系统, 使用子图的一个常见用例是构建多智能体系统。但是请注意：有子图不一定是多智能体系统，多智能体系统也不一定就用了子图。
> ![[LangGraph-4.png|521]]
> 添加子图时，主要问题是父图和子图如何通信，即它们如何在图执行期间相互传递状态。有两种情况：
> 「a」父图和子图共享模式键。在这种情况下，可以添加一个包含编译后子图的节点


#### 召回片段 12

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


---

## 第 4 题

**问题**：全文检索和向量检索主要有什么区别？

**参考答案**

全文检索主要依靠词或短语匹配及统计特征，匹配过程较易解释；向量检索通过向量相似度匹配语义，能够匹配措辞不同但含义相近的内容。

**模型答案**

全文检索和向量检索的主要区别在于：

1. **匹配方式不同**
   - 全文检索：基于关键词的统计匹配。它会对文本中的所有词汇建立索引，检索时先对用户查询进行分词等处理，再在整个文本中查找与每个分词都匹配的文档。
   - 向量检索：基于语义向量的空间距离，计算查询与索引数据之间的语义相似性。

2. **侧重点不同**
   - 全文检索：侧重精确性和可解释性，搜索更全面、更准确。
   - 向量检索：侧重语义理解和泛化能力。

3. **实际应用中的关系**
   - 两者常结合使用，形成“传统检索（关键词—精确匹配）+ 语义检索（向量—模糊匹配）”的混合架构，以兼顾效率、准确性和语义理解能力。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.970 | 1.000 | 0.564 | 0.721 |

**评估解读**：相关信息已经召回，但上下文中存在较多噪声或相关片段排序靠后。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> 全文检索基于关键词的统计匹配，侧重精确性和可解释性；大模型相似度基于语义向量的空间距离，侧重语义理解和泛化能力。


#### 召回片段 2

> 目前来说，向量检索以外比较好的方案就是全文检索，代表就是BM25.


#### 召回片段 3

> 关键字检索、全文检索和大模型中基于向量的相似度检索是信息检索领域中常用的三种技术
> *关键字检索*（简单的关键字匹配，如部分数据库的关键词搜索，检索速度快）：


#### 召回片段 4

> # 向量搜索的背景与意义
>
> - 检索增强生成(RAG)：为大语言模型（LLM）从庞大的数据库中检索最相关的内容，以生成更准确的回答
> - 推荐系统（Recommendation Systems)：根据用户的向量画像，在海量商品或内容库中找到最相似的推荐项
> - 图像视频检索(lmage/Video Search）：实现“以图搜图”，根据图像的视觉特征向量找到相似的图片。


#### 召回片段 5

> *全文检索*（搜索更全面，更准确）：
> 对文本中的所有词汇进行索引，能够对文本内容进行全面的搜索。检索时，会对用户输入的查询语句进行分词等处理，然后在整个文本中查找与每个分词都匹配的文档。


#### 召回片段 6

> 区别
> 全文检索：


#### 召回片段 7

> *向量检索*：[[向量检索算法]]


#### 召回片段 8

> 在实际应用中，两者/三者常结合使用，形成 “传统检索（关键词-精确匹配）+ 语义检索（向量-模糊匹配）” 的混合架构，以兼顾效率、准确性和语义理解能力


#### 召回片段 9

> 基于词向量的相似度检索：


#### 召回片段 10

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### 检索优化-混合检索
>
> 检索阶段的目标是确定最相关的上下文。通常，检索基于向量搜索，它计算查询与索引数据之间的语义相似性。因此，大多数检索优化技术都围绕嵌入模型展开，比如微调嵌入模型，将嵌入模型定制为特定领域的上下文，特别是对于术语不断演化或罕见的领域。 还有其他检索技术，例如混合搜索，通常是指将向量搜索与基于关键字的搜索相结合的概念。


#### 召回片段 11

> 任何一种检索方式都有一定优点和缺点（局限性），当我们在构建VectorRAG(Naive RAG)时，如果发现向量检索的结果不理想的情况下，则可以考虑混合检索的方式来提升检索的效果。


#### 召回片段 12

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### HNSW（Hierarchical Navigable Small World Graph）: 分层导航小世界
>
> *影响*: 较高的 efConstruction 值可以构建出更高质量的图，有利于最终的搜索精度，但会大幅增加索引构建时间。
> 	*类比*: 修道路时，考察更多的备选路线方案。
> 	
> 3.  efSearch（搜索时候选队列大小） 
> 	*作用:* 在搜索期间，维护的动态候选列表大小。这是最重要的查询时参数。
> 	*影响*: 较高的 efSearch 值会探素更广泛的路径，显著提高搜索精度(召回率)，但也会增加查询延迟。
> 	*类比*: 导航时，同时考虑更多的备选路径而不是只走最短的那条。


---

## 第 5 题

**问题**：BM25 和向量相似度的分数不在一个尺度上。为什么直接加权可能有问题？如果两路分数难以校准，RRF 依据什么融合结果？

**参考答案**

两路分数的取值范围和分布可能不同，直接加权相加可能让一路占主导。RRF（倒数排名融合）依据各路结果中的名次合并结果。

**模型答案**

直接加权可能有问题，是因为 BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导；因此加权融合前可以分别对两路分数做归一化，以减小尺度差异。

如果两路原始分数难以校准，可以考虑 RRF（倒数排名融合）：它按排名而不是原始分数合并结果。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.884 | 1.000 | 0.792 | 0.884 |

**评估解读**：召回上下文覆盖情况良好。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> 归一化处理：
> BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导。加权融合前，可以分别对两路分数做归一化，以减小尺度差异。
> 例如使用 Min-Max 归一化：


#### 召回片段 2

> 如果两路原始分数难以校准，也可以考虑 RRF（倒数排名融合），按排名而不是原始分数合并结果。


#### 召回片段 3

> `α` 越大，BM25 的影响越大。权重没有通用的固定默认值，应在验证集上调参，并根据目标选择 Recall@k、MRR 或 nDCG@k 等指标评估。


#### 召回片段 4

> 向量是语义的黑盒表征，相似度计算结果难以直观解释.


#### 召回片段 5

> 对同一路分数做单调归一化，通常不会改变它内部的排序；但归一化后的两路分数相加后，综合排名可能改变。
> 设 `α` 为 BM25 权重，`α ∈ [0, 1]`：


#### 召回片段 6

> 目前来说，向量检索以外比较好的方案就是全文检索，代表就是BM25.


#### 召回片段 7

> 基于关键词的统计特征（词频、逆文档频率、位置权重等），通过数学公式计算匹配度，如BM25、TF-IDF等算法，得分计算过程透明


#### 召回片段 8

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> Reciprocal Rank Fusion（倒数排名融合，RRF）： 将多个不同检索的排名列表合并。![[AI应用开发学习/附件/图片/AI应用开发学习知识点-29.png]]
> N：参与融合的检索列表数量（例如BM25和向量检索，则N=2；multi−query生成了3个问题，则N=3 
> rank_i(d)：文档d在第i个检索系统从的排名（从1开始计数）
> k：平滑常数，通常设置为60
> 示例：![[AI应用开发学习/附件/图片/AI应用开发学习知识点-30.png]]


#### 召回片段 9

> `score(d) = α × bm25_score_norm(d) + (1 - α) × vector_score_norm(d)`


#### 召回片段 10

> *重排*：存在某种检索的效果明显优于另外一种检索。
> 原因：假设：bm25效果明显优于向量检索，归一化之后，bm25检索的最后几名始终是排名不会有向量检索的前几名分数高。
> 过程：
> 获取A查询的前N名


#### 召回片段 11

> # RAG
> ## RAG-检索增强生成
>
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-6.png]]
>
> 向量数据库，入门使用chroma，大项目使用milvus，相似度计算方法主要采用余弦距离，l2欧氏距离
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-7.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-3.png]]
> ![[AI应用开发学习/附件/图片/AI应用开发学习知识点-4.png]]


#### 召回片段 12

> 任何一种检索方式都有一定优点和缺点（局限性），当我们在构建VectorRAG(Naive RAG)时，如果发现向量检索的结果不理想的情况下，则可以考虑混合检索的方式来提升检索的效果。


---

## 第 6 题

**问题**：HNSW 查询时把 efSearch 调大，召回和查询延迟通常会怎么变？

**参考答案**

调大 efSearch 会扩大搜索时的候选范围，通常能提高召回率，也会增加查询延迟。

**模型答案**

efSearch 是搜索期间维护的动态候选列表大小，也是最重要的查询时参数。调大 efSearch 后：

- **召回率**：通常会显著提高（会探索更广泛的路径）。
- **查询延迟**：会增加。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.873 | 1.000 | 1.000 | 1.000 |

**评估解读**：召回上下文覆盖情况良好。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### HNSW（Hierarchical Navigable Small World Graph）: 分层导航小世界
>
> *影响*: 较高的 efConstruction 值可以构建出更高质量的图，有利于最终的搜索精度，但会大幅增加索引构建时间。
> 	*类比*: 修道路时，考察更多的备选路线方案。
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
> 三大核心超参数:
> 1. M（最大连接数）:
> 	*作用*: 控制图中每个节点的邻居数量(出度)
> 	*影响*: 较高的 M 值会创建一个更稠密的图通常能提高搜索质量(召回率)，但会显著增加内存使用和索引构建时间。
> 	*类比*: 增加城市中每条街道的交叉路口数量。
> 	
> 2. efConstruction（构建时候选队列大小）
> 	*作用*: 在构建索引期间，为每个新节点寻找邻居时维护的候选列表大小。


#### 召回片段 3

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


#### 召回片段 4

> ![[混合检索-1.png|420]]
> 为什么要用混合检索？


#### 召回片段 5

> # 向量数据库常用算法：
> ## 近似最近邻(ANN)
> ### IVF与HNSW的区别
>
> ![[向量检索算法-7.png]]
> [[IndexFlatL2_IVF_HNSW.py]]


#### 召回片段 6

> # 深入篇
> ## 工具调用
> ### 工具调用
>
> raise ValueError("输入查询必须是专有名词")  
>     elif location == "上海":  
>         return "气温23度，有雾."  
>     else:  
>         raise ValueError("无效输入.")  
>   
> # tool_node = ToolNode([get_weather])


#### 召回片段 7

> 全文检索基于关键词的统计匹配，侧重精确性和可解释性；大模型相似度基于语义向量的空间距离，侧重语义理解和泛化能力。


#### 召回片段 8

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Post-Retrieval后检索
>
> 对于由问题检索得到的一系列上下文，后检索策略关注如何优化它们与查询问题的集成。 这一过程主要包括重新排序和压缩上下文。重新排列检索到的信息，将最相关的内容予以定位标记，这种策略已经在LlamaIndex2、LangChain等框架中得以实施。
> 有时直接将所有相关文档输入到大型语言模型（LLMs）可能导致信息过载，为了缓解这一点，后检索工作集中选择必要的信息，强调关键部分，并限制了了相应的上下文长度。


#### 召回片段 9

> # RAG
> ## RAG-检索增强生成
>
> 当向量检索效果不佳时，采用混合检索：[[混合检索]]


#### 召回片段 10

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### Advanced RAG：全链路优化
> #### Pre-Retrieval预检索优化
> ##### 查询优化
> ###### Multi-Query 多查询召回
>
> 解决办法：
> 当用户输入查询语句(自然语言)时，我们让大模型(LLM)基于用户的问题再生成多个查询语句，这些生成的查询语句是对用户查询语句的补充，它们是从不同的视角来补充用户的查询语句，然后每条查询语句都会从向量数据库中检索到一批相关文档，最后所有的相关文档都会被喂给LLM，这样LLM就会生成比较完整和全面的答案。这样就可以避免因为查询语句的差异而导致结果不正确
> Multi-Query多查询召回-基本思路:
> 利用 LLM 生成 N 个与原始查询相关的问题
> 将所有问题（加上原始查询）发送给检索系统。


#### 召回片段 11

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


#### 召回片段 12

> `α` 越大，BM25 的影响越大。权重没有通用的固定默认值，应在验证集上调参，并根据目标选择 Recall@k、MRR 或 nDCG@k 等指标评估。


---

## 第 7 题

**问题**：LlamaIndex 的索引已用笔记中的默认本地存储方式持久化。程序重启后，如何从磁盘加载这个索引？

**参考答案**

先用 StorageContext.from_defaults(persist_dir=存储目录) 恢复存储上下文，再将它传给 load_index_from_storage，并传入嵌入模型。

**模型答案**

根据检索资料，程序重启后从磁盘加载索引分两步：

1. 通过持久化目录创建 StorageContext：
   `storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)`

2. 使用 `load_index_from_storage` 加载索引，并指定嵌入模型：
   `index = load_index_from_storage(storage_context, embed_model=embed_model)`

资料中说明，这样处理后 index 就可以用于后续查询。

另外，如果存储目录不存在，则需先加载文档、创建新索引并调用 `persist(persist_dir=PERSIST_DIR)` 持久化；只有目录已存在时才走上述从磁盘加载的流程。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.766 | 1.000 | 0.508 | 0.673 |

**评估解读**：相关信息已经召回，但上下文中存在较多噪声或相关片段排序靠后。 模型答案在忠实度和问题相关性上表现稳定。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> # Storing数据存储组件
>
> index = VectorStoreIndex.from_documents(documents,embed_model=embed_model)  
>     # 持久化到磁盘  
>     index.storage_context.persist(persist_dir=PERSIST_DIR)  
> else:  
>     # 如果存储目录已存在，则直接加载  
>     print("从磁盘加载已有索引...")


#### 召回片段 2

> # Storing数据存储组件
>
> # 5. 构建索引，数据会自动存入 ChromaDB# LlamaIndex 在生成向量嵌入后，会自动将这些向量和相关的文本数据通过 vector_store 适配器存入 ChromaDB 中。  
> index = VectorStoreIndex.from_documents(  
>     documents, storage_context=storage_context, embed_model=embed_model  
> )


#### 召回片段 3

> # Storing数据存储组件
>
> )  
>   
> # --- 从已有的 ChromaDB 数据加载索引 (演示如何复用) ---  
> # 如果您下次运行程序，并且 ChromaDB 中已经有了数据，您可以这样做来加载索引：  
> # 首先，像上面一样重新初始化 db, chroma_collection, 和 vector_store# 然后，可以直接从 vector_store 构建 VectorStoreIndex，它会自动从 ChromaDB 中拉取数据


#### 召回片段 4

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


#### 召回片段 5

> # Storing数据存储组件
>
> query_engine = index.as_query_engine(llm=dashscope_llm)  
> response = query_engine.query("LlamaIndex是什么？")  
> print(response)


#### 召回片段 6

> # Storing数据存储组件
>
> # loaded_index = VectorStoreIndex.from_vector_store(vector_store)  
>   
> query_engine = index.as_query_engine(llm=dashscope_llm)  
> response = query_engine.query("LlamaIndex是什么？")  
> print(response)


#### 召回片段 7

> # Loading文档加载组件
>
> Llamalndex处理本地数据最基本的方式就是把本地文档加载成Document，再把文档内容拆分成Node。这些Node就是Llamalindex处理本地数据的基本单位。


#### 召回片段 8

> # Storing数据存储组件
>
> storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)  
>     # 指定嵌入模型  
>     index = load_index_from_storage(storage_context, embed_model=embed_model)  
>   
> # 无论哪种方式，现在 index 都已准备好


#### 召回片段 9

> # Querying查询引擎組件
>
> )  
> response = query_engine.query("LlamaIndex是什么？")  
> print(response)
> ```


#### 召回片段 10

> # LangServe 入门指南
> ## 七、常见问题与解决方案
> ### 7.2 调试技巧
>
> # 在链中添加日志记录
> chain = LLMChain(llm=llm, prompt=prompt)
> chain.verbose = True  # 启用详细日志
> ```


#### 召回片段 11

> # Storing数据存储组件
>
> - 您也可以在 from_defaults() 中传入您自己实例化的特定存储对象来覆盖默认值，例如：StorageContext.from_defaults(vector_store=my_chroma_vector_store,docstore=my_mongo_doc_store)。
>     - 当您需要从磁盘加载之前通过 persist() 保存的默认存储时，可以使用StorageContext.from_defaults(persist_dir="目录")。


#### 召回片段 12

> # Storing数据存储组件
>
> 在Llamalndex中，支持多种外部向量数据库来存储向量。具体参见官网
> https://docs.lamaindex.ai/en/stable/module, guides/storing/vector_stores/


---

## 第 8 题

**问题**：LangChain 的 PromptTemplate 和 ChatPromptTemplate 分别适合什么用途？

**参考答案**

PromptTemplate 用于构建含变量占位符的字符串提示词；ChatPromptTemplate 用于组合不同角色的消息模板，并将其传给聊天模型。

**模型答案**

根据检索资料：

- **PromptTemplate（资料中在“提示词模板”部分写作 LangchainPromptTemplate）**：适合**单轮任务（如问答、摘要）**，语法简单，与 LangChain 兼容。
- **ChatPromptTemplate**：适合**多轮对话（如聊天机器人）**，支持角色区分和上下文管理。

另外，资料还提到 **RichPromptTemplate** 适合复杂逻辑或动态提示（如条件分支、多步骤任务）。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 0.500 | 0.890 | 1.000 | 0.849 | 0.918 |

**评估解读**：召回上下文覆盖情况良好。 模型答案有部分内容未被上下文充分支持。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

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


#### 召回片段 2

> # Prompt组件
>
> 多轮对话（如聊天机器人）：
> 	 使用ChatPromptTemplate，支持角色区分和上下文管理。
> ·复杂逻辑或动态提示（如条件分支、多步骤任务）：
> 	 使用RichPromptTemplate，灵活组合逻辑和模板。


#### 召回片段 3

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.1 提示词模版：
> ### 常见提示词模板
> #### 1.1.2 聊天提示模板
>
> ChatPromptTemplate: 常用的Chat提示模板，用于组合各种角色的消息模板，传入聊天模型。
> ```
> from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate, AIMessagePromptTemplate
> # 设置对话提示词模板，设置角色


#### 召回片段 4

> # LangServe 入门指南
> ## 三、快速开始
> ### 3.1 部署一个简单的链服务
>
> # 初始化 LangChain 组件
> prompt = PromptTemplate(
>     input_variables=["question"],
>     template="请回答以下问题：{question}"
> )
> llm = OpenAI(temperature=0.7)
> chain = LLMChain(llm=llm, prompt=prompt)


#### 召回片段 5

> # LangServe 入门指南
> ## 四、核心概念与功能
> ### 4.4 部署复杂链
>
> prompt2 = PromptTemplate(
>     input_variables=["title"],
>     template="为以下标题生成内容：{title}"
> )
> chain2 = LLMChain(llm=llm, prompt=prompt2, output_key="content")


#### 召回片段 6

> # 4.记忆（Momory)
>
> LangChain提供了专门的消息历史组件ChatMessageHistory和自动会话历史管理组件RunnableWithMessageHistory
> ```
> chat_template = ChatPromptTemplate.from_messages(  
>     [        SystemMessagePromptTemplate.from_template("你是人工智能助手"),  
>         # 作用就是向提示词中插入一段上下文消息


#### 召回片段 7

> # LangServe 入门指南
> ## 四、核心概念与功能
> ### 4.4 部署复杂链
>
> # 定义多个步骤的链
> prompt1 = PromptTemplate(
>     input_variables=["topic"],
>     template="为以下主题生成标题：{topic}"
> )
> chain1 = LLMChain(llm=llm, prompt=prompt1, output_key="title")


#### 召回片段 8

> # 2.数据连接（Data connection)
> ## 2.5 RAG上链的使用
>
> """  
> prompt_template = ChatPromptTemplate.from_messages(  
>     [        ("system", system_prompt),  
>         ("human", "{input}")  
>     ]  
> )


#### 召回片段 9

> # 4.记忆（Momory)
>
> client = get_lc_model_client()  
>   
> #定义提示模版  
> # 没有手动插入上下文  
> prompt_template = ChatPromptTemplate.from_messages(  
>     [        SystemMessagePromptTemplate.from_template("你是一个聊天助手，用中文回答所有的问题"),


#### 召回片段 10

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


#### 召回片段 11

> # 1.模型包装器（模型输入/输出（model I/O））
> ## 1.1 提示词模版：
> ### 常见提示词模板
> #### 1.1.2 聊天提示模板
>
> # 设置对话提示词模板，设置角色  
> prompt = ChatPromptTemplate.from_messages([  
>     # ("system", "你是一个翻译助手，请将以下内容翻译成{language}"),  
>     SystemMessagePromptTemplate.from_template("你是一个翻译助手，请将以下内容翻译成{language}"),  
>     # ("human", "{text}"),


#### 召回片段 12

> # 4.记忆（Momory)
>
> HumanMessagePromptTemplate.from_template("{input}"),  
>         # ("human", "{input}"),  
>     ]  
> )  
> parser = StrOutputParser()  
> # 以链的形式  
> chain = prompt_template | client | parser


---

## 第 9 题

**问题**：FastAPI 的商品创建接口有两条请求体约束：价格大于 0，商品描述最多 300 字符。在 Pydantic 模型中分别怎么设置？

**参考答案**

在请求体模型中，用 Field(..., gt=0) 约束必填的 price，用 Field(None, max_length=300) 约束 description 的最大长度。

**模型答案**

在 Pydantic 模型中用 `Field` 设置：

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

对应关系：

- 价格大于 0：`price: float = Field(..., gt=0, ...)`
- 商品描述最多 300 字符：`description: str = Field(None, ..., max_length=300)`

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 0.800 | 0.859 | 1.000 | 0.591 | 0.743 |

**评估解读**：相关信息已经召回，但上下文中存在较多噪声或相关片段排序靠后。 模型答案有部分内容未被上下文充分支持。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.3 请求体验证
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


#### 召回片段 3

> # FastAPI 框架入门教程
> ## 四、路径操作（路由）
> ### 4.3 请求体（POST）
>
> - 使用 Pydantic 模型定义请求体结构。
> - FastAPI 自动进行数据解析、验证和序列化。


#### 召回片段 4

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.1 查询参数验证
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


#### 召回片段 5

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


#### 召回片段 6

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.3 请求体验证
>
> python运行
>
> ```python
> from pydantic import Field


#### 召回片段 7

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


#### 召回片段 8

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


#### 召回片段 9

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


#### 召回片段 10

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


#### 召回片段 11

> # FastAPI 框架入门教程
> ## 五、请求参数和验证
> ### 5.2 路径参数验证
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


#### 召回片段 12

> # FastAPI 框架入门教程
> ## 六、响应处理
> ### 6.2 响应状态码
>
> python运行
>
> ```python
> @app.post("/items/", status_code=201)
> async def create_item(item: Item):
>     return item
> ```


---

## 第 10 题

**问题**：召回片段没覆盖参考答案中的关键条件，模型还补了上下文里没有的细节。用 Ragas 的哪两项指标分别检查这两个问题？

**参考答案**

用 Context Recall 检查检索上下文是否覆盖参考答案中的关键条件，用 Faithfulness 检查生成的细节是否得到检索上下文支持。

**模型答案**

用这两项指标分别检查：

1. **Context Recall（上下文召回率）**：检查召回片段是否覆盖参考答案中的关键信息/关键条件。  
2. **Faithfulness（忠实度）**：检查模型答案是否基于提供的上下文，是否补充了上下文里没有的细节。

**评估**

| Faithfulness | Answer Relevancy | Context Recall | Context Precision | Context F1 |
| ---: | ---: | ---: | ---: | ---: |
| 1.000 | 0.640 | 1.000 | 0.793 | 0.884 |

**评估解读**：召回上下文覆盖情况良好。 模型答案忠实于上下文，但与问题的贴合度相对较低。

### 实际召回上下文（12 段）

以下内容是本轮检索实际返回并传给生成模型的知识片段。

#### 召回片段 1

> # RAG
> ## RAG应用评估技能和工具
> ### RAG评估的依据和指标
> #### 评估依据和指标
>
> 上下文召回率（ Context Recall）
> $$
> Context Recall=上下文中包含的关键信息数量/参考答案中关键信息数量
> $$
> 上下文精度（ Context Precision）
> 忠实度（Faithfulness）
> 答案相关性（Answer Relevancy）
> 上下文相关性（ Context Relevancy）


#### 召回片段 2

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 评估标准目标
>
> - 核心: Answer Relevancy ≥ 0.7, Context Recall ≥ 0.7。    
> - 关注: 在开放域中，保持答案相关性和信息覆盖面的平衡。


#### 召回片段 3

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### RAG商业化痛点分析
>
> 3.Not in Context:上下文无关
> 本质：内容缺失或召回失败的外在表现，是RAG系统里的结果性痛点，指最终传给LLM的上下文与用户问题完全无关
> 解决方法：向上游追溯，先检查知识库完整性，再排查检索日志的召回结果，针对性补救
>
> 4.Wrong Format：答案内容对了，格式也可能错误 
> 解决方案：
> 1. Prompt调优：明确规定输出为严格JSON格式
> 2. Pydantic校验：定义数据类型。拦截非法数据
> 3. 自动修复闭环：抓获错误提示，引导模型自纠
> 保障系统可靠性


#### 召回片段 4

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


#### 召回片段 5

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 评估标准目标
>
> - Context Recall: ≥ 0.7-0.8 是常见目标。知识密集型场景要求更高。若知识库规模庞大且允许部分信息缺失（如新闻摘要），可降至 0.6  
> - Context Precision: ≥ 0.7 通常是好的起点。高风险场景要求更高。


#### 召回片段 6

> # RAG
> ## RAG应用评估技能和工具
> ### RAG评估的依据和指标
> #### 评估依据和指标
>
> | `context_recall`    | 检索  | 上下文（context）、参考答案（reference_answer）                               | 上下文中覆盖用户问题所需关键信息的比例           |


#### 召回片段 7

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 评估标准目标
>
> 行业阈值建议
> 医疗 / 法律 (高风险):    
> - 核心: Faithfulness ≥ 0.9, Context Recall ≥ 0.9。    
> - 关注: 任何事实错误或信息遗漏都可能导致严重后果。  
> 客服 / 电商 / 咨询 (效率与体验并重):    
> - 核心: Answer Relevancy ≥ 0.8, Context Precision ≥ 0.7。    
> - 关注: 回答需直接解决问题，避免冗余信息干扰用户。  
> 通用问答 / 内容生成 (平衡信息覆盖与相关性):


#### 召回片段 8

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### RAG商业化痛点分析
>
> 2.Missed Top Ranked：答案在库里却不能有效召回
> 核心诱因：
> 语义鸿沟障碍：提问表述与文档描述存在语境差异
> 模型捕捉局限：无法精准识别深层微妙的语义关联（多跳问题）（Graph RAG）
> Top K设置过低：阈值过高增加有效信息的排除率，公共向量模型可能不足以表达私有知识之间的关联，导致相似度降低，可以考虑向量模型微调
> 检索策略单一：缺乏多维度召回，要权衡各维度召回方式之间的使用比例


#### 召回片段 9

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 系统性优化路径与策略：从基础到协同
>
> 提升faithfulness（忠实度）
> 生成器约束：
> 提示词工程：在提示中明确要求 “仅基于提供的上下文回答”，并添加示例（如 “根据上下文，以下哪项是正确的：...”）。
> 事实核查：在生成答案后，使用 LLM 对答案进行二次验证等。
> 上下文截断与增强：
> 截断策略：优先保留上下文开头和结尾的关键信息（如论文摘要、法律条文标题），避免因 LLM 输入长度限制导致中间信息丢失。
> 元数据增强：为每个文档块添加标题、关键词等元数据，帮助生成模型快速定位关键信息。


#### 召回片段 10

> # RAG
> ## 基于LangChain的RAG系统优化实践
> ### RAG商业化痛点分析
>
> 6.Not Extracted：关键信息提取的隐形痛点
> 答案在上下文里，却没被读出来
> 原因：
> 信噪比过低
> 解决方案：上下文压缩
> - 提纯：提炼与问题强相关的核心段落
> - 过滤：剔除亢余噪音，移除无关背景与干扰性描述
> - 增效：降低模型处理负荷，精准定位


#### 召回片段 11

> # RAG
> ## RAG应用评估技能和工具
> ### RAG评估的依据和指标
> #### 评估依据和指标
>
> | `context_precision` | 检索  | 上下文（context）+ 参考答案（reference_answer），或者问题（question）+ 上下文（context） | 上下文的关键信息位置是否靠前，或者上下文的关键信息所占比例 |


#### 召回片段 12

> # RAG
> ## RAG应用评估技能和工具
> ### 评估工具
> #### Ragas
> ##### 持续评估与优化的闭环
>
> 通过 RAGAS 的四大核心指标，我们可以：
> 1. 量化理解 RAG 应用在检索和生成环节的具体表现。
> 2. 诊断分析 指标间的协同关系和潜在的性能瓶颈。
> 3. 指导优化 遵循“检索优先、生成增强、协同调优”的系统性路径。
> 4. 设定目标 结合业务场景制定合理的性能阈值。
> 最终，RAG 应用的性能提升是一个持续迭代的过程。定期使用这些指标进行评估，结合用户反馈，不断调整优化策略，才能打造出真正高效、可靠的 RAG 系统。


---
