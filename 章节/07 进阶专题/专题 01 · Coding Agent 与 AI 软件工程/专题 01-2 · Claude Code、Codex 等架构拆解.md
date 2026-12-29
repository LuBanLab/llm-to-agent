## 一、主流 AI 代码生成平台与 Coding Agent 代表

### AI 代码生成原理、挑战及主流工具（Claude Code、Codex、Cursor、Copilot 等）

> **来源**：[[IBM：什么是 AI 代码生成]]

#### AI 代码生成定义

AI 代码生成利用人工智能（通常是大型语言模型 (LLM)），根据自然语言指令或部分代码片段自动生成计算机代码。

利用生成式 AI 提供代码建议并实时自动补全源代码，有助于简化软件开发流程。程序员输入描述代码功能的文本提示后，生成式 AI 工具会自动生成相应代码。它还能使旧版代码现代化，并将代码从一种编程语言翻译成另一种编程语言。AI 代码生成工具可以帮助调试编码错误，发现重构和优化机会，以提升代码的可读性和可维护性，并识别潜在的安全漏洞。

#### AI 代码生成是如何工作的？

由于近年来在 LLM 和自然语言处理 (NLP) 领域取得突破，生成式 AI 得以应用于代码生成。它利用机器学习算法和大型神经网络，这些网络经过大量多样化源代码数据集训练，而这些源代码通常来自开源项目。

代码大型语言模型根据前序代码标记的上下文，学习预测代码序列中的下一个标记。这使模型能够掌握各种编程语言背后的语法、语义和模式。它们还会考虑不同代码元素之间的关系，例如数据与控制结构、函数与变量之间的关系，从而生成符合语法规则的代码。

程序员输入描述代码功能需求的自然语言提示。生成式 AI 工具利用自然语言处理技术分析提示背后的意图，并基于所学知识提供相关代码行或完整函数建议。

#### 使用生成式 AI 进行编码有哪些好处？

生成式 AI 系统旨在辅助开发人员，而非取代他们。因此，AI 代码生成为软件开发团队带来了以下优势：

- 加快开发工作流

- 提高开发人员工作效率

- 降低编码门槛

##### 加速开发工作流程

将 AI 引入软件开发生命周期的编码阶段，有助于加快软件发布速度。AI 代码生成工具可帮助程序员更快完成编码，自动执行重复性任务，例如编写 API 配置、身份验证流程、类声明、数据库连接、框架组件脚手架和错误处理等样板代码。

##### 提高开发人员效率

通过处理日常编码任务，生成式 AI 工具使开发人员能够专注于更高价值的工作。许多 AI 代码生成平台还可与大多数集成开发环境 (IDE) 无缝集成。这有助于程序员保持专注状态，减少上下文切换，并节省认知精力。

##### 让编码更易上手

生成式 AI 可以帮助各种技能水平的开发人员（无论是初学者还是专家）更轻松地编写代码。即使非开发人员也可以利用这些工具创建原型。

#### AI 代码生成面临哪些挑战？

AI 生成的代码仍可能存在缺陷。软件工程团队在将生成式 AI 纳入开发工作流程时，需要注意以下一些潜在问题：

- 代码质量问题

- 技能和专业能力下降

- 安全问题

##### 代码质量问题

AI 驱动的编码软件可能生成存在错误、重复、不准确或不必要的代码。开发人员必须审查 AI 生成的代码，并通过严格的单元测试验证其正确性。

团队还可以考虑基于整个项目代码库对 AI 模型进行微调，并利用检索增强生成 (RAG) 访问最新的编码标准、文档和代码风格指南，从而增强上下文理解能力并保持代码质量。

##### 技能和专业知识下降

过度依赖 AI 编码工具可能会削弱开发人员的技能和专业能力。程序员必须将 AI 视为辅助工具，依靠自身的批判性思维和问题解决能力，做出经过充分判断的编码决策。

##### 安全问题

AI 编码助手可能会无意中引入安全漏洞。防范这些漏洞需要进行全面的代码审查和严格的安全测试。

开发人员还必须提供明确的提示词，在说明功能需求的同时指定安全要求。RAG 还可以用于将生成式 AI 工具与安全编码标准相结合。

#### 生成式 AI 编码与低代码和无代码有何不同？

生成式 AI、低代码和无代码都提供了快速生成代码的方法。但是低代码和无代码工具依赖于预构建的模板和组件库。这些工具使不具备编码技能的用户能够使用可视化界面和直观的操作方式，例如拖放操作。通过使用这些工具，用户可以快速高效地创建和修改应用程序，而实际代码则隐藏在后台运行。

但是，生成式 AI 代码软件不使用组件模板和库。该软件分析开发人员的自然语言提示，并从头生成可实现所需结果的代码片段。

虽然低代码和无代码工具通常面向非开发人员和业务用户，但专业开发人员和其他用户也可以使用 AI 代码生成软件。

#### AI 代码生成工具示例

生成式 AI 编码平台有众多选择。开发团队必须考虑满足其需求的功能、与技术栈的兼容性，以及这些系统如何融入其工作流。

以下是一些流行的 AI 代码生成工具：

- Claude Code

- Codex

- Cursor

- GitHub Copilot

- Google Antigravity

- Tabnine

##### Claude Code

Claude Code 由 Anthropic 的 AI 模型提供支持，并针对代码生成和理解进行了优化。它可以对代码仓库中的多个文件进行协调修改。Claude Code 运行于终端环境中，可与命令行界面 (CLI) 工具配合使用，同时也集成于 JetBrains 和 Visual Studio Code (VS Code) IDE 中。

##### Codex

OpenAI 的 Codex 是一个由该公司最新 GPT 模型支持的编码智能体。它提供适用于 JetBrains 和 VS Code IDE 的扩展，而其 CLI 可从终端本地运行。

Codex 可帮助开发人员编写符合其意图并适应现有项目结构和编码规范的代码。它还可以分析代码，以发现潜在错误和逻辑问题，解释复杂代码，追踪故障，并提出针对性的修复建议。

##### Cursor

Cursor 是一种编码智能体，旨在规划和构建功能、审查代码更改，以及查找和修复错误。它会创建代码库的可搜索索引，并针对该索引使用语义搜索，以深入理解代码。Cursor 支持多个 AI 模型，并提供专有的 Tab 模型，该模型不仅能完成代码补全，还可提供上下文感知建议。

##### GitHub Copilot

GitHub Copilot 是最早的 AI 编码助手之一。它由 OpenAI 的 GPT 模型提供支持，并支持 Java、JavaScript、Python 和 TypeScript 等主要编程语言。

GitHub Copilot 提供内联代码建议，并具有“下一个编辑建议”功能，可预测程序员下一次编辑的位置，并为其提供代码补全建议。聊天界面还允许开发人员提出与编码相关的问题。

##### Google Antigravity

Google Antigravity 是一个面向企业、前端和全栈开发场景构建的智能体开发平台。它将生成代码、重构和编写单元测试等任务委派给多个并行工作的 AI 智能体。Antigravity CLI 允许开发人员直接在终端运行斜杠命令和 Shell 命令，而 Antigravity IDE 则提供 Tab 自动补全和自然语言代码命令功能。

##### Tabnine

Tabnine 是一款专注于保护代码隐私和安全性的 AI 编码助手。它针对代码采用“不训练、不保留”政策，并提供企业部署选项，包括本地部署、虚拟私有云和完全隔离网络的私有安装。

Tabnine 的代码补全功能会随着开发人员输入内容进行调整，并可根据程序中的自然语言注释生成代码。它还提供以代码为中心的聊天应用，用于解答与代码相关的问题。

一些通用聊天机器人（如 OpenAI 的 ChatGPT 和 Google Gemini）也可以根据文本提示生成代码。这些会话式 AI 应用程序是独立工具，而不是直接在代码编辑器中运行的集成插件。

## 二、Claude Code 的 Skills 扩展、动态上下文注入与子代理隔离

### Claude Code Skills 开放标准与 Frontmatter 运行控制

> **来源**：[[Anthropic：使用 Skills 扩展 Claude Code]] · 概述与 Agent Skills 开放标准

> 创建、管理和共享 skills 以在 Claude Code 中扩展 Claude 的功能。包括自定义命令和捆绑的 skills。

Skills 扩展了 Claude 能做的事情。创建一个 `SKILL.md` 文件，其中包含说明，Claude 会将其添加到其工具包中。Claude 在相关时使用 skills，或者你可以使用 `/skill-name` 直接调用一个。

当你不断将相同的说明、检查清单或多步骤程序粘贴到聊天中时，或者当 CLAUDE.md 的某个部分已经演变成一个程序而不是事实时，就创建一个 skill。与 CLAUDE.md 内容不同，skill 的主体仅在使用时加载，因此长参考资料在你需要之前几乎不花费任何成本。

> [!NOTE]
>
> 对于内置命令如 `/help` 和 `/compact`，以及捆绑的 skills 如 `/debug` 和 `/code-review`，请参阅[命令参考](https://code.claude.com/docs/zh-CN/commands.md)。
>
> **自定义命令已合并到 skill 中。** 您现有的 `.claude/commands/` 文件会继续工作。Claude 无需您输入命令即可调用它们。您可以编辑命令以阻止 Claude 自行调用它，或者将需要多个文件的命令转换为 skill：
>
> * **阻止 Claude 自行调用命令**：在命令文件的 [frontmatter](#frontmatter-reference) 中添加 [`disable-model-invocation: true`](#control-who-invokes-a-skill)
> * **添加脚本等[支持文件](#add-supporting-files)**：将命令转换为 skill。例如，将 `.claude/commands/deploy.md` 移动到 `.claude/skills/deploy/SKILL.md`。[文件夹名称会成为命令](#how-a-skill-gets-its-command-name)，因此您仍然输入 `/deploy`。

Claude Code skills 遵循 [Agent Skills](https://agentskills.io) 开放标准，该标准适用于多个 AI 工具。Claude Code 使用额外功能扩展了该标准，如[调用控制](#control-who-invokes-a-skill)、[子代理执行](#run-skills-in-a-subagent)和[动态上下文注入](#inject-dynamic-context)。请参阅[在 Claude Code 外使用 skill frontmatter](#using-skill-frontmatter-outside-claude-code)，了解哪些 frontmatter 字段是标准的一部分，哪些是 Claude Code 扩展。

> **来源**：[[Anthropic：使用 Skills 扩展 Claude Code]] · 配置 skill：内容类型与 Frontmatter 参考

#### 配置 skill

skill 通过 `SKILL.md` 顶部的 YAML frontmatter 及其后的 markdown 内容进行配置。

##### skill 内容的类型

skill 文件可以包含任何指令，但思考您希望如何调用它们有助于确定应包含哪些内容：

**参考内容**为 Claude 添加可应用于当前工作的知识，例如约定、模式、风格指南、领域知识。此类内容以内联方式运行，因此 Claude 可以将其与对话上下文结合使用。

```yaml
---
name: api-conventions
description: API design patterns for this codebase
---

When writing API endpoints:
- Use RESTful naming conventions
- Return consistent error formats
- Include request validation
```

**任务内容**为 Claude 提供执行特定操作的分步指令，例如部署、提交或代码生成。这些通常是您希望通过 `/skill-name` 直接调用的操作，而不是让 Claude 决定何时运行。添加 `disable-model-invocation: true` 可防止 Claude 自动触发它。下面的示例添加了 `context: fork`，它会在 skill 自己的子代理上下文中运行该 skill；请参阅[在子代理中运行 skill](#run-skills-in-a-subagent)。

```yaml
---
name: deploy
description: Deploy the application to production
context: fork
disable-model-invocation: true
---

Deploy the application:
1. Run the test suite
2. Build the application
3. Push to the deployment target
```

请保持正文本身简洁。skill 加载后，其内容会[在各轮次之间保留在上下文中](#skill-content-lifecycle)，因此每一行都是重复的 token 开销。说明要做什么，而不是叙述如何做或为什么做，并采用与 [CLAUDE.md 内容](https://code.claude.com/docs/zh-CN/best-practices.md#keep-claude-md-short)相同的简洁性标准。

##### Frontmatter 参考

在 `SKILL.md` 顶部的 `---` 标记之间使用 YAML [frontmatter](https://code.claude.com/docs/zh-CN/glossary.md#frontmatter) 配置 skill，并在结束的 `---` 之后以 Markdown 编写 skill 的指令。字段名使用以连字符分隔的小写单词，`when_to_use` 除外。`.claude/commands/` 中的[命令文件](#where-skills-live)接受相同的字段，但 `name` 和 `paths` 除外。此示例设置了四个字段：

```yaml
---
name: my-skill
description: What this skill does
disable-model-invocation: true
allowed-tools: Read Grep
---

Your skill instructions here...
```

所有字段都是可选的。仅建议设置 `description`，以便 Claude 知道何时使用该 skill。字段名必须与表格完全一致，包括连字符：Claude Code 会忽略无法识别的字段，且不会报告错误。除 `true` 和 `false` 外，布尔字段还接受任意大小写的 `yes`、`no`、`on`、`off`、`1` 和 `0`。

仅当开头的 `---` 位于文件第一行时，Claude Code 才会读取 frontmatter。否则，它会将整个文件（包括 `---` 标记）视为 skill 内容。如果标记之间的 YAML 无法解析，skill 仍会加载，但不会设置任何字段；请参阅 [Skill 未触发](#skill-not-triggering)以查找并修复错误。

| 字段 | 必需 | 描述 |
| :- | :- | :- |
| `name` | 否 | 在 `/` 菜单中显示的命令名称。默认为目录名称。有关该字段如何与您为调用 skill 而输入的名称交互，请参阅 [skill 如何获得其命令名称](#how-a-skill-gets-its-command-name)。 |
| `description` | 建议 | skill 的功能以及何时使用它。Claude 据此决定何时应用该 skill。如果省略，则使用 markdown 内容的第一个非空行。请将关键用例放在最前面：为减少上下文占用，`description` 和 `when_to_use` 的合并文本在 skill 列表中会被截断为 1,536 个字符。文本中的尖括号会[显示为 `&lt;` 和 `&gt;`](#angle-brackets-in-a-skill-description)。 |
| `when_to_use` | 否 | 关于 Claude 何时应调用该 skill 的附加上下文，例如触发短语或示例请求。在 skill 列表中附加到 `description` 之后，并计入 1,536 个字符的上限。 |
| `argument-hint` | 否 | 自动补全期间显示的提示，用于指示预期的参数。示例：`[issue-number]` 或 `[filename] [format]`。 |
| `arguments` | 否 | 用于 skill 内容中 [`$name` 替换](#available-string-substitutions)的命名位置参数。接受以空格分隔的字符串或 YAML 列表。名称按顺序映射到参数位置。 |
| `disable-model-invocation` | 否 | 设置为 `true` 可防止 Claude 自动加载此 skill。适用于您希望通过 `/name` 手动触发的工作流。还会阻止该 skill [预加载到子代理中](https://code.claude.com/docs/zh-CN/sub-agents.md#preload-skills-into-subagents)，并在以该 skill 作为提示词的[会话范围定时任务](https://code.claude.com/docs/zh-CN/scheduled-tasks.md)触发时阻止其运行。默认值：`false`。 |
| `user-invocable` | 否 | 当只有 Claude 应调用该 skill 时设置为 `false`：Claude Code 会将其从 `/` 菜单中隐藏，并且在您输入 `/name` 时不会运行它。适用于用户不应直接调用的背景知识。默认值：`true`。 |
| `allowed-tools` | 否 | 调用此 skill 后，Claude 无需请求权限即可临时使用的工具。接受以空格或逗号分隔的字符串，或 YAML 列表。请参阅[为 skill 预先批准工具](#pre-approve-tools-for-a-skill)。 |
| `disallowed-tools` | 否 | 在此 skill 处于活动状态时，Claude Code 会拒绝对其发出的调用的工具，例如针对后台循环的 `AskUserQuestion` 工具。接受以空格或逗号分隔的字符串，或 YAML 列表。不使用 `context: fork` 时，该限制适用于您或 Claude 调用该 skill 之后、在该[轮次](https://code.claude.com/docs/zh-CN/glossary.md#turn)剩余部分中 Claude 发出的调用。与拒绝规则一样，只要还有其他工具存在，该字段就无法阻止 [`EndConversation`](https://code.claude.com/docs/zh-CN/tools-reference#endconversation-tool-behavior) 工具。 |
| `model` | 否 | 当您[使用 `/name` 运行此 skill](#where-you-write-the-skills-name) 时，该轮次使用的模型。接受 [`/model`](https://code.claude.com/docs/zh-CN/model-config) 的值，或使用 `inherit` 表示当前活动的模型。当由 Claude 运行该 skill 时，会话保留其模型。在计划模式、[自动模式](https://code.claude.com/docs/zh-CN/permission-modes.md#eliminate-prompts-with-auto-mode)下或[模型限制](https://code.claude.com/docs/zh-CN/model-config.md#restrict-model-selection)之下，也可能出现同样的情况。使用 `context: fork` 时，该值为分叉子代理的[单次调用模型](https://code.claude.com/docs/zh-CN/sub-agents.md#choose-a-model)。 |
| `effort` | 否 | 当前轮次剩余部分的 [effort 级别](https://code.claude.com/docs/zh-CN/model-config.md#adjust-effort-level)。覆盖会话的 effort 级别，但不会覆盖 [`CLAUDE_CODE_EFFORT_LEVEL`](https://code.claude.com/docs/zh-CN/env-vars#variables) 环境变量。使用 `context: fork` 时，该值改为设置分叉子代理的 effort 级别。对于使用其他模型的分叉，请参阅[子代理和队友的 effort 级别](https://code.claude.com/docs/zh-CN/model-config.md#effort-level-of-subagents-and-teammates)。选项：`low`、`medium`、`high`、`xhigh`、`max`；可用级别取决于模型。 |
| `context` | 否 | 设置为 `fork` 可在分叉的子代理上下文中运行。请参阅[在子代理中运行 skill](#run-skills-in-a-subagent)。 |
| `agent` | 否 | 设置 `context: fork` 时使用的子代理类型。 |
| `background` | 否 | 仅在使用 `context: fork` 时适用。设置为 `false` 可在调用该 skill 的轮次中等待分叉子代理的结果，而不是[在后台运行它](#run-skills-in-a-subagent)。默认值：`true`。 |
| `hooks` | 否 | 以事件名称为键的 YAML 映射形式的 hook 定义，例如 `PreToolUse`。有关配置格式、`once` 选项以及 [skill hook 的限制](https://code.claude.com/docs/zh-CN/hooks.md#limits-on-skill-hooks)，请参阅 [skill 和 Agent 中的 hook](https://code.claude.com/docs/zh-CN/hooks.md#hooks-in-skills-and-agents)。 |
| `paths` | 否 | 用于指定激活此 skill 的文件的 Glob 模式，形式为以逗号分隔的字符串或 YAML 列表。请使用与[特定路径规则](https://code.claude.com/docs/zh-CN/memory.md#path-specific-rules)相同的格式编写，并相对于您的[主工作目录](https://code.claude.com/docs/zh-CN/permissions.md#working-directories)。[某些情况](#skill-paths-dont-match)下会改为使用 Claude 的当前目录。 |
| `shell` | 否 | 此 skill 中 `` !`command` `` 和 ` ```! ` 块使用的 shell。接受 `bash` 或 `powershell`。默认为 `bash`，在没有 Git Bash 的 Windows 上默认为 `powershell`。当 [PowerShell 工具](https://code.claude.com/docs/zh-CN/tools-reference.md#powershell-tool)启用时，设置 `powershell` 会通过 PowerShell 运行这些命令。请参阅[注入命令的运行方式](#how-injected-commands-run)。 |
| `metadata` | 否 | 用于存放您自己的键值数据的自由格式 YAML 映射，例如权益或目录字段，由您自己的工具从 `SKILL.md` 中读取。Claude Code 不会处理其内容，并会丢弃非映射类型的值。请勿将 `paths` 等 frontmatter 字段名用作键。 |
| `license` | 否 | 适用于该 skill 的许可证。属于 [Agent Skills](https://agentskills.io) 规范的一部分；请参阅[在 Claude Code 之外使用 skill frontmatter](#using-skill-frontmatter-outside-claude-code)。Claude Code 接受该字段，但不会对其进行处理。 |
| `compatibility` | 否 | skill 的环境要求，例如目标产品或系统前提条件，由 [Agent Skills](https://agentskills.io) 规范定义；请参阅[在 Claude Code 之外使用 skill frontmatter](#using-skill-frontmatter-outside-claude-code)。接受最多 500 个字符的字符串。Claude Code 接受该字段，但不会对其进行处理。 |

### 动态上下文命令注入与子代理隔离执行（context: fork）

> **来源**：[[Anthropic：使用 Skills 扩展 Claude Code]] · 注入动态上下文与权限检查

#### 注入动态上下文

`` !`<command>` `` 语法在 skill 内容发送给 Claude 之前运行 shell 命令。命令输出会替换占位符，因此 Claude 接收到的是实际数据，而不是命令本身。对于从您的 claude.ai 账户同步的 skill，请参阅 [Claude Code 如何处理同步 skill 的主体](#how-claude-code-handles-the-body-of-a-synced-skill)。

这个技能通过使用 GitHub CLI 获取实时 PR 数据来总结拉取请求。`` !`gh pr diff` `` 和其他命令首先运行，它们的输出被插入到提示中：

```yaml
---
name: pr-summary
description: Summarize changes in a pull request
context: fork
agent: Explore
allowed-tools: Bash(gh *)
---

## Pull request context
- PR diff: !`gh pr diff`
- PR comments: !`gh pr view --comments`
- Changed files: !`gh pr diff --name-only`

## Your task
Summarize this pull request...
```

替换在原始文件上运行一次。命令输出作为纯文本插入，不会重新扫描以查找进一步的 `` !`<command>` `` 占位符，因此命令无法为后续传递发出占位符来扩展。

内联形式仅在 `!` 出现在行首或紧跟在空格后时被识别。如果 `!` 跟在另一个字符后面，如 `` KEY=!`cmd` ``，占位符保留为字面文本，命令不运行。

对于多行命令，使用以 ` ```! ` 开头的围栏代码块而不是内联形式：

````markdown
## Environment
```!
node --version
git status --short
```
````

要为来自用户、项目、插件、同步或[附加目录](#skills-from-additional-directories)源的 skill 和自定义命令禁用此行为，请在[设置](https://code.claude.com/docs/zh-CN/settings.md)中设置 `"disableSkillShellExecution": true`。每个命令都被替换为 `[shell command execution disabled by policy]` 而不是被运行。随附 skill 和托管 skill 不受影响。此设置在[托管设置](https://code.claude.com/docs/zh-CN/managed-settings.md)中最有用，用户无法覆盖它。

> [!TIP]
>
> 要在技能运行时请求更深入的推理，请在技能内容中的任何地方包含 `ultrathink`。请参阅[使用 ultrathink 进行一次性深入推理](https://code.claude.com/docs/zh-CN/model-config.md#use-ultrathink-for-one-off-deep-reasoning)。

##### 注入命令如何运行

Claude Code 从技能的 frontmatter 中的 `shell` 键和你的环境中选择运行技能的注入命令的工具。除了一个会直接导致调用失败的组合外，每个组合都通过 Bash 工具或 PowerShell 工具运行命令：

* `shell: powershell`，启用了 [PowerShell 工具](https://code.claude.com/docs/zh-CN/tools-reference.md#powershell-tool)：命令通过 PowerShell 工具运行。
* `shell: bash` 当 bash 不可用时：调用在任何命令运行之前失败。这发生在没有 Git Bash 的 Windows 上。Claude Code 显示 ``Skill <name> requires bash (`shell: bash` in frontmatter) but Git Bash was not found``。
* 任何其他组合：当 bash 可用时，命令通过 Bash 工具运行。当它不可用时，它们通过 PowerShell 工具运行。

任一工具运行命令的方式与它运行 Claude 自己的 shell 命令的方式相同。它们共享工作目录、超时和输出处理：

* **工作目录**：Claude Code 在会话 shell 的当前工作目录中运行每个命令。当 Claude 运行 `cd` 时，该目录会移动。在必须每次都以相同方式解析的路径中使用 [`${CLAUDE_SKILL_DIR}` 或 `${CLAUDE_PROJECT_DIR}`](#available-string-substitutions)。
* **stderr**：使用默认的 `bash` shell，Claude Code 将 stderr 合并到 stdout。命令写入 stderr 的任何内容都会出现在注入的文本中。
* **超时**：每个命令在 Bash 工具的默认 2 分钟[超时](https://code.claude.com/docs/zh-CN/tools-reference.md#timeout-and-output-limits)下运行。当 Bash 工具[将超时的命令移到后台](https://code.claude.com/docs/zh-CN/tools-reference.md#foreground-commands-that-move-to-the-background)时，技能仍然呈现。注入的文本报告移动并命名后台任务和收集命令输出的文件。当命令是 Bash 工具从不自动后台化的命令之一时，Claude Code 在超时时杀死它。该失败[中止调用](#when-an-injected-command-fails)。
* **输出大小**：超过 Bash 工具内联上限的输出作为文件路径加短预览到达，而不是截断的文本。[输出限制](https://code.claude.com/docs/zh-CN/tools-reference.md#output-limits)涵盖上限以及如何调整每个边界。

PowerShell 工具对它运行的命令应用相同的超时、后台化和输出上限行为。有关其具体信息，请参阅 [PowerShell 工具](https://code.claude.com/docs/zh-CN/tools-reference.md#powershell-tool)部分。

##### 当注入命令失败时

失败的命令会中止整个 skill 调用，而不仅仅是其自身的占位符。Claude 永远看不到该次调用的 skill 内容。中止时会显示 `Shell command failed for pattern "..."`。错误消息会包含该命令的输出。

使用默认的 `bash` shell，任何非零退出代码都算作失败。一个例外适用：Claude Code 将来自[搜索和比较命令](https://code.claude.com/docs/zh-CN/tools-reference.md#output-limits)的退出代码 1 视为正常结果并注入其输出。退出代码 2 或更高的代码即使对于这些命令也会失败。

哪些命令获得例外取决于 shell：

* 默认 `bash` shell：[输出限制](https://code.claude.com/docs/zh-CN/tools-reference.md#output-limits)下列出的命令
* `shell: powershell`，且已启用 PowerShell 工具：一个[不同的集合](https://code.claude.com/docs/zh-CN/tools-reference.md#exit-code-1-from-searches-and-git-diff-in-powershell)，包括 `grep` 和 `git diff`，但不包括 `find` 或 `diff`

使用默认的 `bash` shell，将 `|| true` 附加到任何你期望退出非零的其他命令。一个在发现问题时退出 1 的检查脚本就是一个例子。

##### 未运行任何 shell 命令时

`No shell command in <name> was run` 表示其中某个 shell 命令包含该工具不接受的字符。要查找并删除该字符，请参阅[错误参考](https://code.claude.com/docs/zh-CN/errors.md#no-shell-command-was-run)。

##### 注入命令的权限检查

注入命令在技能呈现时永远不会提示权限。Claude Code 首先根据你的[权限规则](https://code.claude.com/docs/zh-CN/permissions.md)检查每一个。命令与拒绝规则匹配的命令会中止调用，显示 `Shell command permission check failed for pattern "..."`。

在[自动模式](https://code.claude.com/docs/zh-CN/permission-modes.md#eliminate-prompts-with-auto-mode)之外，当命令的权限检查返回的结果不是 allow 时，Claude Code 会中止该调用。为防止未匹配的命令被中止，请使用 [`allowed-tools`](#pre-approve-tools-for-a-skill) 预先批准该命令，但需遵守如下限制：

* **拒绝规则和询问规则**：与其中任一规则匹配的命令仍会导致中止。要查找该规则，请参阅[管理权限](https://code.claude.com/docs/zh-CN/permissions.md#manage-permissions)。
* **仅托管规则**：如果会话中的 `/status` 将该 skill 列在 `allowed-tools ignored this session` 下，请参阅[仅应用托管权限规则时](#when-only-managed-permission-rules-apply)。
* **裸仓库文件夹**：当某个文件夹中的 `HEAD` 文件直接与 `refs` 或 `commondir` 并列时，该文件夹看起来就是裸仓库。当工作目录所在位置或其上级中最近的仓库看起来是裸仓库时，对于包含 `git` 或 Claude Code 无法解析的 Bash 命令，Claude Code 会忽略 `allowed-tools`。如果您信任该文件夹，请在会话中使用 [`/permissions`](https://code.claude.com/docs/zh-CN/permissions#manage-permissions) 允许该命令。

在自动模式中，原本需要你批准的命令不会中止调用。技能加载时带有指令，告诉 Claude 首先运行该命令，然后 Claude 自己的调用要经过[自动模式的常规检查](https://code.claude.com/docs/zh-CN/permission-modes.md#how-the-classifier-evaluates-actions)。调用仍然会在设置 `agent` 的[分叉技能](#run-skills-in-a-subagent)中中止，以及在 Claude 没有[运行注入命令的 shell 工具](#how-injected-commands-run)的会话中。

`PreToolUse` hook 不会为 skill 加载时运行的注入命令触发。要记录或阻止通过权限检查的注入命令，请使用 [`PreSkillShellCommand` hook](https://code.claude.com/docs/zh-CN/hooks#preskillshellcommand)。

> **来源**：[[Anthropic：使用 Skills 扩展 Claude Code]] · 在子代理中运行技能与 Explore 代理示例

#### 在子代理中运行技能

当你希望技能在隔离中运行时，将 `context: fork` 添加到你的 frontmatter。Claude Code 启动 `agent` 字段中设置的类型的新子代理，并将技能内容作为其提示提供给它。子代理看不到你的对话历史，因此技能的说明必须独立存在。

> [!NOTE]
>
> 尽管名称如此，具有 `context: fork` 的技能不会在[当前对话的分叉](https://code.claude.com/docs/zh-CN/sub-agents.md#fork-the-current-conversation)中运行；对话分叉会将你迄今为止讨论的所有内容交给子代理。当任务依赖于该历史时，分叉对话而不是使用 `context: fork`。

分叉的子代理在[后台](https://code.claude.com/docs/zh-CN/sub-agents.md#run-subagents-in-foreground-or-background)运行：它运行期间您可以继续工作，完成后其结果会出现在您的对话中。在 frontmatter 中设置 `background: false`，即可改为在调用 skill 的轮次中等待结果。

Claude Code 也会等待结果，即使技能没有设置 `background: false`，在这些情况下：

* 在 VS Code 扩展的聊天面板中、使用 `-p` 标志时，或使用 Agent SDK 时
* 当您将 [`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS`](https://code.claude.com/docs/zh-CN/env-vars) 设置为 `1` 时，这也会关闭其他后台任务功能
* 当你在同一技能的早期调用仍在运行时调用分叉技能时
* 当以该 skill 作为提示词的[会话范围定时任务](https://code.claude.com/docs/zh-CN/scheduled-tasks.md)触发时

当[动态工作流](https://code.claude.com/docs/zh-CN/workflows.md)中的 Agent 调用分叉 skill 时，即使该 skill 没有设置 `background: false`，该 Agent 也会等待并接收结果。在 v2.1.295 之前，当 skill 在后台运行时，该 Agent 不会等待它。skill 的结果随后会出现在您的主对话中，而不会到达该 Agent。

后台化的分叉也使用[适用于后台子代理的更窄工具集](https://code.claude.com/docs/zh-CN/sub-agents.md#run-subagents-in-foreground-or-background)运行：技能的子代理是常规代理类型，因此分叉对话的子代理的豁免不适用于它。如果你的技能的步骤依赖于该集合之外的工具，请设置 `background: false` 以保持完整的工具集。

在后台运行的分叉 skill 会在您会话的[检查点](https://code.claude.com/docs/zh-CN/checkpointing.md#subagent-edits-not-restored)之外应用其编辑。此后，`/rewind` 只会恢复 Claude 已在您的对话中编辑过的文件。该 skill 对其他文件的编辑会保留，因此请使用 git 来还原它们。

> [!WARNING]
>
> `context: fork` 仅对具有明确说明的技能有意义。如果你的技能包含"使用这些 API 约定"之类的指南而没有任务，子代理会收到指南但没有可操作的提示，并返回而没有有意义的输出。

技能和[子代理](https://code.claude.com/docs/zh-CN/sub-agents.md)在两个方向上协同工作：

| 方法 | 系统提示 | 任务 | 也加载 |
| :- | :- | :- | :- |
| 具有 `context: fork` 的技能 | 来自代理类型 | SKILL.md 内容 | CLAUDE.md，根据代理的[启动上下文](https://code.claude.com/docs/zh-CN/sub-agents.md#what-loads-at-startup) |
| 具有 `skills` 字段的子代理 | 子代理的 markdown 主体 | Claude 的委派消息 | 预加载的技能 + CLAUDE.md，根据子代理的[启动上下文](https://code.claude.com/docs/zh-CN/sub-agents.md#what-loads-at-startup) |

使用 `context: fork` 时，您在 skill 中编写任务，并选择一个 Agent 类型来执行它。内置的 Explore 和 Plan Agent [启动时不加载 CLAUDE.md 和 git 状态](https://code.claude.com/docs/zh-CN/sub-agents.md#what-loads-at-startup)，以保持其上下文精简。请将任务所需的一切都放在您的 SKILL.md 中。使用 `agent: Explore` 的分叉 skill 启动时只包含该内容和 Agent 自己的系统提示词，不包含您的任何 CLAUDE.md 文件。

对于相反的情况，即定义一个将 skill 用作参考材料的自定义子代理，请参阅[子代理](https://code.claude.com/docs/zh-CN/sub-agents.md#preload-skills-into-subagents)。

##### 示例：使用 Explore 代理的研究技能

这个 skill 在分叉的 Explore Agent 中进行研究。skill 内容成为任务，Agent 提供针对代码库探索优化的工具：

```yaml
---
name: deep-research
description: Research a topic thoroughly
context: fork
agent: Explore
---

Research $ARGUMENTS thoroughly:

1. Find relevant files using Glob and Grep
2. Read and analyze the code
3. Summarize findings with specific file references
```

当这个技能运行时：

1. 创建一个新的隔离上下文
2. 子代理接收技能内容作为其提示（"Research \$ARGUMENTS thoroughly..."）
3. `agent` 字段确定执行环境（模型、工具和权限）
4. 子代理总结其结果并在完成时将其返回到你的主对话

`agent` 字段指定要使用的子代理配置。选项包括内置代理（`Explore`、`Plan`、`general-purpose`）或来自 `.claude/agents/` 的任何自定义子代理。如果省略，使用 `general-purpose`。

## 三、Codex CLI 工作区工具封装与线程会话机制

### Codex 工具的沙箱模式、线程持久化、运行时配置与事件流

> **来源**：[[OpenAI Agents SDK：工具]] · 实验性功能：Codex 工具

#### 实验性功能：Codex 工具

`codex_tool` 封装了 Codex CLI，使智能体能够在一次工具调用中执行工作区范围内的任务（运行 shell 命令、编辑文件、调用MCP工具）。此接口仍处于实验阶段，可能会发生变化。

如果你希望主智能体在不退出当前运行的情况下，将一项范围明确的工作区任务委托给 Codex，可以使用此工具。默认工具名称为 `codex`。如果设置自定义名称，该名称必须为 `codex`，或以 `codex_` 开头。如果一个智能体包含多个 Codex 工具，每个工具都必须使用唯一的名称。

```
from agents import Agent
from agents.extensions.experimental.codex import ThreadOptions, TurnOptions, codex_tool

agent = Agent(
    name="Codex Agent",
    instructions="Use the codex tool to inspect the workspace and answer the question.",
    tools=[
        codex_tool(
            sandbox_mode="workspace-write",
            working_directory="/path/to/repo",
            default_thread_options=ThreadOptions(
                model="gpt-6.2-sol",
                model_reasoning_effort="low",
                network_access_enabled=True,
                web_search_mode="disabled",
                approval_policy="never",
            ),
            default_turn_options=TurnOptions(
                idle_timeout_seconds=60,
            ),
            persist_session=True,
        )
    ],
)
```

建议先了解以下几组选项：

- 执行范围：`sandbox_mode` 和 `working_directory` 定义 Codex 可以在哪些位置执行操作。请搭配使用这两个选项；如果工作目录不在 Git 仓库中，请设置 `skip_git_repo_check=True`。
- 线程默认设置：`default_thread_options=ThreadOptions(...)` 用于配置模型、推理强度、审批策略、额外目录、网络访问权限和网络检索模式。建议使用 `web_search_mode`，而不是旧版的 `web_search_enabled`。
- 轮次默认设置：`default_turn_options=TurnOptions(...)` 用于配置每轮的行为，例如 `idle_timeout_seconds`，以及用于取消操作的可选项 `signal`。
- 工具输入和输出：每次工具调用都必须包含至少一个带有 `{ "type": "text", "text": ... }` 或 `{ "type": "local_image", "path": ... }` 的 `inputs` 项。通过 `output_schema` 可以要求 Codex 返回结构化响应。

线程复用和持久化是两项独立的设置：

- `persist_session=True` 让同一工具实例的多次调用复用同一个 Codex 线程。
- `use_run_context_thread_id=True` 将线程 ID 保存在运行上下文中，使共享同一个可变上下文对象的多次运行能够复用该 ID。
- 线程 ID 的优先级从高到低依次为：单次调用指定的 `thread_id`、运行上下文中的线程 ID（如果已启用此功能）、通过 `thread_id` 选项配置的线程 ID。
- 对于 `name="codex"`，默认的运行上下文键是 `codex_thread_id`；对于 `name="codex_<suffix>"`，则是 `codex_thread_id_<suffix>`。可通过 `run_context_thread_id_key` 覆盖默认键。

运行时配置：

- 身份验证：设置 `CODEX_API_KEY`（推荐）或 `OPENAI_API_KEY`，也可以传入 `codex_options={"api_key": "..."}`。
- 运行时：`codex_options.base_url` 可覆盖 CLI 的基准 URL。
- 可执行文件查找：设置 `codex_options.codex_path_override`（或 `CODEX_PATH`）以指定固定的 CLI 路径。否则，SDK 会从 `PATH` 中查找 `codex`，找不到时则使用随附的供应商二进制文件。
- 环境：`codex_options.env` 完全控制子进程的环境。提供此设置后，子进程不会继承 `os.environ`。
- 流读取限制：`codex_options.codex_subprocess_stream_limit_bytes`（或 `OPENAI_AGENTS_CODEX_SUBPROCESS_STREAM_LIMIT_BYTES`）控制标准输出和标准错误流的读取上限。有效范围为 `65536` 至 `67108864`，默认为 `8388608`。
- 流式传输：`on_stream` 接收线程和轮次的生命周期事件，以及条目事件（`reasoning`、`command_execution`、`mcp_tool_call`、`file_change`、`web_search`、`todo_list` 和 `error` 条目更新）。
- 输出：结果包含 `response`、`usage` 和 `thread_id`；用量会计入 `RunContextWrapper.usage`。

参考资料：

- [Codex 工具 API 参考](https://openai.github.io/openai-agents-python/zh/ref/extensions/experimental/codex/codex_tool/)
- [ThreadOptions 参考](https://openai.github.io/openai-agents-python/zh/ref/extensions/experimental/codex/thread_options/)
- [TurnOptions 参考](https://openai.github.io/openai-agents-python/zh/ref/extensions/experimental/codex/turn_options/)
- 完整的可运行代码示例请参阅 `examples/tools/codex.py` 和 `examples/tools/codex_same_thread.py`。

## 四、Coding Agent 的核心工程协作模式：结对、重构与调试

### AI 结对编程的演进、能力边界与组织视角

> **来源**：[[IBM：什么是 AI 结对编程]]

#### AI 结对编程的定义

AI 结对编程是指使用 AI 编码助手作为协作伙伴来共同处理代码的实践。这一概念的灵感来源于传统的结对编程，即两名开发者在一个工作站上协同工作。在这种安排下，一名开发者作为“驾驶员”积极操作代码，另一名则作为“领航员”，负责审查代码并执行诸如提出想法或发现错误等辅助任务。* *

结对编程的概念在 20 世纪 90 年代成为正式的编码实践，当时 Jim Coplien 在《程序设计模式语言》中描述了“成对开发”，但在计算机科学研究中，最早在 1991 年就已有所讨论。1

结对编程的兴起在于它能提升代码质量和开发者生产力。当一名开发者专门捕捉错误和逻辑缺陷时，另一名开发者便可自由编码，从而保持专注和心流状态。许多组织也开始在 AI 结对编程中实现同样的好处，此时另一位开发者不是人类工程师，而是 AI 编码助手。

#### AI 编码辅助的历史

早在计算技术发展初期，就已出现超越简单命令行的编码工具，但直到 20 世纪 90 年代个人电脑普及后，具备菜单和工具栏的视觉丰富的编码环境才成为可能。在接下来的几十年里，这些工具变得更加复杂，以应对日益增长的代码复杂度和代码库规模。

在 2020 年代生成式 AI 革命之前，这些编码工具仅限于基于规则的自动化和分析。它们缺乏后来由 AI 实现的深层代码理解。微软的 Visual Studio Code (VS Code) 就是这一时期提供此类实用工具的流行编码环境的一个例子。

AI 编码辅助的现代时代始于 2021 年 GitHub Copilot 的发布，它是最早能够根据自然语言提示或部分编写的程序生成代码的流行工具之一。2022 年底，随着注重对话式体验的 ChatGPT 发布，该领域迅速扩展。

当今的 AI 编码助手由大语言模型 (LLM) 驱动，这些模型利用机器学习基于训练数据生成新代码。这些训练数据由大量真实世界的代码组成，为 AI 助手提供了足够的领域知识，使其能够胜任结对编程伙伴的角色。

如今，编码人员只需用自然语言要求助手执行任务，AI 便会充当副驾驶，执行整个工作流，甚至根据单个提示开发应用程序。不过，大多数编码辅助是一个涉及人类与 AI 协作的、更加迭代的过程。AI 结对编程在短短几年内已迅速成为软件开发的一种新标准模式。

#### AI 结对编程能做什么

与 AI 助手实时协作很好地体现了 AI 如何增强人类工作者的能力。软件开发通常涉及重复或繁琐的任务，例如编写样板代码、创建数据模型、格式化 API 或执行自动化测试。AI 助手可以在几秒钟内完成许多此类任务。这样，软件工程师就能将更多时间专注于架构和设计，将业务逻辑融入代码。

使用 AI 结对编程可以显著缩短开发周期，使组织能够更快地交付软件。以下是 AI 编码助手可以执行的一些编码任务，仅举几例：

- 代码生成

- 代码补全

- 代码审查

- 调试辅助

- 代码重构

- 单元测试生成

- 代码文档

- 安全扫描

- 根本原因分析

- 拉取请求审查

- API 集成

- 技术债务削减

- 开发者入职引导

- 性能优化

- CI/CD 流水线创建

#### 组织应如何看待 AI 结对编程

许多组织认为 AI 结对编程仅仅是让编码更快的一种方式，虽然这没错，但开发者效率只是其中的一项好处。企业及大型组织不应仅仅将 AI 编码助手视为代码生成器，而应将其视为加速软件交付并在整个软件开发生命周期中制度化工程最佳实践的平台。

其战略价值远超个体编码者的生产力。企业常常面临孤岛、实践不一致和手动工作流的困扰。有些团队这样做，另一些团队那样做。在整个组织内推行 AI 结对编程，可以让 AI 在从入职到文档的一切事项上担当单一事实来源。这是一个可能触及每个部门和每位员工的层面，逐步推动所有人走向单一统一的方法和一体化战略。

这样，AI 结对编程相比于仅仅两名开发者一起工作，是一次巨大的改进。现在，一位编程伙伴充当了组织的集体智慧，推动众多伙伴走向更标准化、更优化的代码工作方式。

组织应制定政策，管理 AI 工具的使用方式以及它们自己在代码库中采取行动的权限。在采用过程的早期，就应处理好安全、合规性、知识产权保护和数据隐私等方面的考虑。

代码治理是组织为软件开发制定的一套规则和监督机制。组织目前正在实施治理策略，明确规定何时可以使用 AI 生成的代码、必须如何审查以及在部署前需要哪些验证步骤。有了合适的策略和机制，这一新的代码辅助层将持续彻底改变软件的制造方式。

IBM® Cloud：AI 就绪、安全、混合式设计。专为监管最为严格行业设计的企业云平台，可提供高弹性、高性能、安全且合规的云服务。

### AI 代码重构的工作原理（词法匹配、AST、LST、RL）与关键考量

> **来源**：[[IBM：什么是 AI 代码重构]]

#### AI 代码重构的定义

AI 代码重构利用人工智能自动化代码重构过程。它使用机器学习和自然语言处理 (NLP) 技术，在保持软件代码外部行为或功能不变的前提下，修改其内部结构。

代码重构是软件开发过程中不可或缺的一部分，通过代码改进减少技术债务，优化性能，提高可读性和可维护性。借助 AI，重构可以更高效。

#### AI 代码重构的工作原理

AI 代码重构依赖于大语言模型 (LLM)。这些 LLM 已在庞大的代码库上进行了训练，学习了不同编程语言中的代码结构。然后可以对代码 LLM 进行微调，用于代码生成、调试、旧版代码现代化和代码重构等用例。

许多 AI 工具采用以下一个或多个概念来重构代码：

- 词法模式匹配

- 抽象语法树

- 无损语义树

- 强化学习

##### 词法模式匹配

AI 模型可能将软件代码视为令牌序列，应用词法模式匹配来发现常见的低效问题，并“嗅探”典型的“代码坏味”，包括复杂的条件语句、重复的函数、庞大的模块、过长的方法或不清晰的变量名。基于这些识别出的模式，模型实时推荐重构转换，例如extract function 将一个大函数分解为多个小片段，move method 将方法从子类上移到超类以实现可重用性和减少代码重复，以及rename variable 使用更具描述性的变量名。

##### 抽象语法树

一些由人工智能驱动的代码重构系统可能选择将源代码表示为 AST，它从结构和语法层面捕捉代码的层级关系。这些系统将现有代码解析为 AST，将 AST 预处理为序列化或结构化数据，并将数据编码为神经网络可以处理的向量嵌入。1

然后，模型操作 AST，应用重构转换，产生新的代码状态。这种新的代码状态仍然必须能够编译和正确运行，保持预期行为，并维护整个代码库的逻辑结构。

##### 无损语义树

其他 AI 编码助手使用无损语义树 (LST)。LST 保留样式格式，并为每个代码元素包含类型信息。2这种类型归属允许更安全的语义代码搜索——超越语法深入到含义层面，以及更安全的依赖项升级和框架迁移。3

##### 强化学习

强化学习算法可培训机器学习模型采取能够获得最大奖励的行动。在代码重构的情况下，模型可以通过更快的执行时间、更多通过的单元测试和整合测试或更高的测试覆盖率等指标，了解哪些转型能带来更好的结果。模型还会考虑开发者的反馈，学习软件开发人员何时接受或拒绝代码重构建议。

#### AI 代码重构的优势

使用 AI 进行代码重构的软件工程团队可以获得以下优势：

- 更好的代码质量

- 提高的开发人员生产力

- 可扩展性

- 更快的速度

##### 更好的代码质量

手动重构容易出错，可能引入新错误或使现有错误重现。使用 AI 有助于降低这种可能性，在代码重构过程中引入更少的错误，并在编码标准方面建立一致性。一些 AI 驱动的重构系统甚至提供与 CI/CD 流水线集成的能力，帮助在整个软件开发生命周期中维护代码质量。

##### 提升的开发人员生产力

AI 可以代替开发人员完成常规、重复的重构工作，使他们能够投身复杂度更高的代码重构工作。许多 AI 工具还可与绝大多数集成开发环境 (IDE) 无缝对接，避免打断软件开发工作流。

##### 可扩展性

代码重构可能具有挑战性，尤其是对于大型代码库。AI 驱动的重构通过负责大规模实施变更的 AI 智能体来帮助简化流程。

##### 加快速度

手动重构可能需要数小时，特别是对于依赖关系复杂的项目。AI 系统可以加速重构，在几秒钟内分析代码并生成建议，节省宝贵的开发人员工时。

#### 使用 AI 进行代码重构时的关键考虑因素

AI 可能是一项强大的技术，但也并非没有挑战。以下是企业在使用 AI 进行代码重构时需要考虑的事项：

- 从小处着手

- 验证与测试

- 人工参与仍然至关重要

##### 从小处着手

软件工程团队可以开始使用 AI 进行小规模变更，例如删除死代码或修复格式。这种有限的范围允许开发人员在仍然保持对代码控制的同时，尝试使用 AI 重构工具。

一项研究发现，智能体式 AI 在低层次、以一致性为导向的重构任务中表现出色，包括重命名和类型更改。该研究还指出，智能体编码工具充当“增量式清理伙伴”，因为它们能产生虽小但在统计上显著的结构性改进，例如减小类大小和复杂性。4

##### 验证与测试

AI 工具无法替代人类开发人员的专业知识和判断，这意味着软件工程师必须始终审阅 AI 建议或AI生成的重构转换，以确保其准确性。此外，开发人员必须运行全面测试，以验证任何受影响的功能或特性是否按预期工作。

##### 人工参与仍然至关重要

在上述研究中，研究人员发现，可维护性和可读性是智能体重构的主要驱动因素，而人类开发人员则更频繁地处理设计层面的问题。4AI 系统通常缺乏上下文感知能力，因此在处理涉及复杂逻辑或精密架构的任务时存在困难。这种高层次的重构仍然属于人类程序员的职责范围，他们随后可以将常规清理工作委托给 AI 智能体。

#### AI 代码重构工具

组织在采用工具之前必须首先找到合适的匹配项。需要考虑的因素包括：与项目目标和需求相契合的能力、与团队开发工作流和技术栈的兼容性、以及适合业务预算的定价模式等。

以下是一些可供选择的人工智能驱动的代码重构技术：

- LLM

- AI 编码助手

- 智能体编码工具

##### LLM

可用于重构的代码 LLM 的常见示例包括 Google 的 CodeGemma、Meta 的 Code Llama 和 Mistral 的 Codestral。开源代码模型包括 DeepSeek Coder 和 Qwen3-Coder。其他并非专用于编程但已针对编码进行训练和优化的 LLM 包括 Anthropic 的 Claude Sonnet 和 Opus 的最新版本、Google 的 Gemini 以及 OpenAI 的 GPT。

开发团队可以考虑在自己的代码库上对这些 LLM 进行微调，使模型能够生成量身定制的重构建议。然而，团队还必须与模型提供商核实，确保任何敏感数据或专有代码保持私密和安全。

##### AI 编码助手

AI 编程助手融合了生成式 AI 和自动化，帮助开发人员重构其代码库。它们支持 Java、JavaScript、Python 和 TypeScript 等主要编程语言，并与 Eclipse、JetBrains 套件、Visual Studio 和 VS Code 等流行的集成开发环境集成。AI 编码助手的示例包括 Amazon Q Developer、CodeScene ACE、Gemini Code Assist、GitHub Copilot、Mistral Code 和 Tabnine。

### 智能体编码工具与编码助手

> **来源**：[[IBM：什么是 AI 编程助手]] · AI 编码助手与 AI 编码智能体

区分 AI 编码助手与 AI 智能体 在语义上可能令人困惑。在 AI 编码工具领域，术语既受营销驱动，也受那些明确、清晰定义且普遍认可的特性和能力的影响。

最重要的一点是，这些概念并非互斥。事实上，业界越来越多地将这两个术语混为一谈，以至于有时可以互换使用。或许最有用的理解方式是，将每个术语看作描述 AI 编码工具的不同维度，而非描述不同类型的产品。

- ***助手*描述的是产品与其人类用户之间的关系。**这是一个非正式的、以用户体验为导向的术语，基本上定义了该工具的工作描述：使用 *AI* 来*协助*人类完成编码任务。理论上，这可以恰当地描述任何事物，从简单的代码补全工具和其他直接由自动补全驱动的功能，到用于人工智能驱动软件工程的复杂、全面的端到端套件。

- ***智能体*描述的是产品的技术架构。**简而言之，任何为大语言模型配备工具、环境、指南、防护栏和推理框架，使其能够自主规划和执行编码任务的软件，都可以合理地称为“AI 编码智能体”，因为它本质上就是专为编码任务设计的 *AI 智能体*。

大多数现代编码助手都具有智能体式 AI 的特性：它们接收自然语言指令，然后独立制定执行这些指令所需的具体步骤，运行命令、评估结果，并在将最终输出呈现给用户之前进行迭代。因此，从技术层面讲，使用任一术语来描述它们通常是准确的。

但在实践中，更恰当的用法是用“AI 编码智能体”（或简称为“编码智能体”）来描述一个单独的智能体，它被编程来执行特定的任务或职责。例如，软件工程师可能会使用 AI 编码助手构建一个自主智能体，其目的是接收新的 Jira 工单并主动解决小问题。您可能会构建另一个智能体来监控代码库的变更并相应地更新文档。本质上，这些编码智能体将由您的编码助手创建并运行在其中。

> **来源**：[[IBM：什么是智能体式编程（Agentic Coding）]] · 实践中的编码智能体

生成代码是 AI 智能体最受欢迎的用例之一。在智能体工作流中，编码智能体可以：

- 对 GitHub 存储库执行代码评论
- 提出新功能
- 打开拉取请求
- 运行验证测试和单元测试
- 调试代码库中的问题
- 迭代并重构低效的现有代码
- 通过 CLI 运行命令
- 识别并解决依赖冲突
- 还有更多

他们不仅可以编写代码，还可以提高代码质量并优化软件开发周期。这些能力使我们人类能够专注于需要细微差别和深厚专业知识的任务。

### AI 调试的工作原理、实时调试器协同与性能评测

> **来源**：[[IBM：什么是 AI 调试]] · 定义、错误简史与工作原理

#### AI 调试定义

AI 调试（也称 AI 辅助调试）是利用人工智能（主要是大型语言模型 (LLM)）查找、解释并修复软件错误的过程。错误是导致程序运行异常或崩溃的缺陷；调试则是定位并修复此类问题的过程。在大多数情况下，AI 调试是对人工调试的辅助，而非替代；人类仍通常需要验证机器提出的修复方案。

#### 错误简史

1947 年 9 月 9 日，哈佛 Mark II 计算机的工程师在一个继电器中发现了一只蛾子，并将其粘贴在日志中，记录为“首次发现真正的 bug（错误）案例”。该日志页面如今收藏于史密森学会。1Mark II 团队的计算机科学家 Grace Hopper 推广了这一故事，不过“bug”这一术语早在她之前便已存在：Thomas Edison 曾在 1878 年的一封信中提到“bug”，而《牛津英语词典》将该工程术语的使用追溯至 19 世纪 70 年代和 80 年代。2

软件工程中的错误 (bug) 通常分为三类。3语法错误违反编程语言的语法规则（例如缺少括号），通常会在程序运行前被检测出来。运行时错误发生在代码本身有效但执行过程中失败的情况下，例如执行除以零的操作。逻辑错误最为隐蔽：程序可以正常运行，却产生错误结果。

开发人员可以通过自动化测试（例如用于验证每个代码单元是否符合预期结果的单元测试），以及可暂停程序运行以便检查的调试器来排查问题。断点——即程序暂停执行的位置——允许开发人员逐步执行代码并检查变量；Python 内置的 pdb 就是典型示例。程序发生崩溃时，通常会生成堆栈跟踪，其中记录了导致错误发生的函数调用路径。4

剑桥贾奇商学院 2013 年的一项研究估计，开发人员平均将一半的编程时间用于查找和修复错误，全球每年因此产生约 3120 亿美元的成本。5当然，AI 辅助调试的目标正是降低这一成本。

#### AI 调试的工作原理

LLM 是一种通过海量文本和代码训练的机器学习系统，用于预测下一个“词元”（单词、词片段或符号）。它采用的正是 ChatGPT、Claude 等 AI 聊天机器人背后的自然语言处理技术。在训练过程中，LLM 实际上“阅读”了数十亿行公开代码，以及与之相关的错误消息、错误报告和修复方案。当 LLM 推向市场时，它很可能已经接触过数百万个错误，并学习了相应的解决方法。

有文档记录的开放代码训练数据包括 GitHub 上的 “问题” 和 “拉取请求” 对话——即开发者报告错误和提交修复方案的记录——使经过专门训练的模型能够获取一份完整的过程记录，了解人类开发者如何修复存在问题的代码。

在常见的 AI 调试流程中，开发人员会向模型提供相关代码以及错误消息或堆栈跟踪信息；模型随后分析可能原因，并提出可选的修复方案。ChatDBG 等研究系统则更进一步，将 LLM 与 GDB、LLDB 以及 Python 的 pdb 等标准调试器连接，使开发人员能够用自然语言提出“为什么 x 为空？”之类的问题，同时由模型检查运行中的程序、执行根因分析并提出修复建议。6.

初次接触 AI 调试的用户需要了解其中的一些局限性。首先，上下文至关重要——这也是提示工程中的一项关键实践。模糊的提示往往会导致模糊的诊断结果；更有效的方法是提供准确的错误信息、失败的测试以及相关的可疑代码片段。用户还需要了解模型的上下文窗口，即模型一次能够处理的最大文本量（以“词元”衡量，即由若干字符组成的信息单元）。正如针对真实 GitHub 问题的 SWE-bench 基准测试所显示的那样，复杂代码库中的实际错误往往涉及多个文件；如果模型的上下文窗口无法容纳所有相关代码，就可能难以进行有效推理。

> **来源**：[[IBM：什么是 AI 调试]] · AI 调试与性能

#### AI 调试与性能

尽管表现令人瞩目，但生成式 AI 前沿领域的成果仍存在差异。IBM 最近针对 2,000 名首席执行官开展的 CEO 研究发现，近年来仅有 25% 的 AI 项目实现了预期投资回报。

AI 调试领域同样呈现出类似的复杂情况。在 2024 年 DebugBench 研究中，研究人员发现，闭源模型整体表现仍未达到人类水平，而且逻辑错误相比语法错误和引用错误更难修复。12

不过，更先进、更专业化的工具正在改善这一前景。例如，ChatDBG 可将 LLM 连接至实时调试器，使其能够观察程序发生故障时的实际运行状态，而不仅仅分析可疑代码文本。在一项评估中，单次 ChatDBG 查询为 Python 程序提供可执行修复方案的比例达到 67%；如果允许提出一个后续问题，该比例则提升至 85%。13

更复杂的是，用于评估模型的标准也在持续变化。作为著名 SWE-bench 14的更高难度后继版本，SWE-bench Pro 旨在提供更真实、更抗数据污染的评测环境；在最近一次评估中，表现最佳的前沿模型得分仍低于 25%，其中 GPT-5 为 23.3%。15

开发者行为的变化速度可能已经超过了科学测量能够准确捕捉的范围。METR 在 2025 年初进行的一项随机对照试验发现，经验丰富的开源开发者在使用 AI 工具时，完成任务反而多花了 19% 的时间；但 METR 很快指出这一结果已经过时。2026 年的一项后续研究则发现了一定的生产力加速证据，不过同时也指出这种加速效应很难被精确测量。16METR 对这一测量困难的解释很能说明问题：“我们观察到，越来越多的开发者选择不参与该研究，因为他们不愿意在没有 AI 辅助的情况下工作，这很可能导致我们对 AI 辅助带来的速度提升估计值偏低。”

AI 辅助开发和调试显然将长期存在。但目前来看，AI 调试工具更适合作为强大的辅助工具，而非完全可靠的自动驾驶系统。它们可以解释堆栈跟踪信息、发现语法错误，并快速生成候选修复补丁。但对于最复杂的问题——例如逻辑错误、复杂代码库以及安全敏感代码——仍需要测试、断点调试，以及经验丰富的开发人员在将修复合并到代码库前进行审核。
