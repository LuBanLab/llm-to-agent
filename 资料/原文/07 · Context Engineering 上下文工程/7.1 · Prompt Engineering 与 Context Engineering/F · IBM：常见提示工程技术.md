**原文链接**　[IBM Think · 常见提示工程技术](<https://www.ibm.com/cn-zh/think/topics/prompt-engineering-techniques>)

提示工程技术是设计和构建提供给 AI 模型（尤其是像 OpenAI 的 GPT-4、Google Gemini 或 IBM® Granite 这样的大型语言模型）的提示、输入查询或指令的策略。这些技术旨在引导生成式 AI 系统产生准确、相关且符合上下文的响应，使用户能够有效地实现所需的输出。

大语言模型基于先进的机器学习算法构建，能够理解并生成类似人类的文本。提示工程利用这一能力，通过精心设计的输入，帮助模型更精确地执行总结、翻译、创意写作或解决问题等复杂任务。通过尝试不同的提示结构，用户可以影响 LLM 的行为，从而在各种应用中优化其性能。

随着生成式 AI 在各个领域继续发挥关键作用，了解提示工程技术对于充分发挥其潜力并高效地调整 AI 模型以满足特定需求至关重要。

## 了解提示

提示是提供给 AI 模型（如大型语言模型）的输入文本或查询，用于生成响应。它作为引导模型行为的主要机制，定义任务并为互动设定上下文。提示的设计显著影响输出的质量和相关性，因此选择适合特定任务的提示类型至关重要。

为了从 AI 模型中获得最佳的结果，必须了解各种提示的构建方式，以适应不同的任务和目标。提示有三种主要的构建方式：直接指令、开放式指令和特定于任务的指令。

**直接指令**是清晰而具体的命令，明确告诉 AI 要做什么。这些提示适用于用户对输出有明确期望的简单任务。**直接提示**依赖于模型解析明确指令并生成与命令非常一致的响应的能力。指令越详细，输出就越有可能满足预期。

示例：
 Write a poem about nature.

在此示例中，AI 知道确切的格式*[一首诗]*和主题*[自然]*，从而生成文本。

**开放式指令**限制较少，鼓励 AI 探索更广泛的想法，或提供创造性和解释性响应。这些提示适用于头脑风暴、讲故事或探索性讨论，用户重视输出的多样性和独创性。**开放式提示**利用模型的生成能力，而不会施加限制。该模型依赖其训练数据来推断对提示的最佳处理方式，这可能会产生多样化或意想不到的结果。

示例：
 Tell me about the universe.

在此示例中，AI 可以自由地决定要讨论宇宙的哪些方面，例如宇宙的*起源、结构或科学理论*。

**特定任务指令**是为精确的、以目标为导向的任务而设计的，如翻译、摘要或计算。这些提示通常设计得清晰明了，并且可以包含额外的上下文或示例以确保准确的响应。**特定任务提示**利用模型对专门任务的理解。它们可以结合高级提示技术，如少样本提示（提供示例）或零样本提示（不提供示例，但依赖模型的预训练知识）。

示例：
 Translate this text into French: ‘Hello.’

模型理解语言翻译任务和具体的输入文本，使其能够产生期望的输出：“Bonjour”。

通过了解这些提示类型及其背后的技术细节，用户可以精心设计提示，有效引导 AI 模型，优化响应的质量和相关性。

## 提示工程关键技术

为了最大限度地提高 AI 模型的有效性，提示工程采用了针对不同任务和目标的各种技术。以下是几种关键技术，每种技术都通过设计用于实现特定结果的提示来解释。

为了展示各种提示工程技术的有效性，我们以一个单一任务作为中心用例：解释气候变化。任务框架如下：
 Explain the concept of climate change, its causes, and its effects in a way that is accessible to a general audience.

每种技术以不同的方式完成任务，提供不同程度的指导、复杂性和方法。下面，我们探讨如何将这些技术应用于这个用例，设计的提示旨在突出它们的独特能力。

#### 零样本提示

零样本提示要求模型在没有任何先前示例或指导的情况下执行任务。它完全依赖于 AI 的预训练知识来解释和响应提示。[1]

示例提示：
 Explain the concept of climate change, its causes, and its effects in simple terms.

模型没有获得任何先前的示例或额外的上下文，必须完全依赖其预训练知识来生成输出。

#### 少样本提示

少样本提示包括提示中的少量示例，以向模型演示任务。这种方法有助于模型更好地理解上下文和预期输出。[2]

示例提示：
 Here are some examples of how to explain complex topics:

- Topic: Photosynthesis
 - Explanation: Photosynthesis is the process by which plants convert sunlight, water, and carbon dioxide into energy and oxygen.
 - Topic: Gravity
 - Explanation: Gravity is the force that pulls objects toward each other, like how the Earth pulls us to its surface.

Now explain: Climate Change.

通过提供一些解释其他主题的示例，引导模型了解对气候变化解释所期望的语气和简单程度。

#### 思维链（CoT）提示

CoT 提示鼓励模型逐步推理问题，将问题分解成更小的部分，从而得出合乎逻辑的结论。 [3]

示例提示：
 Step 1: Define what climate change is.
 Step 2: Explain the causes of climate change.
 Step 3: Describe its effects on the planet.

Now, follow these steps to explain climate change.

鼓励模型逐步思考，将解释分解为较小的逻辑部分，提高清晰度。

#### 元提示

元提示涉及要求模型生成或完善自己的提示，以更好地执行任务。这种技术可以通过利用模型的自我指导能力来提高输出质量。[4]

示例提示：
 Create a prompt that will help you explain climate change, its causes, and its effects in simple terms

在尝试解释主题之前，该模型会生成自己的提示，从而有可能提高输出的相关性和质量。

#### 自洽性

自洽性使用模型中的多个独立生成来识别最连贯或最准确的响应。它对于需要推理或解释的任务特别有用。[5]

示例提示：
 Provide three different explanations of climate change, its causes, and its effects. Then identify the most coherent and clear explanation

该模型产生多个独立的响应，并选择最一致或最连贯的响应作为最终输出。

#### 生成知识提示

这种技术要求模型在处理主要任务之前生成背景知识，增强其产生有根据和准确回应的能力。[6]

示例提示：
 Before explaining climate change, first list the key scientific principles related to it. Once done, use these principles to explain the concept, its causes, and its effects.

模型首先生成背景知识（例如，温室气体、全球变暖），以提供更有根据的解释。

#### 提示链

提示链涉及将多个提示链接在一起，其中一个提示的输出作为下一个提示的输入。这种技术适用于多步骤过程。

示例提示：
 What is climate change? Provide a brief definition.

根据之前的响应，提出下一个提示：
 What are the primary causes of climate change?

根据之前的响应，提出下一个提示：
 What are the effects of climate change on the environment and human life?

任务被分解为一系列较小的提示，每个步骤的输出都为下一步提供输入，以获得更结构化的解释。

#### 思维树提示

思维树提示鼓励模型在得出最终输出之前探索多种推理或想法的分支。[7][8]

示例提示：
 List three possible ways to explain climate change to a general audience. For each method, describe its advantages and disadvantages. Then choose the best explanation and elaborate on it

模型探索多种解释方法，并选择最有效的一种，提供全面的输出。

#### 检索增强生成 (RAG)

检索增强生成 (RAG) 将外部信息检索与生成式 AI 相结合，根据最新或特定领域的知识生成响应。[9]

示例提示：
 Using the global temperature datasets from NASA GISS (GISTEMP) dataset on climate science, explain climate change, its causes, and its effects in simple terms.

该模型将其生成能力与外部知识相结合，从而得出一个有根据的解释。

#### 自动推理和工具使用

该技术将推理功能与外部工具或应用程序编程接口相结合，使模型能够使用计算器或搜索引擎等资源。[10]

示例提示：
 Use the provided climate data to calculate the global temperature rise over the last century, and then explain how this relates to climate change, its causes, and its effects.

该模型将推理与外部工具（如计算器或 API）相结合，以分析数据并提供数据驱动的解释。

#### 自动提示工程师

这种方法包括利用 AI 本身来生成和优化特定任务的提示，自动编制有效的指令。

示例提示：
 Generate a prompt that will help explain climate change, its causes, and effects. Then use the generated prompt to provide the explanation.

该模型可自动创建优化的提示，以提高响应质量。

#### 主动提示

主动提示会根据模型的中间输出动态调整提示，改进输入以获得更好的结果。[11]

初始提示
 Explain climate change, its causes, and its effects in simple terms.

后续提示
 Add more detail about the causes of climate change, focusing on human activities.

提示根据中间输出动态演变，通过迭代改进响应。

#### 定向刺激提示

定向刺激提示（DSP）使用定向提示引导模型朝着特定类型的响应或视角发展。[12]

示例提示：
 Explain the concept of climate change from an environmentalist’s perspective, focusing on the need for immediate action.

模型被推向特定的视角或语气，影响其解释的框架。

#### 程序辅助语言模型 (PALM)

PALM 集成了编程能力，以增强模型的推理和计算技能。[13]

示例提示：
 Write Python code to visualize the increase in global temperatures over time. Then explain how this data relates to climate change, its causes, and its effects.

该模型将编程与语言生成相结合，提供可视化和解释。

#### ReAct

ReAct 将推理和操作相结合，鼓励模型基于其推理进行批判性思考并采取行动。 [14]

示例提示：
 Analyze the following climate data and identify key trends. Based on your analysis, explain the concept of climate change, its causes, and its effects.

此示例展示了模型如何将分析推理与可操作的洞察分析结合起来。

#### Reflexion

Reflexion 允许模型评估其先前的输出并对其进行改进，以提高准确性或一致性。 [15]

示例提示：
 Here is my first attempt at explaining climate change: [Insert initial output]. Review this explanation and improve it for clarity and accuracy.

模型反思之前的输出，然后通过迭代改进。

#### 多模态思维链 (多模态 CoT)

这种技术整合了跨多种模态（如文本、图像或音频）的思维链推理。[16]

示例提示：
 Analyze this infographic on global warming trends, then explain climate change, its causes, and its effects step by step

该模型整合了多种模态（文本和图像）的推理，以提供全面的解释。

#### 图表提示

图表提示利用基于图表的结构来组织和推理概念或数据点之间的复杂关系。

示例提示：
 Using the provided graph of CO₂ emissions over time, explain how it relates to climate change, its causes, and its effects.

模型使用基于图表的推理来连接数据点并生成有见地的解释。

因此，我们可以看到如何将不同的提示工程技术应用于单个任务。通过在零样本、少样本、思维链和思维树等方法中使用相同的任务，我们可以看到每种技术如何以不同的方式构建任务，并指导 AI 产生独特的响应。这些示例展示了提示工程在解决各种挑战方面的灵活性和创造性。我们鼓励读者使用不同的 AI 模型或应用尝试这些提示示例，例如 IBM Granite 模型、OpenAI 的 ChatGPT、Google 的 Bard、Anthropic 的 Claude、Cohere 或 AI21 Labs 的 Jurassic。这样做可以让用户查看输出如何变化并找到最适合他们需求的输出。

## 提示工程技术面临的挑战

虽然提示工程技术很强大，但它们也面临着一些挑战。精心制作有效的提示，以始终如一地产生准确的输出，可能很困难，尤其是对于需要复杂推理、常识性理解或细微响应的任务。幻觉是另一个常见问题，即 AI 模型生成的信息不准确或完全是捏造的。依靠结构化模板或对模型进行微调有助于缓解其中的一些问题，但设计出适用于不同场景的提示仍然是一个反复试验的过程。此外，在人工智能的一般功能与特定任务目标之间取得平衡可能很棘手，特别是对于专门或特定领域的任务而言。

## 提示工程技术的应用

提示工程技术在各个领域有着广泛的应用。在聊天机器人中，它们有助于完善生成的响应，以增强实时用户交互。对于开发人员而言，提示可以帮助生成代码片段或创建编程概念的分步教程。在教育领域，提示可以通过详细的推理来简化解释或解决数学问题。企业利用提示工程进行决策，根据具体场景生成具有洞察力的 AI 输出。这些技术被广泛应用于内容创建、客户支持和自动化工作流，使 AI 系统更高效、更能适应各种任务。

## 提示工程技术的未来

提示工程技术的未来在于推进自然语言处理，帮助确保在不同的应用中获得更准确和更相关的响应。随着 AI 模型的不断发展，其推理能力也将不断提高，使其能够在极少提示的情况下处理更复杂的任务。我们还可以期待开发出更智能的工具和框架，以自动化和优化提示创建，从而使各领域用户与 AI 的互动更加直观、高效和个性化。

## 摘要

提示工程技术对于优化 AI 互动和充分发挥大语言模型的潜力至关重要。通过使用零样本、少样本、思维链和思维树等结构化方法，这些技术使 AI 能够应对从聊天机器人到决策制定和教育的广泛任务。尽管面临诸如幻觉和设计有效提示的挑战，提示工程的应用仍在各个领域不断扩大，提供更智能、更定制化的 AI 输出。随着自然语言处理和推理能力的进步，提示工程的未来承诺将带来更高的效率和适应性。我们鼓励读者在不同的 AI 模型中试验这些技术，以探索它们的能力并优化结果。
