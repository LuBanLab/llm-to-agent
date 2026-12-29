**原文链接**　[Agentic AI基础设施实践经验系列（七）：可观测性在Agent应用的挑战与实践](<https://aws.amazon.com/cn/blogs/china/agentic-ai-infrastructure-practice-series-7/>)

## 一. 引言

我们正处在一个由 AI Agent 驱动的范式转换前夜。它们不再只是简单的文本生成器，而是能够理解复杂指令、自主规划多步任务，并调用各类 API 与数字世界交互的“数字工作者”；在为大型语言模型增加“执行臂膀”后，Agent 正在成为企业应用中的“能力放大器”。

过去，当我们监控传统微服务或 Web 应用时，“Metrics → Logs → Traces”的可观测模型已足够应对。但在 Agent 场景，它只能告诉我们“发生了什么”，却无法解释“为什么会这样”——也无法指明“下一步该怎么办”。一旦将关键业务流程托付给 Agent，黑盒效应便迅速显现：

- 决策的“原因”：为何 Agent 选择在此时发起特定调用？它基于怎样的上下文与推理？
- 行为的“链条”：在这次调用之前，Agent 是否已经与用户或其他工具反复交互？这一步是解决方案的关键，还是误入歧途的昂贵尝试？
- 结果的“质量”：返回的内容是否真正提升了任务完成度，还是引入了新的偏差或错误？

在下文中，我们将围绕 Agent 可观测性的核心指标、追踪机制以及开源可观测性实践，探讨如何构建一套从行为洞察到质量评估、从成本监控到闭环优化的多维度可观测框架。

## 二. Agent 可观测性详解

Agentic AI 可观测性是一个多维度的概念，它不仅包括传统应用监控中的指标，还需要特别关注 AI 特有的行为特征。在 Agent 系统中，我们需要监控从用户输入到最终输出的整个处理流程，包括模型调用、推理过程、工具使用等各个环节。这种全方位的监控能力使我们能够及时发现问题、优化性能、提升用户体验。对于 Agent 系统，这里主要需要关注指标、追踪两方面。

### 重要指标

**响应时间指标：**时间相关的指标是评估 Agent 性能的重要维度。其中最关键的是以下几个指标：

- 总体请求处理时间（TotalTime）：这个指标衡量了从接收用户请求到生成最终响应的完整时间。例如，当用户询问“巴黎的天气如何？”时，系统可能需要 500ms 来理解问题，300ms 调用天气 API，再用 200ms 生成回答，总计 1000ms。监控这个指标可以帮助我们发现性能瓶颈，优化响应速度。
- 首个 token 生成时间（TTFT）：这是衡量系统响应速度的关键指标。它记录从请求开始到生成第一个响应 token 的时间。比如，如果系统在接收到问题后能在 200ms 内开始生成回答，这表明系统的初始响应速度较快。这个指标对于提供流式响应的系统特别重要。
- 模型延迟（ModelLatency）：专门衡量模型推理所需的时间。通过监控这个指标，我们可以评估不同模型的性能表现，为特定场景选择最适合的模型。

**Token 使用指标：**Token 使用情况直接关系到系统的运营成本和效率：

- 输入 Token 数量（InputTokenCount）：记录发送给模型的 token 数量。例如，一个包含系统提示词、上下文历史和用户问题的请求可能使用了 1000 个 token。这个指标帮助我们优化提示词设计和上下文管理策略。
- 输出 Token 数量（OutputTokenCount）：统计模型生成的 token 数量。比如，一个详细的天气报告响应可能产生 200 个 token。监控这个指标有助于控制响应的简洁度和成本。

**工具使用指标：**Agent 系统中的工具调用情况也需要密切监控：

- 调用频率（InvocationCount）：记录每个工具被调用的次数。例如，在一个客服 Agent 中，可能发现知识库查询工具的使用频率是订单查询工具的三倍，这样的信息可以指导我们优化工具的设计和缓存策略。
- 工具执行时间：监控每个工具的执行耗时。比如，如果发现天气 API 的平均响应时间超过 800ms，可能需要考虑优化调用逻辑或实施缓存机制。

### Agent 追踪：完整的执行链路视图

在传统的可观测性三支柱中，追踪（Tracing）对于 Agent 系统具有独特且至关重要的价值。与指标和日志相比，追踪能够提供 Agent 决策过程的完整上下文链路，这对于理解和优化 AI 系统的行为模式至关重要。传统指标虽然能够反映系统的健康状况和性能特征，但无法解释 Agent 在特定情境下做出某个决策的原因。日志虽然提供了详细的事件记录，但往往缺乏跨服务的关联性，难以构建完整的执行图谱。而追踪数据通过 span 的层次化结构，能够精确记录 Agent 从接收用户输入、理解意图、规划执行路径、调用工具、生成响应的完整决策链条。这种端到端的可见性使开发者能够快速定位性能瓶颈、识别错误根因，并深入理解 Agent 的推理逻辑。

根据 OpenTelemetry 等分布式追踪的最佳实践，Agent 场景下的追踪数据不仅记录了“发生了什么”，更重要的是揭示了“为什么这样发生”以及“各个组件之间如何相互作用”。具体而言，Agent 追踪系统需要关注以下几个核心维度：

- **Agent 执行追踪：**提供完整的执行链路视图，包括系统级追踪和推理周期追踪。系统级追踪记录每个请求的完整生命周期，从用户输入、系统提示词到最终响应的全过程，形成完整的执行图谱帮助理解 Agent 的决策过程。推理周期追踪则深入到每个推理步骤的细节，详细记录当前思考步骤的内容、工具调用的决策过程以及中间结果的处理方式，这些信息对于调试复杂的推理链特别有价值。
- **错误和异常追踪：**系统中的错误和异常需要特别关注，主要包括客户端错误和服务器错误两类。客户端错误记录由客户端引起的问题，如参数错误、认证失败等，这些信息帮助改进 API 设计和文档。服务器错误则追踪服务器端的异常情况，如模型调用失败、资源不足等，这类信息对于提升系统可靠性至关重要。

而这些内容均可通过 OpenTelemetry 协议记录并传输到后端以供分析。在 OpenTelemetry 的追踪体系中，每个操作都有对应的 span ID 和 trace ID，这两个标识符构成了分布式追踪的核心骨架。Trace ID 代表 Agent 执行循环中的一次完整会话，从用户发起请求到 Agent 返回最终结果的整个生命周期都会共享同一个 trace ID。而 span ID 则代表这个执行循环中的每个具体操作，如模型调用、工具执行、上下文检索等，每个 span ID 都是唯一的，并通过父子关系构建起完整的执行树状结构。在 Agent 场景中，一个 trace 包含了从用户输入到最终响应生成的所有中间步骤，每个步骤都通过 span 来表示。Agent traces 通常包含模型调用 span 和工具调用 span，这些 span 会根据其追踪的步骤类型，被丰富的上下文信息所充实。

![图 1. Agent 完整执行链路](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-1.png)

*图 1. Agent 完整执行链路*

除了标准属性外，OpenTelemetry 还提供了 baggage 机制来传递自定义的跨服务元数据。Baggage 是一种分布式上下文传播机制，允许开发者在整个请求链路中传递业务相关的键值对信息。例如，可以通过 baggage 传递用户类型、实验标识、会话主题等业务属性，这些信息会自动附加到所有相关的 span 中，为后续的离线评估、性能分析和 A/B 测试提供宝贵的上下文。通过合理使用 baggage 机制，开发者可以实现更精细化的 Agent 行为分析和优化。

![图 2. OpenTelemetry span 机制](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-2.png)

*图 2. OpenTelemetry span 机制*

许多 Agent 框架已自带 OpenTelemetry 支持，但仍需要将 OpenTelemetry SDK 嵌入应用中。对于采用 Python 开发的 Agent，可使用自动注入方式，利用 `opentelemetry-instrument` 命令将 SDK 自动嵌入到应用中。这一命令会自动化配置流程，从参数或环境变量中生成 OpenTelemetry 配置，并自动将 SDK 附加至 Agent 的内部调用及其他外部调用中。这样，Agent 的所有操作都会被 OpenTelemetry 记录并传输到后端。

下面是一段跟踪数据的样本：

```json
{
    "name": "chat",
    "context": {
        "trace_id": "0x68888fcdba6326c1fc004fe9396ad6a8",
        "span_id": "0x4f4c5c4caf92a36d",
        "trace_state": "[]"
    },
    "kind": "SpanKind.CLIENT",
    "parent_id": "0xbc776902450f8294",
    "start_time": "2025-07-29T09:09:33.427326Z",
    "end_time": "2025-07-29T09:09:34.932205Z",
    "status": {
        "status_code": "OK"
    },
    "attributes": {
        "session.id": "session-1234",
        "gen_ai.event.start_time": "2025-07-29T09:09:33.427342+00:00",
        "gen_ai.system": "strands-agents",
        "gen_ai.operation.name": "chat",
        "gen_ai.request.model": "us.anthropic.claude-3-5-haiku-20241022-v1:0",
        "gen_ai.event.end_time": "2025-07-29T09:09:34.932173+00:00",
        "gen_ai.usage.prompt_tokens": 443,
        "gen_ai.usage.input_tokens": 443,
        "gen_ai.usage.completion_tokens": 76,
        "gen_ai.usage.output_tokens": 76,
        "gen_ai.usage.total_tokens": 519
    },
    "events": [
        {
            "name": "gen_ai.user.message",
            "timestamp": "2025-07-29T09:09:33.427368Z",
            "attributes": {
                "content": "[{\"text\": \"Research and recommend suitable travel destinations for someone looking for China traditional culture experience in Beijing city. \\nUse web search to find current information about venues, \\nevents, and attractions.\"}]"
            }
        },
        {
            "name": "gen_ai.choice",
            "timestamp": "2025-07-29T09:09:34.932167Z",
            "attributes": {
                "finish_reason": "tool_use",
                "message": "[{\"text\": \"I'll search for the best traditional cultural experiences in Beijing.\"}, {\"toolUse\": {\"toolUseId\": \"tooluse_JSt-cJ9fRU28RmhdJ1XENA\", \"name\": \"web_search\", \"input\": {\"query\": \"Top traditional cultural attractions and experiences in Beijing 2024\"}}}]"
            }
        }
    ],
    "links": [],
    "resource": {
        "attributes": {
            "telemetry.sdk.language": "python",
            "telemetry.sdk.name": "opentelemetry",
            "telemetry.sdk.version": "1.33.1",
            "service.name": "agentic-travel-strands"
        },
        "schema_url": ""
    }
}
```

从这个示例中可以看到，Strands Agents 框架已经内置了对 OpenTelemetry 的深度集成支持。该框架遵循 OpenTelemetry GenAI 语义约定，会自动将 Agent 的内部决策过程以标准化的事件（event）形式发送至追踪后端。这种自动化的遥测数据收集机制大大简化了 Agent 应用的可观测性实现，开发者无需手动编写复杂的追踪代码，即可获得生产级别的监控能力。

这类 OpenTelemetry 集成特别针对 GenAI 工作负载进行了优化，能够自动捕获 Agent 执行过程中的关键信息，包括用户消息、系统提示词、模型推理结果、工具调用参数和返回值等。每个操作都会被封装为符合 OpenTelemetry 语义约定的 span，并通过 Baggage 机制，自动添加相应的属性标签。

从上面的示例中可以看到，常用的元数据包括 `session.id`（会话标识符）、`gen_ai.system`（AI 系统标识，如 `strands-agents`）、`gen_ai.operation.name`（操作名称，如 `chat`）、`gen_ai.request.model`（请求的模型名称）以及各种 token 使用统计信息。这些元数据对于后续的数据分析和问题诊断至关重要。这些标准化的属性遵循 OpenTelemetry GenAI 语义约定，确保了不同 Agent 框架和监控平台之间的互操作性。

默认情况下，Agent 应用产生的遥测数据可以通过 OTLP（OpenTelemetry Protocol）协议直接发送到兼容的观测后端 OTLP 端点，这种直连方式简化了部署架构，减少了额外的基础设施维护成本。然而，在生产环境中，为了实现更灵活的数据处理和路由策略，通常会在数据源和目标系统之间部署 OpenTelemetry Collector 作为中间处理层。

OpenTelemetry Collector 是一个功能强大的独立服务组件，专门用于接收、处理和导出遥测数据到多个目标系统。其架构采用了管道化设计，包含三个核心组件：Receivers（接收器）负责从各种数据源收集遥测数据，Processors（处理器）对数据执行转换、过滤、采样、属性增删等操作，Exporters（导出器）将处理后的数据发送到指定的后端系统。

在 Agent 可观测性场景中，Collector 的处理器组件尤其有价值。例如，可以使用 attributes 处理器为特定的 Agent span 添加环境标签或业务标识，使用 sampling 处理器对高频操作进行智能采样以控制数据量，使用 filter 处理器过滤掉敏感信息或无关数据，使用 batch 处理器优化网络传输效率。这种流水线式的数据处理能力使企业能够根据具体需求定制化 Agent 遥测数据的收集和分发策略，实现成本效益的最优平衡。

## 三. 实践方式：开源可观测性生态

在理解了 Agent 可观测性的核心概念和关键指标后，我们需要将这些理论转化为实际的技术实现。开源社区为 Agent 可观测性提供了丰富的工具与平台，接下来我们将探讨如何利用 MLflow、Langfuse 等开源组件实现 Agent 的全方位监控。

### MLflow、Langfuse 等开源组件

许多开源第三方工具（例如 Langfuse、MLflow）可作为观测数据的分析平台，提供数据可视化和分析界面，支持执行边缘案例分析、评估准确性和成本的权衡、分析用户交互模式以及提供性能优化建议。

以 MLflow 3.0 进行 Agent 开发中的 Tracing 为例，通过 MLflow 3.0 的追踪能力，开发者可以记录请求每个中间步骤关联的输入、输出和元数据，从而准确定位错误根源和意外行为的来源。以下示例代码展示了使用 [Strands Agents](https://strandsagents.com/latest/) 来构建一个基本的 Agent 工作流及使用 MLflow 来对其中间环节进行追踪：

```python
@mlflow.trace(name="strands-llm", attributes={"k": "v"}, span_type=SpanType.LLM)
def get_model(): ...

@mlflow.trace(name="strands-agent", attributes={"k": "v"}, span_type=SpanType.AGENT)
def create_agent(model): ...

@mlflow.trace(name="strands-chain", attributes={"k": "v"}, span_type=SpanType.CHAIN)
def run_agent():
    model = get_model()
    agent = create_agent(model)
    return agent("Hi, where can I eat in San Francisco?")

with mlflow.start_run(run_name="StrandsAgentRun"):
    results = run_agent()
```

这些能力通过捕获工作负载服务、节点和工具执行的详细信息，为 AI 工作负载提供可观测性。可以在 MLflow Tracking Server 前端的 Trace 选项卡中，查看这些完整记录的执行信息。见如下示例：

![图 3. MLflow trace 页面](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-3.png)

*图 3. MLflow trace 页面*

除了 MLflow 之外，也可使用其他可观测性平台，例如 Langfuse 是一个专为 LLM 应用设计的开源可观测性平台，提供了完整的追踪、评估和分析能力。它支持多种 LLM 框架的集成，能够自动捕获 Agent 的执行轨迹、token 使用情况和成本信息，并通过直观的 Web 界面展示这些数据，帮助开发者快速识别性能瓶颈和优化机会。

## 四. 利用可观测性组件运维 Agent

此部分将以基于 Strands Agents 构建的电商售后智能客服为例，展示如何在应用开发和生产迭代的过程中遇到的多个场景使用可观测性组件进行运维。

示例环境包括一个含有订单数据表格并通过 API 网关对外暴露的电商系统，和一个通过网页交互的电商售后智能客服应用。智能客服 Agent 应用通过添加多个 MCP Server（其中包括调用电商系统接口的工具），来实现对电商系统中的订单进行查询并按照售后流程定义规则进行处理的功能。以下为智能客服的页面截图，支持添加丰富的 MCP Server、选择不同的 LLM 模型。

![图 4. Agent 应用客户端界面](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-5.png)

*图 4. Agent 应用客户端界面*

以上应用在开发阶段会在前端页面显示所有的模型和工具调用信息，在实际生产环境中基于数据安全应该在前端隐去。此时则可以将 Agent 的追踪数据接入到 Langfuse 平台进行监控，来保证重要指标的收集和功能异常的分析。

### 1. 模拟新模型发布，针对不同的 LLM 模型进行效果和成本对比测试

使用两个不同的 user 对相同的问题进行测试，在 Langfuse 中观察到不同的 Latency、Token 和 Cost，可以观察到不同模型在分析过程和对工具调用次数上的一致性，以及在延迟与成本上的差异。

![图 5. 使用 Langfuse 对模型分析对比](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-6.png)

*图 5. 使用 Langfuse 对模型分析对比*

### 2. 模拟模型混用、网关智能路由的场景

假设基于测试结果，团队希望使用主备模型路由策略，在对话过程中交替切换不同的 LLM 来进行充分测试，结果发现出现错误。

![图 6. Agent 客户端错误示例](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-7.png)

*图 6. Agent 客户端错误示例*

从 Langfuse 页面可以快速定位到历史对话采用的前一个模型与当前切换后的模型之间的消息格式不一致导致调用出错。基于此类的追踪分析，可以针对性地快速解决开发迭代和生产中遇到的问题。

![图 7. 使用 Langfuse 分析错误日志](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-8.png)

*图 7. 使用 Langfuse 分析错误日志*

### 3. 模拟新功能上线，分析功能调用全流程

售后客服扩展功能为不同卖家提供数据查询功能，应用后端通过 MySQL MCP Server 接入电商系统数据库。以数据查询“查询今年销售额最高的 3 个客户”为例，虽然两种模型都可以完成查询，通过调用流程可以看到 Claude 3.7 对数据查询语句的生成思考更严谨，更适合用在数据分析的场景。

![图 8. 使用 Langfuse 分析调用全流程](https://d2908q01vomqb2.cloudfront.net/472b07b9fcf2c2451e8781e944bf5f77cd8457c8/2025/09/18/agentic-ai-infrastructure-practice-series-7-9.png)

*图 8. 使用 Langfuse 分析调用全流程*

## 五. 结语

随着 AI Agent 在企业应用中扮演越来越重要的角色，建立完善的可观测性体系已经从“锦上添花”的辅助工具转变为“不可或缺”的核心能力。传统的监控方式虽然能够告诉我们系统的运行状态，但面对 Agent 的复杂决策链条和多步推理过程，我们需要更深层次的洞察能力。

通过本文介绍的多维度可观测性框架，我们不仅能够监控 Agent 的性能指标和资源消耗，更重要的是能够理解 Agent 的“思考过程”——从意图理解到工具调用，从推理链条到最终输出的完整决策轨迹。结合 OpenTelemetry 协议以及开源生态中的 MLflow、Langfuse 等工具，企业可以根据自身需求构建灵活可控的 Agent 可观测性体系。

在 AI Agent 成为企业数字化转型重要推动力的今天，建立完善的可观测性体系不仅是技术需要，更是业务成功的关键保障。只有真正“看见”和“理解”Agent 的行为，我们才能充分释放其潜力，让 AI 真正成为企业的智能助手和效率倍增器。
