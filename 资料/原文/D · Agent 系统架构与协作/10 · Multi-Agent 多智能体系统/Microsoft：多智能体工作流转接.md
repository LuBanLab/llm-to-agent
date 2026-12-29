**原文链接**　[Microsoft · 多智能体工作流转接](<https://learn.microsoft.com/zh-cn/agent-framework/workflows/orchestrations/handoff>)

# Microsoft Agent Framework 工作流业务流程 - 转接

交接协调允许代理根据上下文或用户请求将控制权转移给另一个代理。 每个代理都可以通过适当的专业知识将对话“移交”到另一个代理，确保正确的代理处理任务的每个部分。 这在客户支持、专家系统或任何需要动态委派的方案中特别有用。

在内部，切换协调是通过网状拓扑结构实现的，其中代理直接连接，无需协调器。 每个代理都可以根据预定义的规则或消息的内容决定何时交出对话。

![转接业务流程](https://learn.microsoft.com/zh-cn/agent-framework/workflows/resources/images/orchestration-handoff.png)

注释

协同交接仅支持`Agent`，且代理必须支持本地工具执行。

## 转接与智能体即工具之间的差异

虽然代理即工具通常被视为一种多代理模式，并且乍一看可能类似于交接，但两者之间存在根本差异：

- **控制流**：在移交业务流程中，根据定义的规则在代理之间显式传递控制。 每个代理都可以决定将整个任务移交给另一个代理。 没有管理工作流的中央机构。 相比之下，代理即工具涉及将子任务委托给其他代理的主代理，一旦代理完成子任务，控制就会返回到主代理。
- **任务所有权**：在交接中，接收移交的代理拥有任务的完全所有权。 在代理即工具中，主代理将保留任务的总体责任，而其他代理则被视为辅助特定子任务的工具。
- **上下文管理**：在转接业务流程中，将对话完全转接给其他智能体。 接收代理对到目前为止已完成的工作有完整的了解。 在代理即工具中，主代理管理整个上下文，并且可能仅根据需要向工具代理提供相关信息。

## 学习内容

- 如何为不同的域创建专用代理
- 如何配置代理之间的移交规则
- 如何使用动态代理路由生成交互式工作流
- 如何使用代理切换处理多轮次对话
- 如何为敏感操作（HITL）实施工具审批
- 如何对持久化交接工作流使用检查点机制

在转接业务流程中，智能体可以根据上下文相互转移控制权，从而允许动态路由和专业知识处理。

**C#**

## 设置 Azure OpenAI 客户端

```csharp
using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Azure.AI.Projects;
using Azure.Identity;
using Microsoft.Agents.AI.Workflows;
using Microsoft.Extensions.AI;
using Microsoft.Agents.AI;

// 1) Set up the Azure OpenAI client
var endpoint = Environment.GetEnvironmentVariable("AZURE_OPENAI_ENDPOINT") ??
    throw new InvalidOperationException("AZURE_OPENAI_ENDPOINT is not set.");
var deploymentName = Environment.GetEnvironmentVariable("AZURE_OPENAI_DEPLOYMENT_NAME") ?? "gpt-4o-mini";
var client = new AIProjectClient(new Uri(endpoint), new DefaultAzureCredential())
    .GetProjectOpenAIClient()
    .GetProjectResponsesClient()
    .AsIChatClient(deploymentName);
```

Warning

`DefaultAzureCredential` 对于开发来说很方便，但在生产中需要仔细考虑。 在生产环境中，请考虑使用特定凭据（例如）， `ManagedIdentityCredential`以避免延迟问题、意外凭据探测以及回退机制的潜在安全风险。

## 定义专用代理

创建领域专用代理和用于路由的分诊代理：

```csharp
// 2) Create specialized agents
ChatClientAgent historyTutor = client.AsAIAgent(new ChatClientAgentOptions
{
    Id = "history-tutor",
    Name = "history_tutor",
    Description = "Specialist agent for historical questions",
    ChatOptions = new()
    {
        Instructions = "You provide assistance with historical queries. Explain important events and context clearly. Only respond about history."
    }
});

ChatClientAgent mathTutor = client.AsAIAgent(new ChatClientAgentOptions
{
    Id = "math-tutor",
    Name = "math_tutor",
    Description = "Specialist agent for math questions",
    ChatOptions = new()
    {
        Instructions = "You provide help with math problems. Explain your reasoning at each step and include examples. Only respond about math."
    }
});

ChatClientAgent triageAgent = client.AsAIAgent(new ChatClientAgentOptions
{
    Id = "triage-agent",
    Name = "triage_agent",
    Description = "Routes messages to the appropriate specialist agent",
    ChatOptions = new()
    {
        Instructions = "You determine which agent to use based on the user's homework question. ALWAYS handoff to another agent."
    }
});
```

注释

如果移交工作流已创建检查点并在之后重建，请为每个参与代理重复使用同一个唯一`Id`；如果设置了，也应重复使用同一个`Name`。 如果代理针对每个请求限定作用域或重新构造，稳定 ID 尤为重要，因为移交路由和检查点兼容性取决于内部代理标识。 有关详细信息，请参阅[从检查点恢复](https://learn.microsoft.com/zh-cn/agent-framework/workflows/checkpoints#rehydrating-from-checkpoints)。

## 配置交接规则

定义哪些代理可以移交给其他代理：

```csharp
// 3) Build handoff workflow with routing rules
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [mathTutor, historyTutor]) // Triage can route to either specialist
    .WithHandoffs([mathTutor, historyTutor], triageAgent) // Both specialists can return to triage
    .Build();
```

## 运行交互式移交工作流

使用动态代理切换处理多轮次对话：

```csharp
// 4) Process multi-turn conversations
List<ChatMessage> messages = new();

while (true)
{
    Console.Write("Q: ");
    string userInput = Console.ReadLine()!;
    messages.Add(new(ChatRole.User, userInput));

    // Execute workflow and process events
    await using StreamingRun run = await InProcessExecution.RunStreamingAsync(workflow, messages);
    await run.TrySendMessageAsync(new TurnToken(emitEvents: true));

    string? lastExecutorId = null;
    List<ChatMessage> newMessages = new();
    await foreach (WorkflowEvent evt in run.WatchStreamAsync())
    {
        if (evt is AgentResponseUpdateEvent e)
        {
            if (e.ExecutorId != lastExecutorId)
            {
                lastExecutorId = e.ExecutorId;
                Console.WriteLine();
                Console.WriteLine(e.ExecutorId);
            }

            Console.Write(e.Update.Text);
        }
        else if (evt is WorkflowOutputEvent outputEvt)
        {
            newMessages = outputEvt.As<List<ChatMessage>>()!;
            break;
        }
    }

    // Add new messages to conversation history
    messages.AddRange(newMessages.Skip(messages.Count));
}
```

## 示例交互

```plaintext
Q: What is the derivative of x^2?
triage_agent: This is a math question. I'll hand this off to the math tutor.
math_tutor: The derivative of x^2 is 2x. Using the power rule, we bring down the exponent (2) and multiply it by the coefficient (1), then reduce the exponent by 1: d/dx(x^2) = 2x^(2-1) = 2x.

Q: Tell me about World War 2
triage_agent: This is a history question. I'll hand this off to the history tutor.
history_tutor: World War 2 was a global conflict from 1939 to 1945. It began when Germany invaded Poland and involved most of the world's nations. Key events included the Holocaust, Pearl Harbor attack, D-Day invasion, and ended with atomic bombs on Japan.

Q: Can you help me with calculus integration?
triage_agent: This is another math question. I'll route this to the math tutor.
math_tutor: I'd be happy to help with calculus integration! Integration is the reverse of differentiation. The basic power rule for integration is: ∫x^n dx = x^(n+1)/(n+1) + C, where C is the constant of integration.
```

## 自治模式

默认情况下，交接编排是交互式的：当代理在未进行交接的情况下作出响应时，工作流会将控制权返回给你，以等待下一次用户输入。 启用 **自治模式** ，让代理继续工作，而无需等待用户输入。 当代理未进行交接时，工作流会向该代理提供续接提示，并再次调用该代理，直到该代理完成交接、满足终止条件，或达到单个代理的轮次上限。

通过在移交构建器上调用 `WithAutonomousMode()` 来启用它：

```csharp
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [mathTutor, historyTutor])
    .WithHandoffs([mathTutor, historyTutor], triageAgent)
    .WithAutonomousMode()
    .Build();
```

默认情况下，每个代理最多运行 50 个自治轮次，每个延续都使用提示 `"User did not respond. Continue assisting autonomously."`。 根据需要替代轮次限制和提示：

```csharp
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [mathTutor, historyTutor])
    .WithAutonomousMode(turnLimit: 10, continuationPrompt: "Continue assisting the user.")
    .Build();
```

将代理列表传递给 `agents` 参数，以便仅为参与者的子集启用自治模式。 不在列表中的代理始终会在一次响应后返回控制权：

```csharp
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [mathTutor, historyTutor])
    .WithAutonomousMode(agents: [triageAgent]) // Only triageAgent runs autonomously
    .Build();
```

将自治模式与终止条件相结合，以在会话达到特定状态时停止循环：

```csharp
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [mathTutor, historyTutor])
    .WithAutonomousMode(turnLimit: 10)
    .WithTerminationCondition(conversation => conversation.Any(m => m.Text?.Contains("RESOLVED") == true))
    .Build();
```

## 高级：交接工作流中的工具审批

交接工作流中的代理可以使用需要人工批准才能运行的工具;对于处理退款、进行购买或执行不可逆操作等敏感操作非常有用。 用 `ApprovalRequiredAIFunction` 包装敏感函数。 当智能体尝试调用它时，工作流会暂停并发出一个包含 `ToolApprovalRequestContent` 的 `RequestInfoEvent`。

### 使用需审批工具定义代理

```csharp
ChatClientAgent triageAgent = new(client,
    "You are frontline support. Route the customer to the right specialist.",
    "triage_agent",
    "Routes customers to specialists");

ChatClientAgent refundAgent = new(client,
    "You process refund requests.",
    "refund_agent",
    "Handles refund requests",
    [new ApprovalRequiredAIFunction(AIFunctionFactory.Create(ProcessRefund))]);
```

### 处理用户输入和工具审批请求

两件事可以暂停交接工作流：代理完成轮次并等待下一个用户消息，以及需要审批的工具调用。 在同一事件循环中同时处理这两者；对 `RequestInfoEvent` 审批作出 `SendResponseAsync` 响应，并在工作流返回控制权时提供下一条用户消息：

```csharp
var workflow = AgentWorkflowBuilder.CreateHandoffBuilderWith(triageAgent)
    .WithHandoffs(triageAgent, [refundAgent])
    .WithHandoffs([refundAgent], triageAgent)
    .Build();

List<ChatMessage> messages = [];

while (true)
{
    Console.Write("You: ");
    string userInput = Console.ReadLine()!;
    if (userInput.Equals("exit", StringComparison.OrdinalIgnoreCase))
    {
        break;
    }

    messages.Add(new(ChatRole.User, userInput));

    await using StreamingRun run = await InProcessExecution.RunStreamingAsync(workflow, messages);
    await run.TrySendMessageAsync(new TurnToken(emitEvents: true));

    List<ChatMessage> newMessages = [];
    await foreach (WorkflowEvent evt in run.WatchStreamAsync())
    {
        // An approval-required tool call pauses the workflow and emits a RequestInfoEvent.
        if (evt is RequestInfoEvent requestEvt &&
            requestEvt.Request.TryGetDataAs(out ToolApprovalRequestContent? approval))
        {
            var toolCall = (FunctionCallContent)approval.ToolCall;
            Console.Write($"Approve {toolCall.Name}? (y/n): ");
            bool approved = (Console.ReadLine() ?? "n").Trim().Equals("y", StringComparison.OrdinalIgnoreCase);
            await run.SendResponseAsync(requestEvt.Request.CreateResponse(approval.CreateResponse(approved)));
        }
        else if (evt is AgentResponseUpdateEvent update)
        {
            Console.Write(update.Update.Text);
        }
        else if (evt is WorkflowOutputEvent outputEvt)
        {
            newMessages = outputEvt.As<List<ChatMessage>>()!;
            break;
        }
    }

    // Control returns here after the agent responds without handing off. Merge the new
    // messages into the conversation and loop to collect the next user input.
    messages.AddRange(newMessages.Skip(messages.Count));
}
```

注释

工具审批功能默认即可与 `CreateHandoffBuilderWith()` 配合使用；无需额外的构建器配置。 当代理调用包装 `ApprovalRequiredAIFunction`的工具时，工作流会自动暂停并发出一个 `RequestInfoEvent`。 在各个业务流程中都使用相同的 `RequestInfoEvent` 处理模式；请参阅 [`GroupChatToolApproval`示例](https://github.com/microsoft/agent-framework/tree/main/dotnet/samples/03-workflows/Agents/GroupChatToolApproval)，其中包含一个完整的可运行项目。

**Python**

## 定义一些用于演示的工具

```python
@tool
def process_refund(order_number: Annotated[str, "Order number to process refund for"]) -> str:
    """Simulated function to process a refund for a given order number."""
    return f"Refund processed successfully for order {order_number}."

@tool
def check_order_status(order_number: Annotated[str, "Order number to check status for"]) -> str:
    """Simulated function to check the status of a given order number."""
    return f"Order {order_number} is currently being processed and will ship in 2 business days."

@tool
def process_return(order_number: Annotated[str, "Order number to process return for"]) -> str:
    """Simulated function to process a return for a given order number."""
    return f"Return initiated successfully for order {order_number}. You will receive return instructions via email."
```

## 设置聊天客户端

```python
import os

from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

chat_client = FoundryChatClient(
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    model=os.environ["FOUNDRY_MODEL"],
    credential=AzureCliCredential(),
)

```

## 定义专用代理

使用协调器来为路由创建特定于域的代理：

```python
# Create triage/coordinator agent
triage_agent = chat_client.as_agent(
    instructions=(
        "You are frontline support triage. Route customer issues to the appropriate specialist agents "
        "based on the problem described."
    ),
    description="Triage agent that handles general inquiries.",
    name="triage_agent",
)

# Refund specialist: Handles refund requests
refund_agent = chat_client.as_agent(
    instructions="You process refund requests.",
    description="Agent that handles refund requests.",
    name="refund_agent",
    # In a real application, an agent can have multiple tools; here we keep it simple
    tools=[process_refund],
)

# Order/shipping specialist: Resolves delivery issues
order_agent = chat_client.as_agent(
    instructions="You handle order and shipping inquiries.",
    description="Agent that handles order tracking and shipping issues.",
    name="order_agent",
    # In a real application, an agent can have multiple tools; here we keep it simple
    tools=[check_order_status],
)

# Return specialist: Handles return requests
return_agent = chat_client.as_agent(
    instructions="You manage product return requests.",
    description="Agent that handles return processing.",
    name="return_agent",
    # In a real application, an agent can have multiple tools; here we keep it simple
    tools=[process_return],
)
```

## 配置交接规则

使用 `HandoffBuilder` 构建移交工作流：

```python
from agent_framework.orchestrations import HandoffBuilder

# Build the handoff workflow
workflow = (
    HandoffBuilder(
        name="customer_support_handoff",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
        termination_condition=lambda conversation: len(conversation) > 0 and "welcome" in conversation[-1].text.lower(),
    )
    .with_start_agent(triage_agent) # Triage receives initial user input
    .build()
)
```

默认情况下，所有智能体都可以相互转接。 对于更高级的路由，可以配置交接：

```python
workflow = (
    HandoffBuilder(
        name="customer_support_handoff",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
        termination_condition=lambda conversation: len(conversation) > 0 and "welcome" in conversation[-1].text.lower(),
    )
    .with_start_agent(triage_agent) # Triage receives initial user input
    # Triage cannot route directly to refund agent
    .add_handoff(triage_agent, [order_agent, return_agent])
    # Only the return agent can handoff to refund agent - users wanting refunds after returns
    .add_handoff(return_agent, [refund_agent])
    # All specialists can handoff back to triage for further routing
    .add_handoff(order_agent, [triage_agent])
    .add_handoff(return_agent, [triage_agent])
    .add_handoff(refund_agent, [triage_agent])
    .build()
)
```

注释

即使使用自定义交接规则，所有代理仍然在网格拓扑中连接。 这是因为代理需要彼此共享上下文来维护会话历史记录（有关详细信息 ，请参阅上下文同步 ）。 交接规则仅规定哪些代理可以接下来接管对话。

默认情况下，用户响应将返回到请求它的代理。 若要让启动代理在再次路由之前评估每个用户响应，请禁用返回到以前的路由。

```python
workflow = (
    HandoffBuilder(
        name="customer_support_handoff",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
    )
    .with_start_agent(triage_agent)
    .enable_return_to_previous(False)
    .build()
)
```

## 运行转接智能体交互

与其他业务流程不同，由于智能体可能不会在每个轮次后决定转接，因此转接是交互式行为。 如果代理未交接，则需要人工输入才能继续对话。 请参阅 自治模式 来绕过此要求。 在其他编排中，代理响应后，控制权将转到编排器或下一个代理。

当转接工作流中的智能体决定不转接时（转接由特殊工具调用触发），工作流会发出 `WorkflowEvent`，其中含 `type="request_info"`，以及包含智能体最新消息的 `HandoffAgentUserRequest` 有效负载。 用户必须响应此请求才能继续工作流。

```python
from agent_framework import WorkflowEvent
from agent_framework.orchestrations import HandoffAgentUserRequest

# Start workflow with initial user message
events = [event async for event in workflow.run("I need help with my order", stream=True)]

# Process events and collect pending input requests
pending_requests = []
for event in events:
    if event.type == "request_info" and isinstance(event.data, HandoffAgentUserRequest):
        pending_requests.append(event)
        request_data = event.data
        print(f"Agent {event.executor_id} is awaiting your input")
        # The request contains the most recent messages generated by the
        # agent requesting input
        for msg in request_data.agent_response.messages[-3:]:
            print(f"{msg.author_name}: {msg.text}")

# Interactive loop: respond to requests
while pending_requests:
    user_input = input("You: ")

    # Send responses to all pending requests
    responses = {req.request_id: HandoffAgentUserRequest.create_response(user_input) for req in pending_requests}
    # You can also send a `HandoffAgentUserRequest.terminate()` to end the workflow early
    events = [event async for event in workflow.run(responses=responses, stream=True)]

    # Process new events
    pending_requests = []
    for event in events:
        # Check for new input requests
```

## 自治模式

转接业务流程专为交互应用场景而设计，其中当智能体决定不转接时，需要人工输入。 但是，作为 **实验性功能**，可以启用“自治模式”，以允许工作流在不人工干预的情况下继续。 在此模式下，当代理决定不交接时，工作流会自动将默认响应（例如`User did not respond. Continue assisting autonomously.`）发送到代理，从而允许它继续对话。

Tip

为什么 Handoff 业务流程本质上是交互式的？ 在其他业务流程中，在智能体响应（例如返回业务流程协调程序或下一个智能体）后，只有一条路径可遵循。与此不同的是，在转接业务流程中，智能体可以选择转接给其他智能体，或者自身继续协助用户。 由于传递是通过工具调用实现的，如果代理不调用移交工具，而是生成响应，工作流将不知道接下来要做什么，而是委托回用户进行进一步输入。 也不可能通过要求代理调用移交工具来强制代理始终交接，因为代理将无法生成有意义的响应。否则，代理将无法生成有意义的响应。

通过在上调用`with_autonomous_mode()`来启用`HandoffBuilder`。 这会将工作流配置为使用默认消息自动响应输入请求，从而允许代理继续，而无需等待人工输入。

```python
workflow = (
    HandoffBuilder(
        name="autonomous_customer_support",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
    )
    .with_start_agent(triage_agent)
    .with_autonomous_mode()
    .build()
)
```

还可以通过将子集代理实例列表传递给 `with_autonomous_mode()`来在一部分代理上启用自治模式。

```python
workflow = (
    HandoffBuilder(
        name="partially_autonomous_support",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
    )
    .with_start_agent(triage_agent)
    .with_autonomous_mode(agents=[triage_agent])  # Only triage_agent runs autonomously
    .build()
)
```

可以自定义默认响应消息。

```python
workflow = (
    HandoffBuilder(
        name="custom_autonomous_support",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
    )
    .with_start_agent(triage_agent)
    .with_autonomous_mode(
        agents=[triage_agent],
        prompts={triage_agent.name: "Continue with your best judgment as the user is unavailable."},
    )
    .build()
)
```

在需要人工输入之前，可以自定义代理可以自主运行的轮次数。 这可以防止工作流无限期运行，而无需用户参与。

当代理没有显式限制时，默认值为 50 个自主轮次。 将其限制设置为 `0`，以便在该代理未发生交接而作出响应后立即返回控制权，且不进行自主延续。

```python
workflow = (
    HandoffBuilder(
        name="limited_autonomous_support",
        participants=[triage_agent, refund_agent, order_agent, return_agent],
    )
    .with_start_agent(triage_agent)
    .with_autonomous_mode(
        agents=[triage_agent],
        turn_limits={triage_agent.name: 3},  # Max 3 autonomous turns
    )
    .build()
)
```

## 高级：交接工作流中的工具审批

转接工作流可以包含智能体，以及在执行前需要人工审批的工具。 这对于处理退款、进行购买或执行不可逆操作等敏感操作很有用。

### 定义需要审批的工具

```python
from typing import Annotated
from agent_framework import tool

@tool(approval_mode="always_require")
def process_refund(order_number: Annotated[str, "Order number to process refund for"]) -> str:
    """Simulated function to process a refund for a given order number."""
    return f"Refund processed successfully for order {order_number}."
```

### 使用需要审批的工具创建智能体

```python
import os
from agent_framework import Agent
from agent_framework.openai import OpenAIChatCompletionClient
from azure.identity import AzureCliCredential

chat_client = OpenAIChatCompletionClient(
    model=os.environ["AZURE_OPENAI_CHAT_COMPLETION_MODEL"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    credential=AzureCliCredential(),
)

triage_agent = chat_client.as_agent(
    instructions=(
        "You are frontline support triage. Route customer issues to the appropriate specialist agents "
        "based on the problem described."
    ),
    description="Triage agent that handles general inquiries.",
    name="triage_agent",
)

refund_agent = chat_client.as_agent(
    instructions="You process refund requests.",
    description="Agent that handles refund requests.",
    name="refund_agent",
    tools=[process_refund],
)

order_agent = chat_client.as_agent(
    instructions="You handle order and shipping inquiries.",
    description="Agent that handles order tracking and shipping issues.",
    name="order_agent",
    tools=[check_order_status],
)
```

### 处理用户输入和工具审批请求

```python
from agent_framework import (
    Content,
    WorkflowEvent,
)
from agent_framework.orchestrations import HandoffBuilder, HandoffAgentUserRequest

workflow = (
    HandoffBuilder(
        name="support_with_approvals",
        participants=[triage_agent, refund_agent, order_agent],
    )
    .with_start_agent(triage_agent)
    .build()
)

pending_requests: list[WorkflowEvent] = []

# Start workflow
async for event in workflow.run("My order 12345 arrived damaged. I need a refund.", stream=True):
    if event.type == "request_info":
        pending_requests.append(event)

# Process pending requests - could be user input OR tool approval
while pending_requests:
    responses: dict[str, object] = {}

    for request in pending_requests:
        if isinstance(request.data, HandoffAgentUserRequest):
            # Agent needs user input
            print(f"Agent {request.executor_id} asks:")
            for msg in request.data.agent_response.messages[-2:]:
                print(f"  {msg.author_name}: {msg.text}")

            user_input = input("You: ")
            responses[request.request_id] = HandoffAgentUserRequest.create_response(user_input)

        elif isinstance(request.data, Content) and request.data.type == "function_approval_request":
            # Agent wants to call a tool that requires approval
            func_call = request.data.function_call
            args = func_call.parse_arguments() or {}

            print(f"\nTool approval requested: {func_call.name}")
            print(f"Arguments: {args}")

            approval = input("Approve? (y/n): ").strip().lower() == "y"
            responses[request.request_id] = request.data.to_function_approval_response(approved=approval)

    # Send all responses and collect new requests
    pending_requests = []
    async for event in workflow.run(responses=responses, stream=True):
        if event.type == "request_info":
            pending_requests.append(event)
        elif event.type == "output":
            print("\nWorkflow completed!")
```

### 对于为持久工作流创建检查点

对于长时间运行的工作流，由于工具审批可能在数小时或几天后进行，建议使用检查点机制：

```python
from agent_framework import FileCheckpointStorage

storage = FileCheckpointStorage(storage_path="./checkpoints")

workflow = (
    HandoffBuilder(
        name="durable_support",
        participants=[triage_agent, refund_agent, order_agent],
        checkpoint_storage=storage,
    )
    .with_start_agent(triage_agent)
    .build()
)

# Initial run - workflow pauses when approval is needed
pending_requests = []
async for event in workflow.run("I need a refund for order 12345", stream=True):
    if event.type == "request_info":
        pending_requests.append(event)

# Process can exit here - checkpoint is saved automatically

# Later: Resume from checkpoint and provide approval
checkpoints = await storage.list_checkpoints(workflow_name="durable_support")
latest = sorted(checkpoints, key=lambda c: c.timestamp, reverse=True)[0]

# Step 1: Restore checkpoint to reload pending requests
restored_requests = []
async for event in workflow.run(checkpoint_id=latest.checkpoint_id, stream=True):
    if event.type == "request_info":
        restored_requests.append(event)

# Step 2: Send responses
responses = {}
for req in restored_requests:
    if isinstance(req.data, Content) and req.data.type == "function_approval_request":
        responses[req.request_id] = req.data.to_function_approval_response(approved=True)
    elif isinstance(req.data, HandoffAgentUserRequest):
        responses[req.request_id] = HandoffAgentUserRequest.create_response("Yes, please process the refund.")

async for event in workflow.run(responses=responses, stream=True):
    if event.type == "output":
        print("Refund workflow completed!")
```

## 示例交互

```plaintext
User: I need help with my order

triage_agent: I'd be happy to help you with your order. Could you please provide more details about the issue?

User: My order 1234 arrived damaged

triage_agent: I'm sorry to hear that your order arrived damaged. I will connect you with a specialist.

support_agent: I'm sorry about the damaged order. To assist you better, could you please:
- Describe the damage
- Would you prefer a replacement or refund?

User: I'd like a refund

triage_agent: I'll connect you with the refund specialist.

refund_agent: I'll process your refund for order 1234. Here's what will happen next:
1. Verification of the damaged items
2. Refund request submission
3. Return instructions if needed
4. Refund processing within 5-10 business days

Could you provide photos of the damage to expedite the process?
```

## 上下文同步

Agent Framework 中的代理依赖于代理会话（[`AgentSession`](https://learn.microsoft.com/zh-cn/agent-framework/concepts/agents/conversations/session)）来管理上下文。 在 Handoff 业务流程中，代理 **不** 共享同一会话实例，参与者负责确保上下文一致性。 为了实现此目的，参与者旨在每当他们生成响应时向工作流中的所有其他人广播其响应或用户输入，确保所有参与者都有下一轮的最新上下文。

![转接上下文同步](https://learn.microsoft.com/zh-cn/agent-framework/workflows/resources/images/orchestration-handoff.png)

注释

系统不会向其他智能体广播包括转接工具调用在内的工具相关内容。 只有用户和代理消息在所有参与者之间同步。

**Python**

Python在同步移交历史记录时保留用户文本、内联数据、URI、托管文件和托管向量存储。 非用户消息仅保留文本。 在转发之前，系统会过滤掉函数调用、函数结果、审批载荷以及其他工具控制类内容。

Tip

代理不共享同一会话实例，因为不同的 [代理类型](https://learn.microsoft.com/zh-cn/agent-framework/integrations/by-component/model-providers/) 可能具有不同的抽象实现 `AgentSession` 。 共享同一会话实例可能会导致每个代理处理和维护上下文的方式不一致。

广播响应后，参与者将检查是否需要将对话移交给另一个代理。 如果是这样，它会向所选代理发送请求以接管会话。 否则，它会根据工作流配置请求用户输入或继续自主进行。

## 关键概念

**C#**

- **动态路由**：代理可以决定哪个代理应根据上下文处理下一次交互
- **AgentWorkflowBuilder.CreateHandoffBuilderWith（）**：定义启动工作流的初始代理
- **WithHandoff（）** 和 **WithHandoffs（）**：配置特定代理之间的移交规则
- **上下文预留**：在所有转接中维护完整对话历史记录
- **多轮次支持**：使用无缝智能体切换支持持续对话
- **专业知识**：每个代理专注于自己的领域，同时通过交接进行协作
- **WithAutonomousMode（）**：允许代理在不等待用户输入的情况下继续，直到达到每个代理轮次限制或达到终止条件为止
- **工具审批 (HITL)**：使用 `ApprovalRequiredAIFunction` 包装敏感工具；工作流会暂停并发出一个带有 `ToolApprovalRequestContent` 的 `RequestInfoEvent`，你可通过 `SendResponseAsync` 进行回复

**Python**

- **动态路由**：代理可以决定哪个代理应根据上下文处理下一次交互
- **HandoffBuilder**：使用自动移交工具注册创建工作流
- **交接工具名称**：Python从目标代理 ID 派生每个工具名称，将字母、数字、下划线和连字符之外的字符替换为下划线，并将结果限制为 64 个字符。 生成的名称必须唯一，并且不能与现有工具冲突。
- **with\_start\_agent（）**：定义代理首先接收用户输入
- **add\_handoff（）**：配置代理之间的特定交接关系
- **enable\_return\_to\_previous（）**：控制用户响应是返回到请求代理还是通过启动代理路由。
- **输出**：默认情况下， `output_from` 设置为 **所有参与者**，因此每个代理的响应都显示为 `"output"` （终端）事件（`AgentResponse` 在非流式处理模式下， `AgentResponseUpdate` 在流式处理模式下）。 若要改为将特定代理指定为中间源，请向 `intermediate_output_from=[agent_a, agent_b]` 传入 `HandoffBuilder`——这会隐式将这些代理降出默认输出集，使其响应变为 `"intermediate"` 事件。 没有重叠错误；降级是静默发生的，也是有意为之。
- **上下文保留**：在过滤工具控制类内容的同时，在切换过程中保留用户内容的语义信息。
- **请求/响应周期**：工作流请求用户输入、处理响应并继续，直到满足终止条件
- **工具审批**：用于需要人工审批的敏感操作
- **函数审批处理**：当智能体调用需要审批的工具时，将发出类型为 `"function_approval_request"` 的 `Content` 对象；使用 `to_function_approval_response(approved=...)` 进行响应
- **创建检查点**：对于可以在进程重启时暂停和恢复的持久工作流，将 `checkpoint_storage=` 传递给 `HandoffBuilder`
- **专业知识**：每个代理专注于自己的领域，同时通过交接进行协作

**Go**

注释

Go 语言对该功能的支持即将推出。 有关最新状态，请参阅 [Agent Framework Go 存储库](https://github.com/microsoft/agent-framework-go) 。

## 转接智能体执行程序

在标准工作流中，在常规用途[智能体执行程序](https://learn.microsoft.com/zh-cn/agent-framework/concepts/workflows/advanced/agent-executor)中包装智能体。与此不同的是，转接业务流程使用专用 `HandoffAgentExecutor`。 此执行程序通过交接特定功能扩展基本代理执行程序：

- **移交工具注入** - 根据配置的移交规则自动在每个代理上注册切换工具，以便代理可以调用用于传输控制的工具。
- **转接函数检测** - 检查智能体针对转接工具调用的响应，并将控制权路由给目标智能体。
- **工具调用筛选** - 在转发到下一个代理之前，筛选出与对话历史记录相关的函数调用和工具结果，防止内部工作流机制混淆模型。
