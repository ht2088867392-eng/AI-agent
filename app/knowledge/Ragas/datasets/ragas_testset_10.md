# Ragas 测试集（10 题）

CSV 包含问题和参考答案。评测脚本从 JSON 读取题目。以下参考上下文用于核对题目，运行时的实际检索结果由评测脚本记录。

全部题目均能根据知识库作答。其中 2 题保留了旧版的题目和答案，可单独与旧结果对照。整套测试集的均分请按新版本重新建立基线。

## 1. 用摘要索引做 RAG 时，检索命中的摘要会直接交给模型作答吗？按笔记里的流程说明怎么处理。

**流程**。当前向量库缺少原建库流程题所需的证据，改用已经入库的摘要索引流程。

先用摘要向量检索到相关摘要，再根据摘要回溯到原始文本块，将原始文本块作为上下文交给模型。

来源为 AI应用开发学习知识点.md 第 292–295 行。

> 基本思路：
> - 让LLM为每个块生成summary，并作为embedding存到summary database中
> - 在检索时，通过summary database找到最相关的summary，再回溯到原始文档中去
> - 将原始文本块作为上下文发送给LLM以获取答案

## 2. 我把文档切得很碎，检索时又只取少量结果。为什么可能漏掉关键前提？如果用 LangChain 的 RecursiveCharacterTextSplitter，默认会按什么顺序尝试切分？

**跨文档应用**。把宽泛的分块原因题换成结合上下文缺失和切分器行为的跨文档题。

小块携带的上下文较少，Top-K 又较小时，关键前提可能落在未召回的块中。默认递归切分依次尝试两个换行、一个换行、空格，最后按单个字符切分。

来源为 AI应用开发学习知识点.md 第 701–703 行。

> #### 评估选择合适的知识块大小
> 在将外部知识特别是文档进行向量化存储时，都会使用 chunk_size 这个决定把原始知识分割成多大块（ Chunk）的简单参数，而知识块也是后面从向量库中检索上下文知识的基本单位。因此chunk_size 在很大程度上会影响后面的检索与响应质量。
> （ 1） chunk_size 越小，产生的知识块越多、粒度越小。尽管知识块越小，语义越精确，但是风险是携带的上下文越少，可能导致需要的重要信息不出现在检索出的顶部知识块中（特别是当 top_K 比较小时）。

来源为 Langchain.md 第 341–344 行。

> 文档转换器-切割
> LangChain为此也提供了很多现成的分割器：
> CharacterTextSplitter（单一切割器）：   基于字符(默认为"\n\n")进行切割，并通过字符数量来测量文本块的大小。使用chunk_size属性可设置文本块的大小，使用chunk_overlap 属性设置文本块之间的最大重叠。
> RecursiveCharacterTextSplitter（递归切割器）：默认依次尝试 `\n\n`、`\n`、空格、单个字符：先尽量保留完整段落，太长时再逐级细分。普通文档和 RAG 切块通常更适合先用它；也可通过 `from_language` 使用适合 Python 等编程语言的分隔符。  在前面我们已经了解过，除了自然语言，它也支持对特定的编程语言(‘JavaScript’、‘cpp’、‘go’、‘java’ 、‘php’、‘python’等等)的代码进行切割。[RecursiveCharacterTextSplitter]( https://reference.langchain.com/python/langchain-text-splitters/character/RecursiveCharacterTextSplitter?utm_source=openai)

## 3. 多个命中的小块都属于同一节，但单看命中的片段容易漏掉前提。按笔记里的父子索引方案，检索时用哪一级块，生成时传什么给模型？

**场景应用**。把抽象定义改为带触发条件的场景题。

用较小的叶子块建立索引并检索。多个命中叶子块指向同一父块时，可用这个父块替换它们，将更完整的父块上下文交给模型。

来源为 AI应用开发学习知识点.md 第 316–319 行。

> 父子索引-基本思路：
> 1. 文档被分割成一个层级化的块结构，随后用最小的叶子块进行索引
> 2. 在检索过程中检索出top-k个叶子块
> 3. 如果存在n个叶子块都指向同一个更大的父块，那么我们就用这个父块来替换这些子块，并将父块送入大模型用于生成答案。

## 4. 全文检索和向量检索主要有什么区别？

**概念对比**。保留两种检索机制的对比题作为回归样本。

全文检索主要依靠词或短语匹配及统计特征，匹配过程较易解释；向量检索通过向量相似度匹配语义，能够匹配措辞不同但含义相近的内容。

来源为 混合检索.md 第 9–15 行。

> 区别
> 全文检索：
>     停留在词级或短语级匹配，依赖显式关键词的精确或模糊匹配（如通配符、模糊查询），无法理解语义的深层关联。例如，查询 “计算机” 和 “电脑” 会被视为不同查询词，除非显式配置同义词库。基于关键词的统计特征（词频、逆文档频率、位置权重等），通过数学公式计算匹配度，如BM25、TF-IDF等算法，得分计算过程透明。
> 基于词向量的相似度检索：
>     基于语义级理解，能捕捉文本的深层语义关联（如同义词、上下文歧义、逻辑推理）。例如，查询 “如何修复笔记本故障” 和文档 “电脑主板维修指南” 会因语义相似被判定为高相关，无需显式配置规则。向量是语义的黑盒表征，相似度计算结果难以直观解释.
>
> 全文检索基于关键词的统计匹配，侧重精确性和可解释性；大模型相似度基于语义向量的空间距离，侧重语义理解和泛化能力。

## 5. BM25 和向量相似度的分数不在一个尺度上。为什么直接加权可能有问题？如果两路分数难以校准，RRF 依据什么融合结果？

**方法辨析**。把原参考答案中题目未要求的权重调参替换为明确提问的 RRF 融合依据。

两路分数的取值范围和分布可能不同，直接加权相加可能让一路占主导。RRF（倒数排名融合）依据各路结果中的名次合并结果。

来源为 混合检索.md 第 26–27 行。

> 归一化处理：
> BM25 分数和向量相似度的取值范围、分布可能不同，直接相加容易让其中一路占主导。加权融合前，可以分别对两路分数做归一化，以减小尺度差异。

来源为 混合检索.md 第 31–34 行。

> 设 `α` 为 BM25 权重，`α ∈ [0, 1]`：
> `score(d) = α × bm25_score_norm(d) + (1 - α) × vector_score_norm(d)`
> `α` 越大，BM25 的影响越大。权重没有通用的固定默认值，应在验证集上调参，并根据目标选择 Recall@k、MRR 或 nDCG@k 等指标评估。
> 如果两路原始分数难以校准，也可以考虑 RRF（倒数排名融合），按排名而不是原始分数合并结果。

## 6. HNSW 查询时把 efSearch 调大，召回和查询延迟通常会怎么变？

**参数权衡**。把混合检索重排流程题换成向量索引参数题，扩大检索主题覆盖。

调大 efSearch 会扩大搜索时的候选范围，通常能提高召回率，也会增加查询延迟。

来源为 向量检索算法.md 第 47–49 行。

> 3.  efSearch（搜索时候选队列大小） 
> 	*作用:* 在搜索期间，维护的动态候选列表大小。这是最重要的查询时参数。
> 	*影响*: 较高的 efSearch 值会探素更广泛的路径，显著提高搜索精度(召回率)，但也会增加查询延迟。

## 7. LlamaIndex 的索引已用笔记中的默认本地存储方式持久化。程序重启后，如何从磁盘加载这个索引？

**流程**。用可核对的索引恢复流程替换 LangChain 组件职责背诵题。

先用 StorageContext.from_defaults(persist_dir=存储目录) 恢复存储上下文，再将它传给 load_index_from_storage，并传入嵌入模型。

来源为 Llamalndex框架.md 第 144–151 行。

>     # 持久化到磁盘  
>     index.storage_context.persist(persist_dir=PERSIST_DIR)  
> else:  
>     # 如果存储目录已存在，则直接加载  
>     print("从磁盘加载已有索引...")  
>     storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)  
>     # 指定嵌入模型  
>     index = load_index_from_storage(storage_context, embed_model=embed_model)  

## 8. LangChain 的 PromptTemplate 和 ChatPromptTemplate 分别适合什么用途？

**概念对比**。保留两种提示模板的对比题作为回归样本。

PromptTemplate 用于构建含变量占位符的字符串提示词；ChatPromptTemplate 用于组合不同角色的消息模板，并将其传给聊天模型。

来源为 Langchain.md 第 54–62 行。

> ### 常见提示词模板
> #### 1.1.1 LLM提示模板 
> PromptTemplate:常用的String提示模板
> ```
> # 字符串提示词模板 {text} 占位符，通过text变量动态设置提示词内容
> # prompt = PromptTemplate(template="你是一个翻译助手，请下面内容翻译成{language}:{text}")
> prompt = PromptTemplare.from_template("你是一个翻译助手，请下面内容翻译成{language}:{text}")
> # 输入参数内容，构建真正的提示词
> fact_prompt = prompt.format(language="中文", text="I am a programmer")

来源为 Langchain.md 第 88–97 行。

> #### 1.1.2 聊天提示模板
> ChatPromptTemplate: 常用的Chat提示模板，用于组合各种角色的消息模板，传入聊天模型。
> ```
> from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate, AIMessagePromptTemplate
> # 设置对话提示词模板，设置角色  
> prompt = ChatPromptTemplate.from_messages([  
>     # ("system", "你是一个翻译助手，请将以下内容翻译成{language}"),  
>     SystemMessagePromptTemplate.from_template("你是一个翻译助手，请将以下内容翻译成{language}"),  
>     # ("human", "{text}"),  
>     HumanMessagePromptTemplate.from_template("{text}")  

## 9. FastAPI 的商品创建接口有两条请求体约束：价格大于 0，商品描述最多 300 字符。在 Pydantic 模型中分别怎么设置？

**场景应用**。用可精确核对的请求体验证题替换特定客服提示词的复述题。

在请求体模型中，用 Field(..., gt=0) 约束必填的 price，用 Field(None, max_length=300) 约束 description 的最大长度。

来源为 FastAPI 框架入门.md 第 229–241 行。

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

## 10. 召回片段没覆盖参考答案中的关键条件，模型还补了上下文里没有的细节。用 Ragas 的哪两项指标分别检查这两个问题？

**故障诊断**。把开放式排查题改为两个症状与指标一一对应的诊断题。

用 Context Recall 检查检索上下文是否覆盖参考答案中的关键条件，用 Faithfulness 检查生成的细节是否得到检索上下文支持。

来源为 AI应用开发学习知识点.md 第 488–493 行。

> | 指标                  | 归属  | 相关评估输入                                                            | 含义                            |
> | ------------------- | --- | ----------------------------------------------------------------- | ----------------------------- |
> | `context_recall`    | 检索  | 上下文（context）、参考答案（reference_answer）                               | 上下文中覆盖用户问题所需关键信息的比例           |
> | `context_precision` | 检索  | 上下文（context）+ 参考答案（reference_answer），或者问题（question）+ 上下文（context） | 上下文的关键信息位置是否靠前，或者上下文的关键信息所占比例 |
> | `faithfulness`      | 响应  | 答案（answer）、上下文（context）                                           | 生成的答案是否完全基于提供的上下文信息           |
> | `answer_relevancy`  | 响应  | 答案（answer）、问题（question）                                           | 生成的答案是否直接、清晰地回答了用户原始的查询问题     |
