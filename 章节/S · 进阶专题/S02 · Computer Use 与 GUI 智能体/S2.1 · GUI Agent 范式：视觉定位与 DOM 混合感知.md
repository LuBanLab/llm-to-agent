## 一、基于视觉截图与界面原语的 ComputerTool 交互范式

### Responses API 计算机工具协议与 Computer / AsyncComputer 动作原语

> **来源**：[[OpenAI Agents SDK：工具]] · ComputerTool 与 Responses API 的计算机工具

#### ComputerTool 与 Responses API 的计算机工具

`ComputerTool` 仍是本地运行框架：你需要提供 [`Computer`](https://openai.github.io/openai-agents-python/ref/computer/#agents.computer.Computer) 或 [`AsyncComputer`](https://openai.github.io/openai-agents-python/ref/computer/#agents.computer.AsyncComputer) 的实现，SDK 会将该框架接入 OpenAI Responses API 的计算机工具接口。

下面的示例使用 [`gpt-6.1-terra`](https://developers.openai.com/api/docs/models/gpt-6.1-terra) 解读屏幕截图并选择浏览器操作。你也可以省略 `model`，使用[已配置的默认模型或内置默认模型](https://openai.github.io/openai-agents-python/zh/models/#computertool-model-selection)。请确保所选模型支持计算机操作。

对于支持正式版 (GA) 计算机工具的模型，SDK 会发送 `{"type": "computer"}`。对于发往较早的 `computer-use-preview` 模型的请求，SDK 则继续发送预览版载荷 `{"type": "computer_use_preview", "environment": ..., "display_width": ..., "display_height": ...}`。这与平台[从 `computer-use-preview` 迁移](https://developers.openai.com/api/docs/guides/tools-computer-use-integration#migration-from-computer-use-preview)的方式一致：

- 模型：`computer-use-preview` -> `gpt-6.1-terra`
- 工具选择器：`computer_use_preview` -> `computer`
- 计算机调用格式：每个 `computer_call` 包含一个 `action` -> 在 `computer_call` 上批量提供 `actions[]`
- 截断：预览版路径要求 `ModelSettings(truncation="auto")` -> 正式版路径不再要求

SDK 根据 Responses 请求指定的模型选择计算机工具载荷。

如果存在 [`ComputerTool`](https://openai.github.io/openai-agents-python/ref/tool/#agents.tool.ComputerTool)，则 `tool_choice="computer"`、`"computer_use"` 和 `"computer_use_preview"` 均可使用，并会统一转换为与请求实际使用的模型相匹配的内置选择器。如果没有 `ComputerTool`，这些字符串仍按普通函数名称处理。

当 `ComputerTool` 由 [`ComputerProvider`](https://openai.github.io/openai-agents-python/ref/tool/#agents.tool.ComputerProvider) 工厂提供支持时，这一区别很重要。正式版 `computer` 载荷在序列化时不需要 `environment` 或屏幕尺寸，因此可以在工厂创建 `Computer` 或 `AsyncComputer` 实例之前完成序列化。兼容预览版的序列化仍需要已解析的 `Computer` 或 `AsyncComputer` 实例，以便 SDK 发送 `environment`、`display_width` 和 `display_height`。

运行时，两条路径仍使用同一个本地运行框架。预览版响应会生成 `computer_call` 项，每项包含一个 `action`；正式版响应可以批量提供 `actions[]`，SDK 会按顺序执行这些操作，再生成一个 `computer_call_output` 屏幕截图项。有关可运行的 Playwright 框架，请参阅 `examples/tools/computer_use.py`。

```
from agents import Agent, ApplyPatchTool, ComputerTool, ShellTool
from agents.computer import AsyncComputer
from agents.editor import ApplyPatchResult, ApplyPatchOperation, ApplyPatchEditor

class NoopComputer(AsyncComputer):
    environment = "browser"
    dimensions = (1024, 768)

    async def screenshot(self):
        return ""

    async def click(self, x, y, button): ...
    async def double_click(self, x, y): ...
    async def scroll(self, x, y, scroll_x, scroll_y): ...
    async def type(self, text): ...
    async def wait(self): ...
    async def move(self, x, y): ...
    async def keypress(self, keys): ...
    async def drag(self, path): ...

class NoopEditor(ApplyPatchEditor):
    async def create_file(self, op: ApplyPatchOperation):
        return ApplyPatchResult(status="completed")

    async def update_file(self, op: ApplyPatchOperation):
        return ApplyPatchResult(status="completed")

    async def delete_file(self, op: ApplyPatchOperation):
        return ApplyPatchResult(status="completed")

async def run_shell(request):
    return "shell output"

agent = Agent(
    name="Local tools agent",
    tools=[
        ShellTool(executor=run_shell),
        ApplyPatchTool(editor=NoopEditor()),
        ComputerTool(computer=NoopComputer()),
    ],
    # Optional: omit this argument to use the configured or built-in default model.
    model="gpt-6.1-terra",
)
```

### 屏幕截图与局部区域识别

> **来源**：[[Anthropic：Claude 提示工程最佳实践]] · 改进的视觉能力

与先前的 Claude 模型相比，Claude Opus 4.5 和 Claude Opus 4.6 具有改进的视觉能力。它们在图像处理和数据提取任务上表现更好，尤其是当上下文中存在多张图像时。这些改进也延伸到计算机使用场景，模型能够更可靠地解读屏幕截图和 UI 元素。您还可以通过将视频拆分为帧来使用这些模型分析视频。

一种已被证明能进一步提升表现的有效技术是为 Claude 提供裁剪工具或[智能体技能](https://platform.claude.com/docs/zh-CN/agents-and-tools/agent-skills/overview)。测试表明，当 Claude 能够"放大"图像的相关区域时，图像评估结果会持续提升。Anthropic 已创建了一份[裁剪工具示例](https://platform.claude.com/cookbook/multimodal-crop-tool)。

## 二、Browser 与 Computer Use 的环境能力定位与视觉误判风险

### Browser、Computer Use 与结构化 Tool 的能力对比及核心风险边界

> **来源**：[[AI Agent 工程实践手册：行动、受控执行与验证反馈]] · 6.3 执行环境与 Sandbox 契约

#### 6.3 执行环境与 Sandbox 契约

Agent 不只通过业务 API 行动，还可能直接使用 File、Shell、Code Interpreter、Browser 和 Computer Use。这些能力给模型提供了通用操作空间，也显著扩大了副作用和攻击面。Harness 需要声明完成任务所需的 Environment，Runtime 与 Sandbox 则负责真正创建、隔离和销毁它。

| 环境能力 | 典型用途 | 主要风险 | 必要控制 |
| --- | --- | --- | --- |
| File | 读取、搜索、修改工作区文件 | 越界读取、覆盖、路径穿越、敏感文件泄漏 | 根目录、读写范围、版本和变更集 |
| Shell | 执行命令、构建、测试和系统检查 | 任意代码、进程逃逸、网络与 Secret 暴露 | 命令策略、用户权限、资源和网络隔离 |
| Code Interpreter | 数据处理、代码运行与文件生成 | 不受控依赖、资源耗尽、恶意输入执行 | 临时环境、包策略、CPU/内存/时间限制 |
| Browser | 页面检索、表单和 Web 系统操作 | Prompt Injection、会话劫持、误提交 | 域名策略、下载隔离、操作确认、内容信任标记 |
| Computer Use | 操作通用桌面和应用 | 影响面难预测、视觉误判、不可逆操作 | 应用范围、屏幕/输入隔离、预览与人工确认 |

Tool 常把复杂操作压缩成受 Schema 约束的业务动作，环境接口则更通用、更灵活。能用窄 Tool 完成的高风险动作，通常不应优先开放通用 Shell 或 Computer Use；当企业需要处理长尾应用和非结构化工作区时，再用 Sandbox 把通用能力限制在可接受边界内。
