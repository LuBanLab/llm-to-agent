**原文链接**　[Microsoft · 多代理模式](<https://learn.microsoft.com/zh-cn/agents/architecture/multi-agent-patterns>)

# 多代理模式

多智能体模式需要某种形式的代理间交互。 代理们参与一个安全的能力网格，每个代理都是行为良好的参与者，交换信号并协调工作。

通过最小权限、简洁、可审计性和稳健治理原则，实现跨代理和工具调用。 为了降低复杂性，尽量优先采用平台本地编排内部流程，并使用模型上下文协议（MCP）以实现对工具和数据的安全、认证访问。 采用 Linux Foundation Agent2Agent (A2A) 协议实现跨平台智能体集成，支持发布合约及适配 MCP 前端智能体。 通过使用已发布的软件开发套件（SDK），并支持原生MCP和A2A，标准化连接代理的安全性和管理。

复杂的用例可能涉及混合 [magentic](https://learn.microsoft.com/zh-cn/azure/architecture/ai-ml/guide/ai-agent-design-patterns#magentic-orchestration)、串行代理和并发代理类型。 例如，文档生成工作流程可能同时需要串行步骤（选择模板、生成有基础内容并检查合规性），以及并发多个合规性检查的工作流程。 在工作流程中可以使用简单和复杂的磁性代理类型。

![多代理工作流程示意图，展示了代理1A、1B、2和3之间的并发和串行流程，最后有人工审核。](https://learn.microsoft.com/zh-cn/agents/architecture/media/multi-agent-patterns/multi-agent-workflow.png)

## 多智能体交互建议

- 在内部流程中，尽量采用具有子代理的平台原生编排，以保持编排的简单。
- 使用 MCP 进行工具和数据访问，包括 Microsoft 365 服务工具。 这是推荐的方式，可以向代理呈现数据和操作，同时具备企业级的安全、身份验证和审计功能。
- 使用A2A进行跨平台代理间消息传递。 能力探索和任务协议设计。 要求代理发布“代理卡”（能力），并使用 A2A 的任务和工件模型，使工作流能够发现、调用并跟踪跨运行时的长期任务。
- 通过MCP或A2A整合成熟或抽象的代理，避免重复实现逻辑，提升重用及端到端的可追溯性和控制。
- 通过使用已发布的SDK整合连接的外部代理，以标准化安全性、注册和可观察性。
- 在控制层执行策略和审计，使用像 [Agent 365](https://learn.microsoft.com/zh-cn/microsoft-agent-365) 这样的框架，保持代理的合规性和可观察性。
- 调用MCP托管工具时，使用最低权限范围，例如在工作流程步骤中进行数据查找或操作。
- 为了限制表面区域并提高性能，请在需要时，在各步骤和组件之间对类型化有效负载进行验证，并实施定义的架构和必要的上下文传递。 设计描述性错误，以便代理能够根据错误信息进行自我纠正。
- 设计并行性，将代理间的上下文限制在严格必要的范围内，并使用短期记忆以避免重复工作。
- 将用户纳入工作流程，并在代理协作时进行沟通。 要求对高影响力的跨代理行动进行人工批准。 支持对长时间运行步骤进行取消/跳过操作，并展示摘要信息。 调和冲突的输出。

## 在代理架构中评估MCP和A2A的应用

MCP（模型上下文协议）和 A2A（Linux 基金会的 Agent2Agent）是构建代理应用的互补开源标准。

[![两款具备 A2A 接口的 AI 智能体交互示意图：各智能体连接独立 MCP 服务器，工具与智能体以工具面板形式呈现。](https://learn.microsoft.com/zh-cn/agents/architecture/media/multi-agent-patterns/mcp-a2a-agent-workflow.png)](https://learn.microsoft.com/zh-cn/agents/architecture/media/multi-agent-patterns/mcp-a2a-agent-workflow.png#lightbox)

这两个标准在客户端-服务器流程和技能发现方面都提供了类似的功能。 下表列出了每个协议在选择连接多个代理时具有明确区别的地方。

| 能力 | MCP | A2A |
| --- | --- | --- |
| 多模态 | 需要支持 MCP 主机 | 支持声明媒体类型以实现强类型数据交换。 |
| 主动通知和订阅 | 系统通知支持 | 系统和内容通知。 |
| 多轮交互机制 | MCP服务器可以选择性地获取额外信息。 上下文管理仍由主机负责。 | contextId 允许跨代理进行上下文管理。 在同一情境中可能存在多个任务。 “输入必填项”等效于 MCP 的征询操作。 |
| Orchestration | MCP 主机协调调用哪些工具并综合最终输出 | 被调用智能体采用自主思维链与协调机制。 工具/API对请求代理来说是不透明的。 |
| 谈判 | 需要MCP客户端更新以实现新的模态或功能 | 动态协商支持流程更适应服务更新。 |

MCP为代理提供了一种简单直接的方式，用于与外部对象如API、数据源或其他代理交互。 它为单一编排器提供了强大的控制，可以选择、调用、过滤、推理和综合结果。 这种协议适用于你更倾向于控制推理和权重而不是灵活性和动态性的情境。

A2A 更适用于智能体之间相互不可见或必须不可见的场景。 例如，如果多代理工作流需要来自外部代理的输入，或者两个不同的工程组织拥有的代理。 协商支持减少了服务发布新功能时客户端-服务器代码更新的依赖。

了解详细信息：

- [MCP的概念包括MCP主机、MCP服务器和MCP客户端的角色](https://modelcontextprotocol.io/docs/learn/architecture#participants)
- [A2A 任务、工件和上下文ID的定义](https://a2a-protocol.org/latest/topics/life-of-a-task/)
