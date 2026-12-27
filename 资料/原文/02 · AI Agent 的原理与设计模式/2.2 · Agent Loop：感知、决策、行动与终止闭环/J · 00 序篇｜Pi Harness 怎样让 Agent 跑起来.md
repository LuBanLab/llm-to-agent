**原文链接**　[00 序篇｜Pi Harness 怎样让 Agent 跑起来](<https://zhuanlan.zhihu.com/p/2089851071963440064?share_code=18kIIuDdATRFz&utm_psn=2092034634079065099>)

> 知乎作者：居丽叶

大家好，我是居丽叶。

从这篇开始，我会连载一个新系列——《如何基于 Pi 开发自己的 Agent 项目》，也会在https://github.com/juliye2025/pi-agent-notes 中更新。总共五篇：

- 00 序篇：Pi Harness 怎样让 Agent 跑起来
- 01 看懂 Pi：选对开发层，跑通第一个 Agent
- 02 组装 Pi：Tool、Context 与输出合约
- 03 组织 Pi：Router、Workers 与 Verifier
- 04 交付 Pi：从一次真实请求走到 Trace 与降级

本篇是序篇，会从包结构、一次请求的 body、上下文、Agent Loop 这几个角度，回答一个问题：**Pi 是怎么把一个只能一问一答的大模型，变成一个能读文件、能跑命令、能改代码的 Agent 的？**

先简单交代一下背景。Pi（中文可读作 π：pai）是一个开源 Coding Agent，TypeScript 写的，在 GitHub 上拿了 10 万 Star。它能接市面上几乎所有主流模型，把 Agent 最核心的 Loop 封装成一个最小可运行的 Harness。它也在很多爆火产品中得到了应用，比如 2026 年初的现象级开源 Agent —— OpenClaw，它在底层也是依赖 Pi 作为自己的 Agent 核心。

它的设计思想可以概括成：**如无必要，勿增实体**。

### 一、Pi 的包结构

打开 Pi 的仓库，第一反应是包很多。其实按职责看就这六个：

![](https://picx.zhimg.com/v2-9d159bf4f680d235c28888a806145c11_r.jpg)

- **pi-ai**：Pi 的一个抽象层。Pi 最初的设计目标就是能够接入所有的模型，但是每个模型厂商的 API 接口都各不相同，这个包可以抹平不同模型厂商之间 API 的差异，对上层（pi-agent）而言暴露一个统一的接口调用
- **pi-tui**：Pi 的终端 UI 工具，属于 pi-coding-agent 的一个依赖，封装了所有的终端交互和 UI 入口，相当于 coding agent 的一个开发者终端入口
- **pi-storage**：Pi 的存储抽象，它存在的目的是为了将 pi-agent 的 session 接入 DB，可以将会话信息进行持久化
- **pi-agent**：Pi 的核心包，它内部就是 Agent Loop 真正运行的地方，在内部实现了 Agent 全生命周期的钩子，并提供了一个最小可用的 Agent Harness
- **pi-coding-agent**：外部可以直接接入的 coding-agent，本质上是基于 agent 包的 harness 组件集合，包括 tools、context engineering、extensions、sessions 等

**补充**：pi-coding-agent 没有直接提供 sub-agent、background-bash、sandbox 等常规的 harness 组件，因为它的设计哲学是保持最小可用，这些都可以通过 extensions 来进行支持。

- **pi-agent-extensions**：这部分是开发者可以自由定制的模块，是 Pi 专门供开发者进行扩展的组件，比如 sub agent、sandbox、tools 等都可以通过这个 extensions 来进行扩展，它本质上是一个 TS 的函数
- 当然还有其他的包，比如 pi-server、pi-evals，但不在今天的重点讨论范围之内，就不一一介绍了，大家有兴趣可以自己去了解一下～

### 二、Pi 的设计思想：最小可用

看到过一个 Coding Agent 的比较好的定义是：**Coding Agent = Model + Harness**

If you are not the model, you are the harness.

对比一下你就明白它有多克制。一般你以为 Harness 该有的东西——Agent Loop、Tools、Context Engineering、Sandbox、Sub Agent、Observability——Pi 一个都没有：

![](https://pica.zhimg.com/v2-1520960369ca76d12fa5d84c8824e8fe_r.jpg)

只提供了 Agent Loop、最基本的 Tools 和简单的 Context Engineering 层。之所以这样，是因为 Pi 的设计目标就是最小可用，官方不希望它的基础包很臃肿；但开发者实际上又需要其他模块，那怎么办呢？可以通过 pi-extensions 来实现，比如：

- 集成 sub agent，可以用 [pi-subagents](https://github.com/tintinweb/pi-subagents)
- 集成 sandbox，可以用 [pi-agents-tmux](https://github.com/vanillagreencom/vstack/tree/main/pi-extensions/pi-agents-tmux)

总之需要什么样的扩展，我们就去寻找或者去创造。

保持最小原则的方式就是：

1. 核心保持最小 —— agent-loop
2. 能力交给外围 —— extensions

代价是开箱即用的”全家桶感”弱一点；好处是你读源码的时候，直接就能看到 Agent Loop 的骨架。

### 三、请求体的结构

谈 Context Engineering 容易停在概念上。我们直接来看：Pi 每次调模型，给模型发的 HTTP body 里到底装了什么？

抓包简化一下，长这样：

```json
{
  "model": "gpt-...",
  "input": [
    {
      "role": "developer",
      "content": "你是 pi 里的 coding 助手。可用工具：read / bash / edit / write。当前目录：/Users/.../pi。已加载的 skill：github-triage、incident-analysis... 当前日期：2026-07-28"
    },
    { "role": "user", "content": "请用 github-triage 分析一个 GitHub issue" },
    { "type": "function_call", "name": "read", "arguments": "{\"path\":\".../SKILL.md\"}" },
    { "type": "function_call_output", "output": "---\nname: github-triage\n..." }
  ],
  "tools": [
    { "name": "read", "description": "...", "parameters": { ... } },
    { "name": "bash", "description": "...", "parameters": { ... } },
    { "name": "edit", "description": "...", "parameters": { ... } },
    { "name": "write", "description": "...", "parameters": { ... } }
  ],
  "stream": true
}
```

真实的包比这个长几十倍（光 `tools` 里每个工具的 schema 就好几屏），但结构就是两块：

- **`input`**：上下文。系统提示词 + 用户消息 + 历史上所有的工具调用和结果。
- **`tools`**：这次允许模型调用哪些函数，每个函数什么参数。

值得一提的是 Pi 的系统提示词特别短。

有一篇文章[The DNA of Coding Agents: Codex CLI vs Gemini CLI vs Claude Code vs Pi — System Prompts Compared](https://codex.danielvaughan.com/2026/04/19/system-prompts-compared-codex-gemini-claude-code/)专门做过关于不同 Coding Agent 系统提示词的研究：Codex CLI 的 system prompt 大概 6000 token，Gemini CLI 5000–6000，Claude Code 3000–5000，而 **Pi 默认只有 181 个词左右、约 350 token**，这也体现了 Pi 的「小」的理念。

Pi 的系统提示词组装在这里：[pi/packages/coding-agent/src/core/system-prompt.ts](https://github.com/earendil-works/pi)

### 四、Context Engineering

知道了发什么，再看怎么管理上下文。

### Context 的初始化

每次会话开始，Pi 会拼四块东西进上下文：

![](https://pic1.zhimg.com/v2-d3d92972b4db5542c6128ac9d48a6ef0_r.jpg)

1. **System Prompt**：内置的那一小段，也可以在项目根目录放一个 `.pi/SYSTEM.md` 覆盖；
2. **Tools / Skills 清单**：工具或技能有变化时重新算一次，注入可用列表；
3. **项目上下文**：自动从工作目录往上找 `AGENTS.md`（也认 `CLAUDE.md`），把项目约定喂给模型；
4. **环境信息**：当前 Agent 的工作目录、项目的重点文档路径等辅助信息，帮助大模型正确判断当前工作目录

### Context 的压缩

当前主流的所有 Agent 必然都会做上下文的压缩，主要是为了解决历史的 Messages 随着时间推移不断堆积的问题，几乎所有 Coding Agent 的实现思路都差不多。

Pi 的触发条件是：当前上下文 token 数 > 模型窗口 − 预留的 16384 token。压的时候它保留最近 20000 token，把更早的历史交给模型总结成一段 summary，再把 `system prompt + summary + 最近消息` 作为下一轮的输入。

还有一个很贴心的设计：**切分支也会触发压缩**。你在 git 切分支后，Pi 会给模型发一段branch summary，告诉它工作区文件变了什么，免得模型突然发现文件面目全非、以为自己出错了。

### Tools 的截断

Context Engineering 不仅体现在初始化的上下文组装和运行时上下文的压缩，更体现在工具调用的过程中，因为前者其实属于 Coding Agent 的低频行为，而工具调用才是真正的高频行为。这个环节的设计哲学就是：**管理工具的输出，尽可能避免往 Context 塞入过多的内容。**

想象一下，我们每一次工具调用的目的是对外界产生影响，而模型需要获取这个工具调用的结果便于采取下一步的行动。如果模型调用了一个工具运行了一个脚本，这个时候脚本返回了海量的内容，如果不加控制，那么便会顷刻间塞满模型上下文，导致任务的完成能力直线下降；即便有上下文压缩也难以为继，因为压缩必然伴随很多信息丢失，最终的任务质量也会很差。所以我们需要对每个工具的输出做管理，在 Pi 中这个方式主要是截断：

```typescript
export const DEFAULT_MAX_LINES = 2000;          // 2000 行
export const DEFAULT_MAX_BYTES = 50 * 1024;     // 50KB
export const GREP_MAX_LINE_LENGTH = 500;        // grep 单行 500 字符
```

Pi 的具体限制：

| 工具 | 截断方向 | 行 / 条目限制 | 字节限制 | 特有参数 |
| --- | --- | --- | --- | --- |
| read | head（保留开头） | 2000 行 | 50KB | offset / limit（分页续读） |
| bash | tail（保留结尾） | 2000 行 | 50KB | 全量输出溢写到临时文件 |
| grep | head | 100 条匹配 | 50KB | 单行超 500 字符则截断加 truncated |
| find | head | 1000 条结果 | 50KB | — |
| ls | head | 500 个条目 | 50KB | — |

- Pi 的工具截断建立在共享的 `truncate.ts` 之上，核心是「行数 + 字节数」双限制、谁先触发谁生效（默认 2000 行 / 50KB）
- 各工具按语义定制：read 砍尾（保留文件开头）、bash 砍头（保留命令结尾的错误与结果）、grep / find / ls 各设匹配数、结果数、条目数上限

### 五、Agent Loop

Pi 的 Agent Loop 放在 pi-agent 这个包下。通常情况下 AgentLoop 是一个无限循环，在 Pi 当中使用两个循环来做 AgentLoop，核心是要满足两种情况下的用户介入。我们先来看看这个 AgentLoop 大概结构：

```typescript
while (true){
    while ( 是否有pendingMessage ){
        // 消费pendingMessage
        if (pendingMessages.length > 0) {
            for message in pendingMessages:
                currentContext.messages.push(message)
                newMessages.push(message)
            pendingMessages = []
        }
        // 请求大模型
        assistantMessage = await streamAssistantResponse(currentContext, config)

        // 处理assistantMessage，执行工具等

        // 捞 steering 消息：用户在 agent 运行中插队的新消息
        pendingMessages = await getSteeringMessages()
    }

    // 内层退出：说明没有工具要继续，也没有 steering 消息
    // agent 本来要停了，这时再看看有没有 follow-up
    followUps = await getFollowUpMessages()

    if (followUps.length > 0) {
        pendingMessages = followUps
        continue
    }

    break
}
```

- 双循环消费三个队列
- 关注 pendingMessages、followUpsMessages、steeringMessages

### Loop 核心流程

![](https://pic4.zhimg.com/v2-96c717873e53423fc02cdfdea2d276f9_r.jpg)

- 在 AgentLoop 双循环中维护了两个队列：steeringMessages、followUpMessages
- 它们最终都会进入 pendingMessages 被内层循环消费
- steeringMessages 会在每一个 turn 进行感知，如果有则直接在内层进行介入
- followUpsMessages 会在每一个 runLoop 被消费，如果存在也会最终放入内层消费

### Loop 里面的事件

![](https://pic2.zhimg.com/v2-ed6520fa0855ce357f5a128d3d31432f_r.jpg)

各个事件的详细说明如下：

| 概念 | 精确定义 | 开始 / 结束事件 |
| --- | --- | --- |
| Agent | 一次完整 agent run，从用户任务开始到彻底收工。一个 Agent run 可以包含多个 turn。 | agent_start / agent_end |
| Turn | 一次 assistant response，加上该 response 触发的所有工具执行和 toolResult。 | turn_start / turn_end |
| Message | 写入 transcript / context 的消息单元，例如 user、assistant、toolResult。 | message_start / message_update / message_end |
| Tool execution | 工具执行过程本身，不是 message；toolCall 是 assistant message 的内容块，toolResult 才是独立 message。 | tool_execution_start / tool_execution_update / tool_execution_end |

关于 message 的额外说明：

- 在 Pi 中有这么几类 message：`user`、`assistant`、`tool`
- `user` 和 `toolResult` 的 message lifecycle 几乎是一瞬间同步完成的，基本属于为了提供事件完备而定义
- 而 `assistant` 和 `toolExecution` 的 message lifecycle 是有明显的中间过程的

完整顺序可以理解成：

```
turn_start

    message_start(user)
    message_end(user)

    message_start(assistant)
    message_update(assistant) × N
    message_end(assistant)

    tool_execution_start
    tool_execution_update*
    tool_execution_end

    message_start(toolResult)
    message_end(toolResult)

turn_end
```

讲到这里，你应该能看出来 Pi 的设计取舍：

- 模型层、Runtime 层、产品层、界面层分开；
- 核心只跑 Loop，不堆功能；
- Context 该截的截、该压的压；
- 事件流完整开放，外面想接什么接什么。

基于此，我开发了[行政Agent系统](https://mp.weixin.qq.com/s/1qmJ5PiShtf48fhM3LaGow)，它有 Python 后端、MongoDB、权限系统、Web 界面，还有一堆行政业务（制度问答、公文流转、跨部门会签）。整套系统长这样：

![](https://picx.zhimg.com/v2-b609a3a8e8d90e4715d4d9dccdcb82b3_r.jpg)

中间蓝色那层（L2 · Harness 多智能体协同层）才是 Pi Runtime 真正待的位置——Intent、Rewriter、Retrieval、Answer、Verifier 这些 Agent 都跑在它上面。它外面还有接入层、Loop 自进化层、数据检索层和 K8s 部署层，那些全是我们自己的业务代码，不交给 Pi。

写到简历上就是这样：

![](https://pic4.zhimg.com/v2-b9451fab5dfa746c938252f4e16de567_r.jpg)

如果你想找一个已经实现好的、可以直接写在简历上的、基于pi agent开发的自进化multi-agent项目，可以用我这个。

[项目的详细介绍。](https://mp.weixin.qq.com/s/1qmJ5PiShtf48fhM3LaGow)

本系列后面四篇，我们要做的事就是：取 Pi 它的 `pi-agent-core + pi-ai` 两层，嵌进自己的产品里。

---

**下一篇预告｜01 看懂 Pi：选对开发层，跑通第一个 Agent**

Pi 那一堆包、五个调用入口，到底从哪个下手？我们建一个 `pi-minimal` 目录，装依赖、配模型、写 30 行代码，亲手看到第一句流式回复打在终端上。
