**原文链接**　[Microsoft · 工作流检查点](<https://learn.microsoft.com/zh-cn/agent-framework/workflows/checkpoints>)

# Microsoft Agent Framework 工作流程 - 检查点

本页概述了 Microsoft Agent Framework 工作流系统中的 **检查点** 。

## Overview

检查点允许你在执行过程中在特定点保存工作流的状态，并在以后从这些点恢复。 此功能对于以下方案特别有用：

- 长时间运行的工作流，你希望在发生故障时避免丢失进度。
- 需要暂停并稍后恢复执行的长期运行的工作流。
- 出于审核或合规性目的，需要定期保存状态的工作流。
- 需要跨不同环境或实例迁移的工作流。

## 何时创建检查点？

请记住，工作流在 **超级步骤**中执行，如 [工作流执行模型中](https://learn.microsoft.com/zh-cn/agent-framework/concepts/workflows/builder-and-execution#execution-model-supersteps)所述。 检查点在每个超级步骤结束时创建，之后该超级步骤中的所有执行程序都已完成执行。 检查点捕获工作流的整个状态，包括：

- 所有执行器的当前状态
- 下一个超级步骤工作流中的所有待处理消息
- 待处理的请求和响应
- 共享状态

**Python**

注释

从 Python 版本 1.13.0 开始，工作流还会在第一个超级步骤之前创建一个入口检查点来记录工作流输入，并在传递对请求事件的响应时创建另一个条目检查点。 这些检查点使整个工作流运行过程可以被重放。 此版本包含少量中断性变更，会影响依赖迭代计数、消息源 ID 或检查点顺序的应用程序。 现有检查点仍受支持。 有关迁移详细信息，请参阅[将工作流检查点升级到 1.13.0](https://learn.microsoft.com/zh-cn/agent-framework/support/upgrade/python-1-13-0-workflow-checkpoint-upgrade-guide) Python。

## 捕获检查点

**C#**

若要启用检查点机制，需要在运行工作流时提供 `CheckpointManager`。 然后，可以通过 `SuperStepCompletedEvent` 或运行时的 `Checkpoints` 属性来访问检查点。

```csharp
using Microsoft.Agents.AI.Workflows;

// Create a checkpoint manager to manage checkpoints
CheckpointManager checkpointManager = CheckpointManager.CreateInMemory();

// Run the workflow with checkpointing enabled
StreamingRun run = await InProcessExecution
    .RunStreamingAsync(workflow, input, checkpointManager)
    .ConfigureAwait(false);
await foreach (WorkflowEvent evt in run.WatchStreamAsync().ConfigureAwait(false))
{
    if (evt is SuperStepCompletedEvent superStepCompletedEvt)
    {
        // Access the checkpoint
        CheckpointInfo? checkpoint = superStepCompletedEvt.CompletionInfo?.Checkpoint;
    }
}

// Checkpoints can also be accessed from the run directly
IReadOnlyList<CheckpointInfo> checkpoints = run.Checkpoints;
```

**Python**

若要启用检查点，创建工作流时需要提供 `CheckpointStorage`。 然后，可以通过存储访问检查点。 代理框架提供三个内置实现 - 选择符合持久性和部署需求的实现：

| Provider | Package | Durability | 最适用于 |
| --- | --- | --- | --- |
| `InMemoryCheckpointStorage` | `agent-framework` | 仅限于进程内 | 测试、演示、短期工作流 |
| `FileCheckpointStorage` | `agent-framework` | 本地磁盘 | 单机工作流，本地开发 |
| `CosmosCheckpointStorage` | `agent-framework-azure-cosmos` | Azure Cosmos DB | 生产、分布式、跨进程工作流 |

这三者都实现相同的 `CheckpointStorage` 协议，因此无需更改工作流或执行程序代码即可交换提供程序。

内置编排构建器接受一个可选的 `name` 参数，该参数会成为工作流名称，用于对检查点进行分组和发现。 其稳定默认值为`Concurrent`、`Sequential`、`GroupChat`和`Handoff``Magentic`。 当多个相同编排类型的工作流共享检查点存储时，请设置显式名称。 列出或恢复其检查点时，请使用同一名称。

#### [内存中](https://learn.microsoft.com/zh-cn/agent-framework/workflows/checkpoints#tab/py-ckpt-inmemory)
`InMemoryCheckpointStorage` 将检查点保留在进程内存中。 最适合用于测试、演示以及无需在重启后保持数据持久性的短期工作流。

```python
from agent_framework import (
    InMemoryCheckpointStorage,
    WorkflowBuilder,
)

# Create a checkpoint storage to manage checkpoints
checkpoint_storage = InMemoryCheckpointStorage()

# Build a workflow with checkpointing enabled
builder = WorkflowBuilder(start_executor=start_executor, checkpoint_storage=checkpoint_storage)
builder.add_edge(start_executor, executor_b)
builder.add_edge(executor_b, executor_c)
builder.add_edge(executor_b, end_executor)
workflow = builder.build()

# Run the workflow
async for event in workflow.run(input, stream=True):
    ...

# Access checkpoints from the storage
checkpoints = await checkpoint_storage.list_checkpoints(workflow_name=workflow.name)
```

#### [文件](https://learn.microsoft.com/zh-cn/agent-framework/workflows/checkpoints#tab/py-ckpt-file)
`FileCheckpointStorage` 将检查点保存到磁盘上的本地目录。 最适合需要在进程重启后仍能正常运行的单机工作流，以及本地开发场景。

```python
from agent_framework import (
    FileCheckpointStorage,
    WorkflowBuilder,
)

# Create a checkpoint storage backed by a directory on disk.
# storage_path is required — there is no default directory.
checkpoint_storage = FileCheckpointStorage("/var/lib/agent-framework/checkpoints")

# Build a workflow with checkpointing enabled
builder = WorkflowBuilder(start_executor=start_executor, checkpoint_storage=checkpoint_storage)
builder.add_edge(start_executor, executor_b)
builder.add_edge(executor_b, executor_c)
builder.add_edge(executor_b, end_executor)
workflow = builder.build()

# Run the workflow
async for event in workflow.run(input, stream=True):
    ...

# Access checkpoints from the storage
checkpoints = await checkpoint_storage.list_checkpoints(workflow_name=workflow.name)
```

`FileCheckpointStorage` 仅接受相对 `checkpoint_id` 值。 在路径解析之前，绝对、根和驱动器前缀 ID 会引发 `ValueError` 。 继续传递绝对目录或相对目录作为 `storage_path`；此限制适用于检查点 ID，不适用于存储目录。

在写入之前，`FileCheckpointStorage.save()` 会验证编码后的检查点是否可以在该存储实例的 `allowed_checkpoint_types` 下恢复。 如果同一实例无法解码检查点，它会引发 `WorkflowCheckpointException` 并拒绝保存。 `list_checkpoints()`、`list_checkpoint_ids()` 和 `get_latest()` 操作使用相同的解码路径，并始终跳过格式错误或因其他原因无法解码的检查点文件。

有关限制可通过  参数反序列化哪些Python类型的指南，请参阅 `allowed_checkpoint_types` 部分。

#### [Azure Cosmos DB](https://learn.microsoft.com/zh-cn/agent-framework/workflows/checkpoints#tab/py-ckpt-cosmos)
`CosmosCheckpointStorage`将检查点保存到Azure Cosmos DB NoSQL。 最适合需要持久跨进程检查点机制的生产和分布式工作流。 安装可选的提供程序包：

```bash
pip install agent-framework-azure-cosmos --pre
```

数据库和容器会在首次使用时自动创建，并使用 `/workflow_name` 作为分区键，以便更高效地按工作流查询。 建议的身份验证模式是通过 Azure `TokenCredential`（如 `DefaultAzureCredential`）实现的托管标识/RBAC：

```python
from azure.identity.aio import DefaultAzureCredential
from agent_framework import WorkflowBuilder
from agent_framework_azure_cosmos import CosmosCheckpointStorage

# CosmosCheckpointStorage is an async context manager — it closes the underlying
# Cosmos client on exit when it created the client itself.
async with (
    DefaultAzureCredential() as credential,
    CosmosCheckpointStorage(
        endpoint="https://<account>.documents.azure.com:443/",
        credential=credential,
        database_name="agent-framework",
        container_name="workflow-checkpoints",
    ) as checkpoint_storage,
):
    # Build a workflow with checkpointing enabled
    builder = WorkflowBuilder(start_executor=start_executor, checkpoint_storage=checkpoint_storage)
    builder.add_edge(start_executor, executor_b)
    builder.add_edge(executor_b, executor_c)
    builder.add_edge(executor_b, end_executor)
    workflow = builder.build()

    # Run the workflow
    async for event in workflow.run(input, stream=True):
        ...

    # Access checkpoints from the storage
    checkpoints = await checkpoint_storage.list_checkpoints(workflow_name=workflow.name)
```

帐户密钥身份验证也支持通过直接将密钥作为`credential`参数传递。

```python
from agent_framework_azure_cosmos import CosmosCheckpointStorage

checkpoint_storage = CosmosCheckpointStorage(
    endpoint="https://<account>.documents.azure.com:443/",
    credential="<your-account-key>",
    database_name="agent-framework",
    container_name="workflow-checkpoints",
)
```

还可以完全通过环境变量提供连接详细信息：

| Variable | 说明 |
| --- | --- |
| `AZURE_COSMOS_ENDPOINT` | Cosmos DB 帐户终结点 |
| `AZURE_COSMOS_DATABASE_NAME` | 数据库名称 |
| `AZURE_COSMOS_CONTAINER_NAME` | 容器名称 |
| `AZURE_COSMOS_KEY` | 帐户密钥（可选（如果使用Azure凭据） |

`CosmosCheckpointStorage` 如果应用程序已管理 Cosmos 客户端生命周期，则还接受预先创建的 `CosmosClient` （通过 `cosmos_client=`）或 `ContainerProxy` （通过 `container_client=`）。

在编写文档或创建 Cosmos 资源之前，`CosmosCheckpointStorage.save()` 会验证编码的检查点是否可以在其 `allowed_checkpoint_types` 下由同一存储实例还原。 当编码失败或不允许所需的应用程序类型时，它会引发错误 `WorkflowCheckpointException` 并拒绝保存。 这与`FileCheckpointStorage`保存时验证匹配。

---

**Go**

若要启用检查点，请使用检查点管理器配置执行环境。 随后，可以从 `workflow.SuperStepCompletedEvent` 访问检查点，或者通过运行的检查点列表进行访问。

```go
checkpointManager := checkpoint.NewInMemoryManager()

run, err := inproc.Default.
    WithCheckpointing(checkpointManager).
    RunStreaming(ctx, wf, input)
if err != nil {
    return err
}
defer run.Close(ctx)

var checkpoints []workflow.CheckpointInfo
for evt, err := range run.WatchStream(ctx) {
    if err != nil {
        return err
    }
    if completed, ok := evt.(workflow.SuperStepCompletedEvent); ok && completed.CompletionInfo != nil {
        if completed.CompletionInfo.CheckpointInfo != nil {
            checkpoints = append(checkpoints, *completed.CompletionInfo.CheckpointInfo)
        }
    }
}

// Checkpoints can also be accessed from the run directly.
checkpoints = run.Checkpoints()
```

## 从检查点恢复

**C#**

可以直接在同一次运行中从特定检查点恢复工作流。

```csharp
// Assume we want to resume from the 6th checkpoint
CheckpointInfo savedCheckpoint = run.Checkpoints[5];
// Restore the state directly on the same run instance.
await run.RestoreCheckpointAsync(savedCheckpoint).ConfigureAwait(false);
await foreach (WorkflowEvent evt in run.WatchStreamAsync().ConfigureAwait(false))
{
    if (evt is WorkflowOutputEvent workflowOutputEvt)
    {
        Console.WriteLine($"Workflow completed with result: {workflowOutputEvt.Data}");
    }
}
```

**Python**

可以直接在同一工作流实例上从特定检查点恢复工作流。

```python
# Assume we want to resume from the 6th checkpoint
saved_checkpoint = checkpoints[5]
async for event in workflow.run(checkpoint_id=saved_checkpoint.checkpoint_id, stream=True):
    ...
```

**Go**

可以直接在同一运行中，将流式运行恢复到特定的检查点。

```go
// Assume we want to resume from the 6th checkpoint.
savedCheckpoint := checkpoints[5]
if err := run.RestoreCheckpoint(ctx, savedCheckpoint); err != nil {
    return err
}

for evt, err := range run.WatchStream(ctx) {
    if err != nil {
        return err
    }
    if outputEvent, ok := evt.(workflow.OutputEvent); ok {
        fmt.Printf("Workflow completed with result: %v\n", outputEvent.Output)
    }
}
```

## 从检查点解除冻结

从检查点恢复的工作流必须保留创建该检查点的工作流拓扑和执行器标识。 执行程序标识的解析方式取决于 SDK 和执行程序类型。

**C#**

或者，可以将工作流从检查点解除冻结到新的运行实例。

```csharp
// A rehydrated workflow must preserve the topology and executor identities of the workflow that
// created the checkpoint. This executor-only workflow rebuilds identically because its executors
// use fixed ids. Agent-based workflows must recreate each local agent with the same
// ChatClientAgentOptions.Id (and, if set, the same Name), otherwise the executor ids no longer
// match the checkpoint and resume fails.
var newWorkflow = WorkflowFactory.BuildWorkflow();
const int CheckpointIndex = 5;
Console.WriteLine($"\n\nHydrating a new workflow instance from the {CheckpointIndex + 1}th checkpoint.");
CheckpointInfo savedCheckpoint = checkpoints[CheckpointIndex];

await using StreamingRun newCheckpointedRun =
    await InProcessExecution.ResumeStreamingAsync(newWorkflow, savedCheckpoint, checkpointManager);
```

重要

传递给 `ResumeStreamingAsync` 的工作流必须与创建检查点的工作流具有相同的结构和执行程序标识。 如果工作流包含跨请求、依赖项注入范围、进程或部署重新构造的本地 `ChatClientAgent` 实例，请为每个代理分配一个稳定的 `ChatClientAgentOptions.Id`代理。 如果代理还设置了一个 `Name`，也要保持该 `Name` 不变。

例如，分配表示代理逻辑角色的 ID：

```csharp
// Give each agent a stable, unique Id so its workflow executor identity stays the same when the
// workflow is reconstructed (for example per request or dependency-injection scope), which keeps
// checkpoints resumable. If an agent also has a Name, keep that stable too, since the executor
// identity includes it. Use a fixed logical role here, not a conversation, request, or user id.
internal const string IntakeAgentName = "Assistant";
public AIAgent IntakeAgent { get; } = chatClient.AsAIAgent(new ChatClientAgentOptions
{
    Id = "intake-agent",
    Name = IntakeAgentName,
    ChatOptions = new()
    {
        Instructions =
            """
            You receive a user request and are responsible for routing to the correct initial expert agent.
            """,
    },
});
```

将此模式应用于参与工作流的每个代理。 代理 ID 在工作流中必须唯一，并且必须在重新构造同一逻辑代理时重复使用。 不要使用会话 ID、请求 ID、用户 ID、个人身份信息或机密作为代理 ID。

设置代理`Name`时，当前.NET工作流执行程序标识派生自其`Name`和`Id`，因此更改任一值会使重新生成的工作流与检查点不兼容。 分配稳定值并不能修复使用不同或随机生成的 ID 创建的检查点；应改为启动新会话，并重新建立检查点谱系。

相关场景请参阅 [作为代理的工作流](https://learn.microsoft.com/zh-cn/agent-framework/workflows/as-agents#session-serialization-and-resumption) 和 [交接编排](https://learn.microsoft.com/zh-cn/agent-framework/workflows/orchestrations/handoff#define-your-specialized-agents)。

**Python**

也可以从检查点解除冻结新的工作流实例。

```python
from agent_framework import WorkflowBuilder

builder = WorkflowBuilder(start_executor=start_executor)
builder.add_edge(start_executor, executor_b)
builder.add_edge(executor_b, executor_c)
builder.add_edge(executor_b, end_executor)
# This workflow instance doesn't require checkpointing enabled.
workflow = builder.build()

# Assume we want to resume from the 6th checkpoint
saved_checkpoint = checkpoints[5]
async for event in workflow.run(
    checkpoint_id=saved_checkpoint.checkpoint_id,
    checkpoint_storage=checkpoint_storage,
    stream=True,
):
    ...
```

**Go**

也可以从检查点解除冻结新的工作流实例。

```go
// Assume we want to resume from the 6th checkpoint
savedCheckpoint := checkpoints[5]
newWorkflow := buildWorkflow()

newRun, err := inproc.Default.
    WithCheckpointing(checkpointManager).
    ResumeStreaming(ctx, newWorkflow, savedCheckpoint)
if err != nil {
    return err
}
defer newRun.Close(ctx)

for evt, err := range newRun.WatchStream(ctx) {
    if err != nil {
        return err
    }
    if outputEvent, ok := evt.(workflow.OutputEvent); ok {
        fmt.Printf("Workflow completed with result: %v\n", outputEvent.Output)
    }
}
```

## 保存执行程序状态

**C#**

为确保在检查点中捕获执行程序的状态，执行器必须重写 `OnCheckpointingAsync` 方法，并将其状态保存到工作流上下文。

```csharp
using Microsoft.Agents.AI.Workflows;

internal sealed partial class CustomExecutor() : Executor("CustomExecutor")
{
    private const string StateKey = "CustomExecutorState";

    private List<string> messages = new();

    [MessageHandler]
    private async ValueTask HandleAsync(string message, IWorkflowContext context)
    {
        this.messages.Add(message);
        // Executor logic...
    }

    protected override ValueTask OnCheckpointingAsync(IWorkflowContext context, CancellationToken cancellation = default)
    {
        return context.QueueStateUpdateAsync(StateKey, this.messages);
    }
}
```

此外，为确保在从检查点恢复时正确还原状态，执行程序必须重写 `OnCheckpointRestoredAsync` 方法，并从工作流上下文加载其状态。

```csharp
protected override async ValueTask OnCheckpointRestoredAsync(IWorkflowContext context, CancellationToken cancellation = default)
{
    this.messages = await context.ReadStateAsync<List<string>>(StateKey).ConfigureAwait(false);
}
```

**Python**

公共 `AgentExecutorCheckpointState``TypedDict` 描述了内置 `AgentExecutor` 保存和恢复的状态：

- `cache`：在下一个代理调用之前缓冲的消息。
- `full_conversation`：以前的输入以及最新运行中的助手或工具输出。
- `agent_session`：序列化代理会话。
- `pending_agent_requests`：外部代理请求按请求 ID 进行密钥处理。
- `pending_responses_to_agent`：等待发送到代理的排队响应。

缺失的已知字段将使用其默认值，包括在 ``agent_session`` 缺失时创建新的代理会话。 系统忽略未知字段。 格式错误的已知字段会引发 `WorkflowCheckpointException`。

对于自定义执行器，请为其检查点状态定义专用的 `TypedDict`，并验证 `on_checkpoint_restore` 中的已知字段。 对于格式不正确的检查点数据，引发 `WorkflowCheckpointException`。

若要在检查点中保存自定义执行器的状态，请重写 `on_checkpoint_save` 方法，并以字典形式返回该状态。

```python
class CustomExecutor(Executor):
    def __init__(self, id: str) -> None:
        super().__init__(id=id)
        self._messages: list[str] = []

    @handler
    async def handle(self, message: str, ctx: WorkflowContext):
        self._messages.append(message)
        # Executor logic...

    async def on_checkpoint_save(self) -> dict[str, Any]:
        return {"messages": self._messages}
```

此外，为确保在从检查点恢复时正确还原状态，执行程序必须重写 `on_checkpoint_restore` 方法，并从提供的状态提供程序还原其状态。

```python
async def on_checkpoint_restore(self, state: dict[str, Any]) -> None:
    self._messages = state.get("messages", [])
```

**Go**

若要确保在检查点中捕获执行程序状态，请通过工作流上下文将检查点挂钩附加到执行程序并存储状态。

```go
type customExecutor struct {
    messages []string
}

func (e *customExecutor) Handle(message string) {
    e.messages = append(e.messages, message)
}

func (e *customExecutor) OnCheckpoint(ctx *workflow.Context) error {
    return ctx.QueueStateUpdate("CustomExecutorState", "", slices.Clone(e.messages))
}
```

还原 `OnCheckpointRestoredFunc` 中的状态：

```go
func (e *customExecutor) OnCheckpointRestored(ctx *workflow.Context) error {
    value, err := ctx.ReadState("CustomExecutorState", "")
    if err != nil {
        return err
    }
    if value == nil {
        e.messages = nil
        return nil
    }

    messages, ok := value.([]string)
    if !ok {
        return fmt.Errorf("unexpected custom executor state type %T", value)
    }
    e.messages = slices.Clone(messages)
    return nil
}

executorState := &customExecutor{}
custom := workflow.NewExecutor("CustomExecutor", executorState).Extend(&workflow.Executor{
    OnCheckpointFunc:         executorState.OnCheckpoint,
    OnCheckpointRestoredFunc: executorState.OnCheckpointRestored,
}).Bind()
```

## 安全注意事项

重要

检查点存储是信任边界。 无论是使用内置存储实现还是自定义存储实现，都必须将存储后端视为受信任的专用基础结构。 **从不受信任或可能篡改的源加载检查点。**

**C#**

确保适当保护用于检查点的存储位置。 只有经过授权的服务和用户才能读取或写入检查点数据。

**Python**

### Pickle 序列化

`FileCheckpointStorage`，`CosmosCheckpointStorage`并使用`FoundryCheckpointStore`Python的[`pickle`](https://docs.python.org/3/library/pickle.html)模块序列化非 JSON 本机状态，例如数据类、日期/时间和自定义对象。 为降低反序列化期间任意代码执行的风险，这三个存储默认都使用 **受限反序列化器**。 在反序列化期间，仅允许使用内置的一组安全 Python 类型（基元、`datetime`、`uuid`、`Decimal`、常见集合等）以及受支持的 Agent Framework 或 OpenAI SDK 类型。 模块前缀允许列表仅适用于类型：辅助函数和其他非类型的全局项都会被拒绝。

代理框架会在对框架原生对象进行 pickle 序列化之前，省略其瞬态 `None` 值，并将这些字段恢复为 `raw_representation`。 任何其他不受支持的类型都会导致反序列化失败并出现 `WorkflowCheckpointException`。

在加载包含业务流程状态的检查点之前，从 `agent_framework.orchestrations` 中导入内置业务流程类。 加载编排包时，会自动注册其框架自有类型，因此无需将这些类型添加到 `allowed_checkpoint_types` 中。

若要允许其他特定于应用程序的类型，请使用`allowed_checkpoint_types`格式通过`"module:qualname"`参数传递这些类型：

```python
from agent_framework import FileCheckpointStorage

storage = FileCheckpointStorage(
    "/tmp/checkpoints",
    allowed_checkpoint_types=[
        "my_app.models:SafeState",
        "my_app.models:UserProfile",
        "zoneinfo:ZoneInfo",
    ],
)
```

每个 `allowed_checkpoint_types` 条目都必须解析为类型。 添加模块级函数或其他非类型全局函数不会使全局反序列化。

当已检查点化的`zoneinfo:ZoneInfo`值使用 IANA 时区时，添加`datetime`。 仅当允许列表类型时 `ZoneInfo` ，受限解码器才允许确切的标准库重建路径。 运行时还必须具有所需的时区数据。

`CosmosCheckpointStorage` 接受相同的参数：

```python
from azure.identity.aio import DefaultAzureCredential
from agent_framework_azure_cosmos import CosmosCheckpointStorage

storage = CosmosCheckpointStorage(
    endpoint="https://my-account.documents.azure.com:443/",
    credential=DefaultAzureCredential(),
    database_name="agent-db",
    container_name="checkpoints",
    allowed_checkpoint_types=[
        "my_app.models:SafeState",
        "my_app.models:UserProfile",
    ],
)
```

`FoundryCheckpointStore` 也接受 `allowed_checkpoint_types`。 当 `InvocationsWorkflowHostServer` 或 `ResponsesWorkflowHostServer` 管理工作流检查点时，使用此参数创建一个 `CheckpointStoreProvider`，并通过 `checkpoint_store_provider` 传递该提供程序。

若要在当前Python进程中为每个受限检查点解码器注册类型，请将类传递给`register_checkpoint_type()`：

```python
from agent_framework import register_checkpoint_type
from my_app.models import SafeState

register_checkpoint_type(SafeState)
```

全局注册也适用于调用之前创建的存储实例。 相比之下，`allowed_checkpoint_types` 仅适用于检查点存储实例或接收它的 `CheckpointStoreProvider`。 在代码配置存储时，优先使用每存储参数或每提供程序参数。 仅当代码无法配置存储实例或提供程序时，才使用全局注册。 在加载包含该类型的检查点之前，请先注册该类型。

这两种机制都会扩展受限反序列化器的允许列表；但二者都不能让不受信任的 pickle 数据变得安全。 仅注册受信任的应用类，因为被允许的类可以定义自定义的 pickle 重建行为。 全局注册会增加进程中每个受限检查点负载的反序列化图面，因此请将全局注册表保持在所需的最小集内。

如果您的威胁模型完全不允许使用基于 pickle 的序列化，请使用 `InMemoryCheckpointStorage` 或实现采用替代序列化策略的自定义 `CheckpointStorage`。

### 存储位置责任

`FileCheckpointStorage` 需要显式 `storage_path` 参数 - 没有默认目录。 虽然框架根据路径遍历攻击进行验证，但保护存储目录本身（文件权限、静态加密、访问控制）是开发人员的责任。 只有经过授权的进程才能对检查点目录具有读取或写入访问权限。

`CosmosCheckpointStorage`依赖于存储Azure Cosmos DB。 尽可能使用托管标识/RBAC，将数据库和容器范围限定为工作流服务，并在使用基于密钥的身份验证时轮换帐户密钥。与文件存储一样，只有经过授权的主体才能对保存检查点文档的 Cosmos DB 容器拥有读取或写入访问权限。

**Go**

Go 检查点管理器将检查点状态序列化为 JSON，但检查点存储仍然属于受信任的应用程序状态。 如果使用 `checkpoint.NewFileSystemJSONStore`，请将检查点文件存储在受保护的目录中，并仅限制对授权进程的读/写访问。 自定义存储负责自己的访问控制、完整性和持续性保证。
