## 一、计算机工具的待审核安全检查与人工审核接管

### pending_safety_checks 与 ComputerTool.on_safety_check 安全接管机制

> **来源**：[[OpenAI Agents SDK：工具]] · 待审核的计算机安全检查

#### 待审核的计算机安全检查

Responses API 可以在 `computer_call` 中附带 `pending_safety_checks`，标记需要应用审核的安全问题。每项检查都有一个 `id`，还可包含 `code` 和 `message` 字段，用于说明问题类型和详细信息。这些检查由 API 提供，Agents SDK 会将其传给你的回调。有关 `pending_safety_checks` 和 `acknowledged_safety_checks`，请参阅 [Responses API 参考文档](https://developers.openai.com/api/reference/resources/responses/methods/create)；有关应用层的预防措施，请参阅[计算机操作安全指南](https://developers.openai.com/api/docs/guides/tools-computer-use#run-safely)。

配置 [`ComputerTool.on_safety_check`](https://openai.github.io/openai-agents-python/ref/tool/#agents.tool.ComputerTool.on_safety_check)，以决定是否继续执行被标记的计算机调用。只有当调用包含待审核的安全检查时，SDK 才会在执行该调用的操作前调用此回调。

每次调用回调时，都会传入一项 [`ComputerToolSafetyCheckData`](https://openai.github.io/openai-agents-python/ref/tool/#agents.tool.ComputerToolSafetyCheckData)。返回 `True` 表示确认该项检查。返回 `False` 会在执行该调用的操作或截取屏幕截图之前引发 [`UserError`](https://openai.github.io/openai-agents-python/ref/exceptions/#agents.exceptions.UserError)。配置回调后，SDK 要求确认所有报告的检查项。回调可以是同步的，也可以是异步的。

如果省略 `on_safety_check`，SDK 会继续执行，检查项则保持未确认状态。SDK 不会自动提示人工审核。如果你的应用要求审核被标记的调用，请显式配置该回调。例如，以下保守策略会拒绝所有被标记的调用：

```
from agents import AsyncComputer, Computer, ComputerTool
from agents.tool import ComputerToolSafetyCheckData

def reject_flagged_call(data: ComputerToolSafetyCheckData) -> bool:
    return False

def computer_tool_with_safety_checks(computer: Computer | AsyncComputer) -> ComputerTool:
    return ComputerTool(computer=computer, on_safety_check=reject_flagged_call)
```

若要允许审核通过的调用，请将 `reject_flagged_call` 替换为一个回调，由它向应用的审核人员展示 `data.safety_check` 和拟执行的 `data.tool_call`，等待审核决定并返回该决定。遇到未知的检查代码时，也应要求审核。

不含待审核检查的计算机调用不会触发此回调。任何必须适用于每项计算机操作的策略，都应由你的计算机运行框架强制执行。如需获取人工决定，回调必须自行安排交互并返回决定；SDK 不会填充 `RunResult.interruptions`，也不会使用[人工介入](https://openai.github.io/openai-agents-python/zh/human_in_the_loop/)中所述的暂停和恢复流程。

## 二、高风险动作的前置预览审批与运行中人工接管

### Preview—Approve—Commit—Verify 审批流与 Steering / Interrupt 运行中干预

> **来源**：[[AI Agent 工程实践手册：行动、受控执行与验证反馈]] · 6.4.2 引入 HITL 与 6.4.3 审批接入与 Steering/Interrupt/Resume

#### 6.4.2 在真正需要判断的位置引入 HITL

HITL 可以出现在三个层次：

1.  **Plan 审批**：在进入执行前确认目标、范围、方案和影响面。
    
2.  **Action 审批**：对某次具体 Tool、环境或远程 Agent 调用进行批准、拒绝或修改。
    
3.  **结果验收**：对高影响 Artifact 或业务结果做最终签署。
    

审批请求应包含：Agent 想做什么、为什么、以谁的身份、作用于什么对象、预计影响、参数和差异、是否可逆、失败如何处理，以及批准范围是仅本次、当前 Task 还是一类受限动作。用户批准后，Harness 仍要重新校验对象版本和策略，防止等待期间环境已经变化。

不可逆或高影响动作可以统一采用“Preview—Approve—Commit—Verify”模式：Preview 展示接近实际提交的内容和影响；Approve 绑定身份、范围和对象版本；Commit 使用幂等键执行；Verify 查询真实系统状态。无法回滚的动作必须在 Preview 中明确说明，验证失败则进入 Repair、Compensate 或 Escalate，而不是把已发送的请求当作成功。

```mermaid
flowchart LR
    P[Preview<br/>生成差异、目标和影响] --> A[Approve<br/>绑定身份、对象版本和范围]
    A --> C[Commit<br/>使用幂等键执行]
    C --> V[Verify<br/>查询环境事实并交付证据]
    V -->|失败| X[Repair / Compensate / Escalate]

```

#### 6.4.3 把审批接入企业界面

在 SDK 路径中，企业应用可以把 Harness 的工具授权回调接到自有审批界面。下面的 Qoder Agent SDK 示例将 Read 预授权；其他工具按权限规则和运行时策略处理。需要审批的调用通过 canUseTool 交给应用，由应用展示关联任务、工具与参数，并把批准或拒绝结果返回给当前 Tool Use：

```ts
import { accessTokenFromEnv, query } from '@qoder-ai/qoder-agent-sdk';

for await (const message of query({
  prompt: '读取验证报告并生成变更单；写入或提交前必须询问。',
  options: {
    auth: accessTokenFromEnv(),
    permissionMode: 'default',
    allowedTools: ['Read'],
    async canUseTool(toolName, input, context) {
      const approved = await showApprovalDialog({
        taskId: 'remediation-2026-0917', toolName, input,
      });
      if (!approved) {
        return {
          behavior: 'deny',
          message: '用户拒绝了本次操作，请保留草稿并说明未完成项。',
          toolUseID: context.toolUseID,
        };
      }
      return { behavior: 'allow', updatedInput: input,
               toolUseID: context.toolUseID };
    },
  },
})) publish(message);

```

回调只是交互入口，企业后端仍应依据当前登录身份、租户、资源版本和 Policy 再做一次确定性判断。对生产发布，审批结果应生成短时、限定目标的授权，而不是把整个 Session 切换成无条件放行模式。

**Steering、Interrupt 与 Resume。**

人工参与不只发生在审批点。用户还需要在任务运行中追加信息、改变优先级、缩小范围、暂停或取消。Harness 应把 Steering 表示为高优先级任务事件，由第 04 章的状态机在安全点处理；对紧急中断，可以取消可中断行动并阻止新 Action。

恢复前，Harness 要把用户新要求提交到 Task State，判断现有 Plan、权限和后台任务是否仍有效，再重新构建 Context。直接把一条用户消息追加到长历史末尾，可能无法覆盖已经进入执行队列的旧计划。

## 三、界面操作验证与轨迹评估

### 界面操作的验证工具

> **来源**：[[Anthropic：Claude 提示工程最佳实践]] · 提供验证工具

5. **提供验证工具：**随着自主任务长度的增加，Claude 需要在没有持续人工反馈的情况下验证正确性。能让 Claude 验证 UI 工作的工具很有帮助，例如[计算机使用工具](https://platform.claude.com/docs/zh-CN/agents-and-tools/tool-use/computer-use-tool)、[浏览器使用工具](https://platform.claude.com/docs/zh-CN/agents-and-tools/tool-use/browser-use-tool)或浏览器自动化 MCP 服务器。

### 执行轨迹的评估

> **来源**：[[IBM：什么是 AI 智能体测试]] · 轨迹评估

评估智能体轨迹是指评估智能体的推理路径是否连贯恰当，即便最终答案恰好正确。通常，该指标会考察多步推理过程，确认智能体始终保持目标一致，且每一步都符合逻辑。手动测试流程会将人工定义的黄金标准轨迹与智能体的实际执行路径进行比对。开发人员也常借助 LLM 即评判者实现部分流程的自动化。
