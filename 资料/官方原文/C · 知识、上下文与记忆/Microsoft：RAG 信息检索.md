**原文链接**　[Microsoft · RAG 信息检索](<https://learn.microsoft.com/zh-cn/azure/architecture/ai-ml/guide/rag/rag-information-retrieval>)

在检索增强生成（RAG）解决方案的上一步中，你已为各个分块生成了嵌入向量。 在此步骤中，将在向量数据库中生成索引并试验以确定最佳搜索。 本文介绍搜索索引的配置选项、搜索类型以及重新调整策略。

本文是系列文章的一部分。 阅读简介。

## 配置搜索索引

备注

本部分介绍 Foundry IQ（Azure AI 搜索）的具体建议。 如果使用其他存储区，请查看相应的文档以查找该服务的关键配置。

存储中的搜索索引为数据中的每个字段都设置了一个列。 搜索存储通常支持 非向量数据类型，例如字符串、布尔值、整数、单精度、双精度和日期时间。 它们还支持集合，例如单类型集合和 向量数据类型。 对于每一列，必须配置信息，例如数据类型以及字段是否可筛选、检索或搜索。

请考虑以下可以应用于矢量字段的矢量搜索配置：

- **矢量搜索算法：**矢量搜索算法搜索相对匹配项。 Foundry IQ 有一种穷举算法选项，称为详尽的 k 近邻（KNN），用于扫描整个矢量空间。 它还提供一种性能更优的算法选项，称为分层可导航小世界（HNSW），可执行近似最近邻（ANN）搜索。

- **相似性指标：** 该算法使用 相似性指标 来计算接近性。 Foundry IQ 中的指标类型包括余弦、点积和欧几里得。 如果在 Azure OpenAI 中使用嵌入模型，请选择余弦值。

- **参数 `efConstruction` ：** 在构造 HNSW 索引期间使用此参数。 它确定在索引期间与向量连接的最近邻居的数量。 `efConstruction` 值越大，索引的质量就越好。 但更大的值需要更多的时间、存储和计算。 对于大量区块，请将 `efConstruction` 值设置为更高。 对于少量区块，请将值设置为较低的值。 若要确定最佳值，请试验数据和预期查询。

- **参数 `efSearch` ：** 在查询期间使用此参数来设置搜索使用的最近的邻居数或类似区块数。

- **参数 `m` ：** 此参数是双向链接计数。 范围为 4 到 10。 较小的数字在结果中返回的噪声较少。

在 Foundry IQ 中，矢量配置封装在一个 `vectorSearch` 配置中。 配置向量列时，请引用该向量列的相应配置并设置维度数。 矢量列的维度属性表示嵌入模型生成的维度数。 例如，存储优化 *text-embedding-3-small* 模型生成 1,536 个维度。

## 选择搜索方法

在通过提示协调器对搜索存储运行查询时，请考虑以下几个因素：

- 要运行的搜索类型，如矢量、关键字或混合

- 是否要针对一个或多个列进行查询

- 是否要手动运行多个查询，例如关键字查询和矢量搜索

- 是否需要将查询分解为子查询

- 是否应在查询中使用筛选

提示业务流程协调程序可能会采用静态方法，也可能采用动态方法，根据提示的上下文线索组合使用各种方法。 以下部分介绍这些选项，帮助你找到适合工作负荷的方法。

### 搜索类型

搜索平台通常支持全文搜索和矢量搜索。 某些平台（如 Foundry IQ）支持混合搜索。

#### 矢量搜索

矢量搜索 比较矢量化查询（提示）和矢量字段之间的相似性。 有关详细信息，请参阅 为矢量搜索选择 Azure 服务。

重要

在嵌入查询之前，请运行对数据块执行的相同 清理操作。 例如，如果在嵌入区块中小写每个单词，请在嵌入之前将查询中的每个单词小写。

备注

可以针对同一查询中的多个向量字段运行矢量搜索。 在 Foundry IQ 中，这种做法被视为混合搜索。 有关详细信息，请参阅 混合搜索。

以下示例代码针对 contentVector 字段执行矢量搜索。

```
embedding = embedding_model.generate_embedding(
 chunk=str(pre_process.preprocess(query))
)

vector = RawVectorQuery(
 k=retrieve_num_of_documents,
 fields="contentVector",
 vector=embedding,
)

results = client.search(
 search_text=None,
 vector_queries=[vector],
 top=retrieve_num_of_documents,
 select=["title", "content", "summary"],
)

```

嵌入查询的代码首先预处理查询。 这个预处理应该是用来在嵌入之前对数据块进行预处理的相同代码。 必须使用嵌入区块的同一嵌入模型。

#### 全文搜索

全文搜索匹配存储在索引中的纯文本。 通常从查询中提取关键字，并在全文搜索中使用这些关键字对一个或多个索引列进行搜索。 您可以配置全文搜索，使其在任一字词或所有字词匹配时返回结果。

进行试验以确定要对其运行全文搜索的字段。 如 扩充阶段文章中所述，在内容具有类似语义含义但实体或关键字不同的情况下，应使用关键字和实体元数据字段进行全文搜索。 要考虑进行全文搜索的其他常见字段包括标题、摘要和区块文本。

以下示例代码针对标题、内容和摘要字段执行全文搜索。

```
formatted_search_results = []

results = client.search(
 search_text=query,
 top=retrieve_num_of_documents,
 select=["title", "content", "summary"],
)

formatted_search_results = format_results(results)

```

#### 混合搜索

Foundry IQ 支持包含一个或多个文本搜索和一个或多个矢量搜索的 混合查询 。 平台执行每个查询，获取中间结果，使用倒数排名融合对结果进行重新排名，并返回前 *N* 个结果。

可以在每个向量查询上设置一个 `weight` 控件，以控制其对 RRF 分数的影响。 默认权重为 1.0。 有关详细信息，请参阅 矢量权重。

以下示例代码执行全文搜索和两个加权矢量搜索。 Foundry IQ 并行运行所有查询，重新排序结果，并返回排名前 *retrieve_num_of_documents* 个结果。

```
embedding = embedding_model.generate_embedding(
 chunk=str(pre_process.preprocess(query))
)
vector1 = RawVectorQuery(
 k=retrieve_num_of_documents,
 fields="contentVector",
 vector=embedding,
 weight=2.0,
)
vector2 = RawVectorQuery(
 k=retrieve_num_of_documents,
 fields="questionVector",
 vector=embedding,
)

results = client.search(
 search_text=query,
 vector_queries=[vector1, vector2],
 top=retrieve_num_of_documents,
 select=["title", "content", "summary"],
)

```

#### 手动执行多个查询

可以手动运行多个查询，例如矢量搜索和关键字全文搜索。 可以聚合结果并手动对结果进行重新排名，然后返回排名靠前的结果。 对于手动多个查询，请考虑以下用例：

- 使用的搜索平台不支持混合搜索。 使用多个手动查询来运行自己的混合搜索。

- 你想要针对不同的查询运行全文搜索。 例如，可以从查询中提取关键字，并针对关键字元数据字段运行全文搜索。 然后，可以提取实体，并针对实体元数据字段运行查询。

- 你想要控制重新排序过程。

- 查询要求运行分解的子查询，以便从多个源检索基础数据。

备注

如果工作负荷需要复杂的多步骤查询，这些查询需要在运行时进行动态源选择或迭代优化，请考虑 使用代理 RAG。 在 agentic RAG 中，AI 代理会决定执行哪些检索、评估中间结果，并持续迭代，直到收集到足够的上下文。

### 查询翻译

查询翻译是 RAG 解决方案的信息检索阶段的可选步骤。 此步骤将查询转换为优化表单，以检索更好的结果。 查询翻译方法包括扩充、分解、重写和假设文档嵌入 (HyDE)。

#### 查询扩充

查询扩充是一个转换步骤，可简化查询、提高可用性并增强上下文。 如果查询较小或模糊，应考虑扩充。 例如，考虑查询“比较Microsoft的收入”。该查询不包括要比较的时间范围或时间单位，并且仅指定收益。 考虑一个改进版的查询，例如“比较微软公司在本年度与去年逐季度的利润和收入”。新查询清晰且具体。

扩充查询时，可以维护原始查询，但添加更多上下文。 请勿删除或更改原始查询，也不会更改查询的性质。

可以使用语言模型来扩充查询。 但您无法扩充所有查询。 如果有上下文，则可以将其传递给语言模型以增强查询。 如果没有上下文，则必须确定语言模型是否有可用于增强查询的信息。 例如，如果使用大型语言模型（如 GPT 模型），则可以确定有关查询的信息是否在 Internet 上随时可用。 如果是，可以使用模型来扩充查询。 否则，不要扩展查询。

在以下提示中，语言模型会扩展查询。 此提示包含有关查询何时具有上下文和没有上下文的示例。 有关详细信息，请参阅 RAG 试验加速器 GitHub 存储库。

```
Input Processing:

Analyze the input query to identify the core concept or topic.
Check whether the query provides context.
If context is provided, use it as the primary basis for augmentation and explanation.
If no context is provided, determine the likely domain or field, such as science, technology, history, or arts, based on the query.

Query Augmentation:

If context is provided:

Use the given context to frame the query more specifically.
Identify other aspects of the topic not covered in the provided context that enrich the explanation.

If no context is provided, expand the original query by adding the following elements, as applicable:

Include definitions about every word, such as adjective or noun, and the meaning of each keyword, concept, and phrase including synonyms and antonyms.
Include historical context or background information, if relevant.
Identify key components or subtopics within the main concept.
Request information about practical applications or real-world relevance.
Ask for comparisons with related concepts or alternatives, if applicable.
Inquire about current developments or future prospects in the field.

Other Guidelines:

Prioritize information from provided context when available.
Adapt your language to suit the complexity of the topic, but aim for clarity.
Define technical terms or jargon when they're first introduced.
Use examples to illustrate complex ideas when appropriate.
If the topic is evolving, mention that your information might not reflect the very latest developments.
For scientific or technical topics, briefly mention the level of scientific consensus if relevant.
Use Markdown formatting for better readability when appropriate.

Example Input-Output:

Example 1 (With provided context):

Input: "Explain the impact of the Gutenberg Press"
Context Provided: "The query is part of a discussion about revolutionary inventions in medieval Europe and their long-term effects on society and culture."
Augmented Query: "Explain the impact of the Gutenberg Press in the context of revolutionary inventions in medieval Europe. Cover its role in the spread of information, its effects on literacy and education, its influence on the Reformation, and its long-term impact on European society and culture. Compare it to other medieval inventions in terms of societal influence."

Example 2 (Without provided context):

Input: "Explain CRISPR technology"
Augmented Query: "Explain CRISPR technology in the context of genetic engineering and its potential applications in medicine and biotechnology. Cover its discovery, how it works at a molecular level, its current uses in research and therapy, ethical considerations surrounding its use, and potential future developments in the field."
Now, provide a comprehensive explanation based on the appropriate augmented query.

Context: {context}

Query: {query}

Augmented Query:

```

#### 分解

复杂的查询需要多个数据集合来为模型奠定基础。 例如，查询“电动汽车是如何运作的，它们与内燃机（ICE）车辆相比如何？”可能需要借助多个来源的基础数据。 一位消息人士可能会描述电动汽车的工作原理，另一个可能将它们与 ICE 车辆进行比较。

备注

本节所述的分解技术遵循由你在编排器中定义的固定流程。 业务流程协调程序决定是否在运行任何搜索之前分解查询，并且不会根据搜索返回的内容修改该决定。 如果工作负荷要求代理在运行时决定是否以及如何根据有关中间结果的原因分解查询，请参阅 Agentic RAG。

分解是将复杂查询分解为多个更小、更简单的子查询的过程。 独立运行每个分解的查询，并将所有已分解查询的顶级结果聚合为累积上下文。 然后运行原始查询，该查询将累积上下文传递给语言模型。

在运行任何搜索之前，应确定查询是否需要多个搜索。 如果需要多个子查询，则可以为所有查询运行手动多重查询。 使用语言模型确定是否建议多个子查询。

以下提示将查询分类为 *简单* 或 *复杂*。 有关详细信息，请参阅 RAG 试验加速器 GitHub 存储库。

```
Consider the given question to analyze and determine whether it falls into one of these categories:

1. Simple, factual question
 a. The question asks for a straightforward fact or piece of information.
 b. The answer can likely be found stated directly in a single passage of a relevant document.
 c. Breaking the question down further is unlikely to be beneficial.
 Examples: "What year did World War 2 end?", "What is the capital of France?", "What are the features of productX?"

2. Complex, multipart question
 a. The question has multiple distinct components or asks for information about several related topics.
 b. Different parts of the question likely need to be answered by separate passages or documents.
 c. Breaking the question down into subquestions for each component provides better results.
 d. The question is open-ended and likely to have a complex or nuanced answer.
 e. Answering the question might require synthesizing information from multiple sources.
 f. The question might not have a single definitive answer and could warrant analysis from multiple angles.
 Examples: "What were the key causes, major battles, and outcomes of the American Revolutionary War?", "How do electric cars work and how do they compare to gas-powered vehicles?"

Based on this rubric, does the given question fall under category 1 (simple) or category 2 (complex)? The output should be in strict JSON format. Ensure that the generated JSON is 100% structurally correct, with proper nesting, comma placement, and quotation marks. There shouldn't be a comma after the last element in the JSON.

Example output:
{
 "category": "simple"
}

```

还可以使用语言模型来分解复杂的查询。 以下提示将分解复杂的查询。 有关详细信息，请参阅 RAG 试验加速器 GitHub 存储库。

```
Analyze the following query:

For each query, follow these specific instructions:

- Expand the query to be clear, complete, fully qualified, and concise.
- Identify the main elements of the sentence, typically a subject, an action or relationship, and an object or complement. Determine which element is being asked about or emphasized (usually the unknown or focus of the question). Invert the sentence structure. Make the original object or complement the new subject. Transform the original subject into a descriptor or qualifier. Adjust the verb or relationship to fit the new structure.
- Break the query down into a set of subqueries that have clear, complete, fully qualified, concise, and self-contained propositions.
- Include another subquery by using one more rule: Identify the main subject and object. Swap their positions in the sentence. Adjust the wording to make the new sentence grammatically correct and meaningful. Ensure that the new sentence asks about the original subject.
- Express each idea or fact as a standalone statement that can be understood with the help of the given context.
- Break down the query into ordered subquestions, from least to most dependent.
- The most independent subquestion doesn't require or depend on the answer to any other subquestion or prior knowledge.
- Try having a complete subquestion that has all information only from the base query. There's no other context or information available.
- Separate complex ideas into multiple simpler propositions when appropriate.
- Decontextualize each proposition by adding necessary modifiers to nouns or entire sentences. Replace pronouns, such as it, he, she, they, this, and that, with the full name of the entities that they refer to.
- If you still need more questions, the subquestion isn't relevant and should be removed.

Provide your analysis in the following YAML format, and strictly adhere to the following structure. Don't output anything extra, including the language itself.

type: interdependent
queries:
- [First query or subquery]
- [Second query or subquery, if applicable]
- [Third query or subquery, if applicable]
- ...

Examples:

1. Query: "What is the capital of France?"
type: interdependent
queries:
 - What is the capital of France?

2. Query: "Who is the current CEO of the company that created the iPhone?"
type: interdependent
queries:
 - Which company created the iPhone?
 - Who is the current CEO of Apple? (identified in the previous question)

3. Query: "What is the population of New York City, and what is the tallest building in Tokyo?"
type: multiple_independent
queries:
 - What is the population of New York City?
 - What is the tallest building in Tokyo?

Now, analyze the following query:

{query}

```

#### 重写

输入查询可能不是检索基础数据的最佳格式。 可以使用语言模型重写查询并取得更好的结果。 重写查询以解决以下难题：

- 含糊
- 缺少关键字
- 不必要的单词
- 语义不明确

以下提示使用语言模型重写查询。 有关详细信息，请参阅 RAG 试验加速器 GitHub 存储库。

```
Rewrite the given query to optimize it for both keyword-based and semantic-similarity search methods. Follow these guidelines:

- Identify the core concepts and intent of the original query.
- Expand the query by including relevant synonyms, related terms, and alternate phrasings.
- Maintain the original meaning and intent of the query.
- Include specific keywords that are likely to appear in relevant documents.
- Incorporate natural language phrasing to capture semantic meaning.
- Include domain-specific terminology if it's applicable to the query's context.
- Ensure that the rewritten query covers both broad and specific aspects of the topic.
- Remove ambiguous or unnecessary words that might confuse the search.
- Combine all elements into a single, coherent paragraph that flows naturally.
- Aim for a balance between keyword richness and semantic clarity.

Provide the rewritten query as a single paragraph that incorporates various search aspects, such as keyword-focused, semantically focused, or domain-specific aspects.

query: {original_query}

```

#### HyDE 技术

HyDE 是 RAG 解决方案的替代信息检索技术。 HyDE 使用语言模型从查询生成答案，而不是将查询转换为嵌入内容，并使用这些嵌入项查找矢量数据库中最接近的匹配项。 这些答案被转换为嵌入式表示，用于查找最接近的匹配项。 此过程使 HyDE 能够运行答案到答案的嵌入相似性搜索。

### 将查询翻译合并到管道中

您可以使用多种查询翻译。 甚至可以结合使用这四种翻译。 下图显示了一个示例，说明如何将这些翻译整合到一个管道中。

此图显示了包含四个步骤的管道。 原始查询将传递到第一步，即查询扩充器。 查询扩充器输出原始查询和扩充查询。 增强后的查询被传递到第二步，即查询分解器。 查询分解器输出原始查询、扩充查询和四个分解查询。 被分解的查询将被传递到第三步。 第三步有一个框，显示“用于每个分解的查询”。 该框有三个子步骤：查询重写器、查询执行器和重新排序器。 步骤 3 的输出是原始查询、扩充查询、四个分解查询和累积上下文。 原始查询和累积上下文将传递到第四步。 第四步有三个子步骤：查询重写器、查询执行器和重新排序器。 步骤 4 的结果是最终结果。

该流水线包含以下步骤：

1. 可选的查询增强器步骤接收原始查询。 此步骤输出原始查询和扩充查询。

2. 扩充查询由可选查询分解器步骤接收。 此步骤输出原始查询、扩充查询和分解的查询。

3. 每个分解的查询执行三个子步骤。 所有分解的查询经过子步骤后，输出包括原始查询、扩充查询、分解查询和累积上下文。 累计上下文包括从所有经过子步骤的已分解查询中聚合的排名靠前的 *N* 个结果。 子步骤包括以下任务：

1. 可选的查询重写器将重写已分解的查询。
 2. 搜索索引处理重写的查询或原始查询。 它使用搜索类型（如矢量、全文、混合或手动多个）运行查询。 搜索索引还可以使用高级查询功能，例如 HyDE。
 3. 结果已重新排序。 排名靠前的 *N* 个重新排序结果将添加到累积上下文中。

4. 原始查询以及累积的上下文会经历与每个分解查询相同的三个子步骤。 但只有一个查询会完成这些步骤，调用方会收到排名靠前 *N* 个结果。

### 在查询中传递图像

某些多模式模型（如 GPT-4V 和 GPT-4o）可以解释图像。 如果使用这些模型，可以避免对图像进行分块，并将图像作为提示的一部分传递给多模式模型。 你应该进行实验来确定此方法与在传递和不传递额外上下文的情况下对图像进行分块相比的表现如何。 还应比较成本差异并执行成本效益分析。

另一种方法是在分块或增强阶段使用 Azure 内容理解 生成图像的丰富文本描述。 Azure内容理解文档分析器可检测文档中的数字（图表、图表和图片），并生成详细的文本说明。 `prebuilt-documentSearch` 分析器提供带有结构化输出的图示描述（图表使用 Chart.js 语法，图示使用 Mermaid 语法），你可以对其建立索引并进行搜索。 此方法可避免在推理时传递原始图像，并使视觉内容可通过基于文本的查询和矢量查询进行搜索。 有关详细信息，请参阅 内容理解预生成分析器。

### 筛选查询

若要筛选查询，可以使用配置为可筛选的搜索存储中的字段。 对于使用这些字段的查询，可考虑筛选关键字和实体，以帮助缩小结果范围。 使用筛选来消除不相关的数据。 仅从索引中检索满足特定条件的数据。 这种做法可提高查询的整体性能，并提供更相关的结果。 若要确定筛选是否有利于方案，请运行试验和测试。 考虑像没有关键字或者有不准确关键字、缩写或首字母缩略词的查询等因素。

### 权重字段

在 Foundry IQ 中，可以加权字段以基于条件影响结果排名。

备注

本部分介绍 Foundry IQ 加权功能。 如果使用其他数据平台，请研究该平台的加权功能。

Foundry IQ 支持计分概要文件，其中包含加权字段的参数和数值数据的函数。 计分概要文件仅适用于非矢量字段。 对矢量和混合搜索的支持处于预览状态。 可以在索引上创建多个计分概要文件，并且可以选择在每个查询中使用一个。

权重的字段取决于查询类型和用例。 例如，如果查询是以关键字为中心的，比如“Microsoft 总部在哪里？”，你需要一个给实体或关键字字段更高权重的计分概要文件。 可以将不同的配置文件用于不同的用户，允许用户选择其关注的重点，或根据应用程序选择配置文件。

在生产系统中，应仅维护在生产环境中实际使用的配置文件。

### 使用重新排序

检索优化召回率，返回尽可能多的潜在相关区块。 但大范围召回通常会包含一些相关性不高的内容片段。 如果将那些稍微相关的区块传递给语言模型，则使用干扰淡化上下文，并面临不准确或无重点响应的风险。 重排序以精确率为优化目标，对检索得到的候选结果重新排序，使最相关的内容块优先呈现。

如果不进行重排序，就完全依赖检索得分。 矢量相似性度量值（如余弦距离捕获一般语义相关性）但不会评估特定区块是否实际回答查询。 关键字分数按术语频率排名，不考虑语义含义。 重排序能够提供一种更深层、面向查询的评估方式，从而弥补这些不足。

Caution

重排序比标准搜索、向量搜索或混合搜索会给您的搜索流程带来更高的延迟。 无论是使用语言模型、跨编码器还是语义排名，每个重新调用方法都需要在初始搜索完成后进行额外的处理。 将这种新增延迟纳入设计考量，尤其是对于延迟敏感型工作负载。

在以下情况下，建议重新排序：

- **你执行了混合搜索或多次搜索。** 组合矢量搜索和关键字搜索时，每个搜索都会生成自己的排名。 重新排序提供跨结果集的统一排序。

- **你特意检索了一个规模很大的候选集。** 当检索更多候选项（例如，前 50 个而不是前 10 个）以提高召回率时，重新排序有助于筛选出相关性最高的子集。

- **索引包含各种内容。** 当索引包含不同结构、长度或主题的文档时，初始检索分数可能无法直接比较。 重排序器可在这些变体之间统一相关性。

- **准确性比方案中的延迟更重要。** 重排序会增加处理时间。 当答案质量的提升足以证明在你的使用场景中增加的延迟是值得的时，请使用它。

在管道中可以使用不止一种方法。 例如，可以使用倒数排序融合（Reciprocal Rank Fusion）合并来自多种搜索类型的结果，然后再使用交叉编码器对合并后的结果集重新排序。 以下各节介绍了常见的重新调整方法。

重要

你的重排序方法会影响 RAG 解决方案中每个查询的质量和成本。 在采用生产策略之前，请彻底比较这些方法与测试查询。 对相关性指标和延迟进行基准测试，以便为工作负荷找到适当的平衡点。

#### 交叉编码器重新排名

跨编码器将查询和候选区块作为单个输入对，并生成相关性分数。 与独立对查询和区块进行编码的双编码器不同，交叉编码器捕获两个文本之间的完全交互。 这种完全交互方法以更高的延迟成本产生更高的准确度。

交叉编码器很适合用于重排序，因为候选集在检索阶段已经被缩小了。 对数十个候选项运行交叉编码器是可行的，但对整个语料库运行交叉编码器则不可行。 选择跨编码器模型时，请考虑模型大小和延迟。 像 `ms-marco-MiniLM-L6-v2` 这样的小型模型速度更快，但准确性较低。 较大的模型，例如 `ms-marco-MiniLM-L12-v2` ，以增加推理时间为代价提供更好的相关性分数。 如果你的领域使用专业术语，请考虑根据自己的查询-文档对微调交叉编码器。

交叉编码器分数是相对的，而不是绝对的。 用它们来排序，而不是进行阈值处理。 如果需要相关性阈值，请根据测试数据根据经验建立它。

以下示例使用来自 Hugging Face 的交叉编码器对检索到的文本块进行重新排序：

```
from sentence_transformers import CrossEncoder
import numpy as np

model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L12-v2")

pairs = [[query, chunk] for chunk in retrieved_chunks]
scores = model.predict(pairs)
scores = np.asarray(scores)

ranked_indices = scores.argsort()[::-1][:retrieve_num_of_documents]
reranked_chunks = [retrieved_chunks[i] for i in ranked_indices]

```

#### 语言模型重新排序

可以使用语言模型对候选项进行评分和重新排序。 此方法将查询和每个候选项发送到语言模型，并提示模型评估相关性。 模型返回相关性分数或排名列表。

语言模型重新调整很灵活，因为你可以自定义提示来捕获特定于域的相关性条件、应用定性推理或评估复杂的多重相关性。 它每次调用的成本也高于交叉编码器，因此，只有在交叉编码器无法提供足够准确性，或者你需要推理某个文本块为何相关时，才应使用它。

使用语言模型重新调整时，请考虑以下事项：

- **尽可能批量处理。** 某些语言模型 API 支持在单个请求中发送多个查询-区块对。 批处理可降低往返开销。

- **设置词元预算。** 较长的文本块会消耗输入词元和输出词元。 在将区块发送到模型之前截断或汇总过长区块。

- **验证分数。** 语言模型偶尔会输出意外值。 使用返回的分数进行排序之前，先以编程方式分析和验证返回的分数。

以下示例提示词会对结果重新排序。 有关详细信息，请参阅 RAG 试验加速器。

```
Each document in the following list has a number next to it along with a summary
of the document. A question is also provided.
Respond with the numbers of the documents that you should consult to answer the
question, in order of relevance, and the relevance score as a JSON string based
on the schema section. The relevance score is a number from 1 to 10 based on how
relevant you think the document is to the question.
Output only valid JSON with no surrounding text.
Only include documents that are relevant to the question.
Return at most 5 documents.

Document 1:
<content of document 1>
Document 2:
<content of document 2>

Question: <user query>

schema:
{
 "documents": {
 "document_<number>": "Relevance"

```

#### 倒数排序融合

倒数排名融合 (RRF) 是一种无需评分即可将不同搜索方法生成的排序结果列表进行合并的方法。 它不依赖每次搜索的绝对分数。 而是使用每个结果的排序位置。 多个列表的结果公式为：

$$ \text{RRF}（d） = \sum_{r \in R} \frac{1}{c + r（d）} $$

在此公式中，$R$ 是一组排名列表，$r（d）$ 是给定列表中的文档$d$ 的排名，而 $c$ 是一个常量（通常为 60），可减轻单个列表中的高排名的影响。

当你合并产生本质上不同分数分布的搜索的结果（例如 BM25 关键字搜索和余弦相似性矢量搜索）时，RRF 非常有用。 由于 RRF 仅使用排名位置，因此跨搜索类型的原始分数不兼容并不是问题。 RRF 具有轻量级特性，且引入的延迟可以忽略不计，这使其成为在采用成本更高的基于模型的重新排序器之前，一个实用的第一阶段重新排序器。

在运行 混合查询时，Foundry IQ 会自动使用 RRF。 如果你在混合搜索之外手动执行多个查询，请自行实现 RRF 来合并结果，然后再应用二级重新排序器。

#### 语义排名

Foundry IQ 提供内置的 语义排名 功能。 语义排名使用从Microsoft 必应改编的深度学习模型来提升与语义上最相关的结果。 若要使用它，请在索引上配置语义排名并在查询中设置 `queryType=semantic` 。

语义排序在初始 BM25 或混合搜索之后，作为第二阶段的重新排序步骤发挥作用。 它从初始排名中获取前 50 个结果，根据你配置的字段汇总每个文档的内容（标题、关键字和内容），然后使用语言理解模型重新对每个结果进行评分，以便与查询进行语义相关性。 重新评分后的结果包括一个范围为 0 到 4 的 `@search.rerankerScore`，其中 4 表示相关性最高。

除了重新调整，语义排名还提供另外两项功能：

- **语义标题和突出显示。** 该模型从最能汇总内容的文档中提取逐字句子和短语，并突出显示关键段落。 可以在搜索结果页上呈现这些标题。

- **语义答案。** 当查询类似于问题和文档包含类似答案的文本时，模型将返回从文档中提取的直接答案。

有关详细信息，请参阅 语义排名器的工作原理。

#### 非 Microsoft 重排序 API

非 Microsoft 的重排序 API（例如 Cohere Rerank）提供托管式交叉编码器重排序模型。 您向 API 发送查询和文档列表，API 会返回重排序结果及其相关性分数。 使用这些服务时，无需托管或管理自己的重新调整模型。

评估非 Microsoft API 与您的领域的相关性、其定价模式及其延迟。 还要评估安全性和符合性要求是否允许将文档内容发送到外部服务。

#### 设计重排序流程

在实际应用中，通常会在一个流水线中结合使用多种重排序策略。 常见模式涉及四个步骤：

1. **广泛检索。** 运行一个或多个搜索（矢量、关键字、混合）并检索大型候选集（例如前 50 名）。

2. **合并结果。** 如果运行了多个搜索，请使用 RRF 合并结果集。

3. **使用基于模型的重排序器进行重排序。** 通过跨编码器、语义排名或语言模型传递合并的结果，以生成优化排序。

4. **截断。** 仅保留前 *N* 个重新调整区块（例如前 5 个或前 10 个），并将其传递给语言模型进行生成。

优化管道时，请考虑以下参数：

- **候选集大小。** 更大的候选集会给重排器提供更多可处理的内容，但也会增加延迟和成本。 从中等大小（20-50）开始，并根据评估指标进行调整。

- **重新排序器模型选择。** 选择平衡方案准确性和延迟的模型。 根据测试查询对多个模型进行基准测试。

- **最后的前 *N* 名。** 传递给语言模型的区块数会影响令牌成本和响应质量。 使用较少的区块可降低成本和干扰。 使用更多区块可以减少缺少相关信息的可能性。 使用评估指标找到正确的平衡点。

### 考虑其他搜索指南

实现搜索解决方案时，请考虑以下常规指南：

- 返回搜索结果中的标题、摘要、来源和未经清洗的原始内容字段。

- 提前确定是否需要将查询分解为子查询。

- 对多个字段运行矢量和文本查询。 收到查询时，不知道矢量搜索还是文本搜索更好。 你不知道矢量搜索或关键字搜索应搜索的理想字段。 可以搜索多个字段（可能有多个查询），重新检索结果，并返回得分最高的结果。

- 筛选关键字和实体字段以缩小结果范围。

- 将关键字与矢量搜索一起使用。 关键字将结果筛选为较小的子集。 矢量存储可针对该子集查找最佳匹配项。

## 使用 Foundry IQ 知识库和 Work IQ 扩展检索

本文中的搜索方法侧重于你直接建立索引并管理的数据。 Microsoft还提供托管智能层，可将检索扩展到更广泛的组织数据。 本节中的 Foundry IQ 示例使用预览 API。 有关正式版和预览版功能的细分，请参阅 将智能体检索代码迁移到最新版本。

### Foundry IQ 知识库

Foundry IQ 是一个托管知识层，用于跨Azure Blob 存储、SharePoint、OneLake 和公共 Web 源将代理连接到企业数据。 它自动执行分块、嵌入生成和权限强制。 其代理检索引擎将复杂的查询分解为子查询，并行运行它们，并重新计算结果，类似于本文前面所述的 分解 和 重新调用 技术，但作为一项服务进行管理。

以下示例从 Foundry 代理查询 Foundry IQ 知识库：

```
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, MCPTool
from azure.identity import DefaultAzureCredential

# Provide agent configuration details
mcp_endpoint = "{search_service_endpoint}/knowledgebases/{knowledge_base_name}/mcp?api-version=2025-11-01-preview"
project_connection_id = "{project_connection_id}"
project_endpoint = "{project_endpoint}"
instructions = "{instructions}"

# Create project client
project_client = AIProjectClient(
 endpoint=project_endpoint,
 credential=DefaultAzureCredential()
)

# Create MCP tool with knowledge base connection
mcp_kb_tool = MCPTool(
 server_label="knowledge-base",
 server_url=mcp_endpoint,
 require_approval="never",
 allowed_tools=["knowledge_base_retrieve"],
 project_connection_id=project_connection_id
)

# Create agent with MCP tool
agent = project_client.agents.create_version(
 agent_name="{agent_name}",
 definition=PromptAgentDefinition(
 model="{deployed_LLM}",
 instructions=instructions,
 tools=[mcp_kb_tool]
 )
)

```

### Work IQ

工作 IQ 通过 CLI 和模型上下文协议 （MCP） 服务器公开智能 Microsoft 365 Copilot 副驾驶®数据，例如电子邮件、会议、文档和 Teams 消息。 有关支持要求，请参阅 Work IQ CLI 可支持性。 当您的 RAG 解决方案需要来自未纳入搜索索引的协作类数据源的提供依据数据时，请使用它。

```
# Retrieve meeting context to ground an agent response
workiq ask -q "What requirements were shared about the authentication feature for the customer portal?"

```

Work IQ 还可以作为 MCP 服务器运行，供 AI 助手在开发过程中结合上下文进行查询。 它尊重用户级权限，并且不存储数据。

可以将 Foundry IQ 和 Work IQ 一起使用，将检索阶段扩展到单个搜索索引无法访问的数据。

## 评估搜索结果

在准备阶段，收集了测试查询和测试文档信息。 可以使用在该阶段收集的以下信息来评估搜索结果。

- 查询：示例查询
- 上下文：用于处理示例查询的测试文档中所有文本的集合

若要评估搜索解决方案，可以使用以下成熟的检索评估方法：

- **K 的精度：** 在搜索结果总数中正确识别的相关项的百分比。 此指标侧重于搜索结果的准确性。

- **K 召回：** 在可能的相对项目总数中，排名靠前的 *K* 个项目中相关项目的百分比。 此指标侧重于搜索结果覆盖率。

- **平均互惠排名（MRR）：** 排名搜索结果中第一个相关答案的倒数名次的平均值。 此指标侧重于搜索结果中出现第一个相关结果的位置。

应测试阳性和负面示例。 对于正示例，你希望指标尽可能接近 1。 对于负示例，在数据无法回应查询的情况下，应当使指标尽可能接近 0。 应测试所有测试查询。 平均正查询结果和负查询结果，以了解搜索结果在聚合中的行为方式。
