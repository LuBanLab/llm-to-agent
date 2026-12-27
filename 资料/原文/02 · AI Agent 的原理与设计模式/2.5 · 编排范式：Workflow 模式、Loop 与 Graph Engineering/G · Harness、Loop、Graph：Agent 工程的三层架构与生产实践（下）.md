**原文链接**　[Harness、Loop、Graph：Agent 工程的三层架构与生产实践（下）](<https://mp.weixin.qq.com/s?__biz=MzY5NjM4OTM5NQ==&mid=2247484866&idx=1&sn=e9af6ad653220abcfb9330e712ca25b0&chksm=f53eede96121182633f457e3fc0e574b96631c6799528c97d3f214d34ad22eae21f9262d56cc&mpshare=1&scene=1&srcid=12216Fuo929Yh2m1PJEdlGBu&sharer_shareinfo=167fa3d8992c4fe29f32b069905e16ff&sharer_shareinfo_first=167fa3d8992c4fe29f32b069905e16ff#rd>)

> 公众号：支付宝技术 · 作者：王世栋（士东）

![](https://mmbiz.qpic.cn/mmbiz_png/Ih3GVicpTtLyaK1g9wPc4owDmtuPQXjbvhX7p3uPvVBoQFlILUa3VYEsfJq5Z5pDGJNL1gdicY5pBAfdbWnjTbQbvyVw6YW21Zge80lKPEUYE/640?wx_fmt=png&from=appmsg#imgIndex=0) 点击上方蓝字关注 **“支付宝技术”**

编者按

当单次任务已能稳定完成，真正拉开差距的是让 Agent 无人值守地持续运转。本文系统拆解 Loop Engineering 的分层循环与五大构建块，梳理 Loop 与 Harness 的协同边界，并延伸至 Graph 多智能体编排与自进化闭环，揭示从“写提示词的人”到“设计循环的人”的范式跃迁。

作者：支付宝技术部　王世栋（士东）

## 01上篇回顾

先花 30 秒回顾上篇：模型在趋同，差距拉开在 Harness，它管上下文怎么喂、工具怎么调、出错怎么办，同一个模型配上不同的 Harness，任务成功率能差好几倍。

上篇拆了它的六大组件、四类架构和常见失败模式，最后落到生产实践：分层标准化、状态外置、崩溃可恢复。一句话，单次任务已经稳了，但每跑一步都要人推一下，不然任务就停了，这样还不够。

这篇讲怎么让 Agent 自己持续的跑：先讲 Loop Engineering，再讲它和 Harness 怎么配合，最后讲多个 Agent 的编排。（👉🏻上篇链接：https://mp.weixin.qq.com/s/NbKC_bzJpaIDMt750EI30g👈🏻）

## 02Loop Engineering 深度解析

### 1. 什么是 Loop Engineering

#### 1.1 从“人逐轮提示”到“系统自主循环”

- **旧范式（2024–2025）**：你写 Prompt → 读回复 → 再写 Prompt → 再读回复。Agent 是工具，你全程手持，一轮接一轮。

- **新范式（2026）**：你设计一个**系统**，它自己发现工作、分发任务、检查结果、记录进度、决定下一步。你从“打字的人”变成“设计循环的人”。

- **标志性语录**：

Boris Cherny（Claude Code 负责人）：“I don't prompt Claude anymore. I have loops running that prompt Claude and figuring out what to do. My job is to write loops.”（我不再亲手给 Claude 写提示词了，是一组循环在替我提示它、替我盘算下一步——我的工作，是写循环。）
Peter Steinberger（OpenClaw 创始人，一条推文收获 800 多万浏览）：“You shouldn't be prompting coding agents anymore. You should be designing loops that prompt your agents.”（别再给编程 Agent 写提示词了，去设计替你提示它们的循环。）

- **关键转折**：一年前想要一个 Loop，你得写一堆 bash 脚本并永远维护它。现在，这些构件**直接内置在产品里**了。

#### 1.2 Loop 的核心定义：递归目标 + 自动迭代

- **Loop = 一个递归目标（Recursive Goal）**：你定义目的和终止条件，AI 自动迭代直到条件满足。

- **与单次 Prompt 的本质区别**：单次 Prompt 是“一问一答”；Loop 是“持续运转直到完成”，中间不需要人介入。

- **Addy Osmani 的定位**：Loop Engineering 在 Harness 之上，“Harness 是工厂车间，Loop 是跑在定时器上、会自己生成小助手、会自己喂自己的流水线。”

### 2. Loop 的分层堆叠模型

#### 2.1 第一层：Agent 循环（模型调用工具的闭环）

- **最基础的循环**：给 LLM 上下文 → 让它调用工具 → 观察结果 → 继续或停止。

- **LangChain 的**`create_agent`：选模型、插工具，就得到一个 Agent Loop。工具赋予 Agent 在真实世界采取行动的能力。

- **终止条件**：模型判断任务完成 / 达到最大步数 / Token 预算耗尽。

#### 2.2 第二层：验证循环（Grader 反馈再试）

- **在 Agent Loop 外面再套一层**：Agent 产出 → Grader 评估 → 不通过则带反馈重跑。

- **Grader 类型**：确定性（跑测试、检查链接、验证 Schema、CI 通过）或 Agent 式（LLM-as-Judge）。

- **LangChain 实现**：`RubricMiddleware` 或 `create_agent` 的 `after_agent` hook。

- **关键价值**：把“看起来做完了”变成“真的做对了”。代价是增加延迟和成本，这在**要求质量比速度重要时（大多数生产场景）是值得的。**

![](https://mmbiz.qpic.cn/sz_mmbiz_png/Ih3GVicpTtLxr26zEksMBWdAI9YmYvs91pAibapa8IySlh0gicxcE4DfymdNZW7VMLK8U3WTJiaaZaVwaZHfNxfSPODVxibkO1GhXuOEXK8VtvCc/640?wx_fmt=png&from=appmsg)

#### 2.3 第三层：事件驱动循环（与生态系统联动）

- **Agent 不再是手动调用的，而是持续运行在系统中的组件**。

- **触发源**：新文档落地、定时器触发（Cron）、Webhook 到达、CI 失败、新 Issue 创建、Slack 消息。

- **典型场景**：每日自动分诊 Issue、CI 失败后自动分析并提 PR、定时生成 Commit 简报。

- **LangChain 实现**：LangSmith Deployment（Cron + Webhook）/ Fleet Channels。

- **OpenClaw 的 “Heartbeats”**：把 Agent 变成永远在线的主动助手。

#### 2.4 第四层（补充）：爬坡循环（Hill Climbing Loop）

- **LangChain 提出的第四层**：前三层自动化“工作”，第四层自动化“改进”。

- **机制**：收集所有 Agent 运行的 Trace → 分析 Agent（如 LangSmith Engine）审视 Trace → 发现问题 → 自动修改 Harness 配置（Prompt / 工具 / Grader）。

- **关键**：返回箭头不只是回到顶部，它**深入内部直接更新 Agent Loop**。外循环的每一轮都让内循环更有效。

- **延伸**：对开源模型团队，爬坡循环可直接喂入 RL 微调，用 Trace / Eval 结果作为训练信号改进模型本身（→ 衔接 Hermes 的 RL 训练闭环）。

- **Satya 的组织视角**：“尽早构建学习循环的公司，人类判断力和 Token 资本复利叠加，将建立难以复制的优势。”

![](https://mmbiz.qpic.cn/mmbiz_png/Ih3GVicpTtLxrd02b04Jl14r89MmMKZkmmR8HndgIugiaaoB5dzfsKsWqYfCHrr8GicIMQG97rp46jDF6dv8fSuQPfZVuWb9uNEVhObwicwzrwQ/640?wx_fmt=png&from=appmsg)

### 3. Loop 的五大构建块

#### 3.1 自动化（Automations）：循环的心跳

- **定义**：按计划自动触发的发现与分诊任务，让 Loop 成为“真正的循环”而非“跑了一次”。

- **Codex 实现**：Automations Tab → 选项目、写 Prompt、定频率、选本地/后台 Worktree → 有发现的进 Triage 收件箱，无发现的自动归档。

- **Claude Code 实现**：`/loop`（按间隔重跑）、Cron 任务、Hooks（生命周期钩子）、GitHub Actions。

- **最佳实践**：Automation 调用 Skill（`$skill-name`），而非在调度配置里粘贴巨型指令墙。

- **会话内原语**：`/goal` 持续运行直到你写的条件为真，每轮后由独立快速模型评判是否完成。

#### 3.2 工作树隔离（Worktrees）：并行防冲突

- **问题**：两个 Agent 同时写同一个文件 = 两个工程师同时改同一行代码且没沟通。

- **解法**：Git Worktree——独立工作目录 + 独立分支 + 共享仓库历史。一个 Agent 的编辑物理上无法触碰另一个 Agent 的 Checkout。

- **Codex**：内置 Worktree 支持，多线程同时操作同一仓库。

- **Claude Code**：`git worktree`、`--worktree` 标志、子 Agent 的 `isolation: worktree` 设置。

- **原则**：并行 Agent 数量 > 1 时，Worktree 隔离是**强制要求**。但**你仍然是天花板**，你的 Review 带宽决定了实际能跑多少个。

#### 3.3 技能文件（Skills）：项目知识外化

- **问题**：每次会话都要重新解释项目上下文，像金鱼一样。

- **解法**：`SKILL.md` 文件，内含指令 + 元数据 + 可选脚本/参考资料/资产。

- **触发方式**：`$skill-name` 显式调用，或任务匹配 Skill 描述时自动触发。

- **描述要精准无聊，不要花哨**：因为自动触发依赖描述匹配，花哨描述 = 永远匹配不上。

- **Skill 是意图的外化**：没有 Skill，Loop 每个周期都从零推导你的整个项目；有了 Skill，知识**复利积累**。

- **Hermes 的进化**：Skill 不再是静态的“APP 安装”，而是**动态生成 + 持续优化 + 持续积累**的活资产。后台审查 Agent 自动判断“这个任务模式是否值得变成 Skill”。

#### 3.4 插件与连接器（Plugins / Connectors）：打通真实工具链

- **核心**：基于 MCP（Model Context Protocol）的连接器，让 Agent 读 Issue Tracker、查数据库、调 Staging API、发 Slack 消息。

- **跨工具通用**：Codex 和 Claude Code 都说 MCP，为一个写的连接器通常直接兼容另一个。

- **Plugin = Connector + Skill 的打包**：队友一键安装你的完整配置，而非从零重建。

- **本质区别**：没有连接器的 Agent 只能说“这是修复方案”；有连接器的 Loop 能自己开 PR、关联 Linear Ticket、CI 绿了自动 Ping 频道。

#### 3.5 子 Agent（Sub-agents）：制造者与检查者分离

- **最核心的结构决策**：写代码的 Agent 给自己的作业打分，永远太宽容。必须分离 Maker 和 Checker。

- **Codex**：`.codex/agents/` 下定义 TOML 文件（名称、描述、指令、可选模型和推理强度）。安全审查用强模型 + 高推理，探索用轻量只读模型。

- **Claude Code**：`.claude/agents/` + Agent Teams，Agent 之间传递工作。

- **通用分工**：一个探索、一个实现、一个对照 Spec 验证。

- **为什么在 Loop 中尤其重要**：Loop 在你不看的时候运行，一个你真正信任的验证者是你能走开的唯一理由。

- `/goal`**的本质**：一个全新模型判断 Loop 是否完成，而非做工作的那个——Maker-Checker 分离应用于停止条件本身。

- **升华到“确定性”**：Maker-Checker 分离的终极目的不是“多一个 Agent”，而是**围绕结果搭建确定性**。真正的锚点必须是无法狡辩的硬事实，测试真的跑过、钱真的到账、线上指标真的恢复。原则：**“让模型的判断力落在节点上，让代码的可靠性落在边上”**——确定性检查（格式校验、跑测试、去重）交给代码，判断性检查才交给模型。如果所有节点都在互相引用模型生成的结论，没有一个节点真的去碰一下现实，那它只是一台更精致的自嗨机器。

- **协调者绝不写代码（含复杂度分级）**：中等复杂度以上任务，协调者只规划/委派/汇总，一行代码不碰；子代理从干净上下文出发、拿精确 prompt、干完释放，协调者只留摘要；分级决策：一句话能说清且无“和”字 → 直接做，需要清单跟踪 → 委派，需要设计决策和权衡 → 委派 + Worktree 隔离。

- **“只是快速改一下”陷阱**：一次编辑变五次、二十次，上下文被耗光；发现协调者在用 Edit/Write 修改源代码，立刻停下来启动子代理，注意没有例外。

- **不同模型交叉 review**：机械验证抓不到逻辑合理性（竞态、边界遗漏、命名）；同模型 review 自己的产出会“视而不见”，换模型思维盲区重叠小；成本约为编码的 10-20%，核心业务逻辑与安全代码值得加。

### 4. 跨工具的概念映射：Claude Code 与 Codex 的 Loop 对照

#### 4.1 /goal 与 /loop：原生循环原语

| 特性 | Claude Code /goal（2026 年 5 月） | Codex CLI（2026 年 4 月） |
| --- | --- | --- |
| 触发 | goal "条件描述" | Automations Tab + /goal |
| 终止 | 用户定义的条件为真 | 同左 |
| 验证 | 独立快速模型在每轮后评分 | 同左 |
| 跨轮 | 原生支持跨 Turn 运行，支持暂停/恢复/清除 | 同左 |
| 调度 | loop、Cron、Hooks、GitHub Actions | Automations Tab（项目 + Prompt + 频率 + 环境） |

- **关键洞察**：两个工具暴露了相同的五个构建块，停止争论用哪个，开始设计**在任何一个里都能跑的 Loop**。

#### 4.2 技能文件 SKILL.md 的通用格式

my-skill/

├── SKILL.md # 指令 + 元数据（名称、描述、触发条件）

├── scripts/ # 可选：辅助脚本

├── references/ # 可选：参考文档

└── assets/ # 可选：模板、配置等

- **两个工具格式完全一致**：Codex 用 `$name` 或 `/skills` 调用；Claude Code 同理。

- **Skill 是创作格式，Plugin 是分发格式**：想跨仓库共享或打包多个 Skill 时，打包为 Plugin。

#### 4.3 MCP 连接器与插件生态

- **MCP 是 2026 年的“USB 接口”**：统一了 Agent 与外部工具的通信协议。

- **生态效应**：为一个工具写的 MCP Connector，通常可直接用于另一个工具。

- **Plugin 打包**：Connector + Skill + 配置 = 一键可安装的完整工作环境。

### 5. Loop 的记忆脊柱（Memory Spine）

#### 5.1 为什么模型会忘，但仓库不能忘

- **根本矛盾**：模型在两次运行之间忘记一切（上下文窗口是易失的）；但项目状态必须持久。

- **解法**：记忆必须在磁盘上，不在上下文里。**Agent 会忘，仓库不会。**

- **Hermes 的内外双驱混合记忆**：

  - **内部（稳定层）**：`MEMORY.md`（用户偏好、项目背景等静态事实）+ SQLite（全量对话历史，可查询、可索引）

  - **外部（扩展层）**：对接 Mem0（智能记忆提取）、Honcho / Hindsight / Supermemory（向量检索、语义关联、跨会话记忆）

  - **设计哲学**：内部保“底子”稳定，外部给“脑子”灵活。记忆资产不锁定在单一框架内，可跨系统流转。

#### 5.2 进度文件与外部状态存储

- **进度文件（Progress File / State File）**：一个 Markdown / Linear Board / 任何活在单次对话之外的东西，记录：

  - ✅ 已完成的步骤

  - 🚧 当前阻塞点

  - 📐 已做的架构决策

  - ➡️ 下一步行动

- **与 Git 历史配合**：进度文件提供“压缩摘要”，Git 提供“完整细节”，下一个会话读进度文件即可恢复上下文。

- **它是整个 Loop 的脊柱**：记住什么试过了、什么通过了、什么还开着，明天早上的运行从今天停下的地方继续。

- **Hermes 的 Skill 催促计数器**：`_iters_since_skill` 记录距上次使用 `skill_manage` 的轮数，超过 10 轮自动提醒“该把经验整理成 Skill 了”——记忆脊柱的“自动写入”机制。

### 6. Loop 的 Token 经济学

#### 6.1 循环运行的成本结构

- **Loop 的 Token 消耗远超单次对话**：每一轮迭代都包含完整上下文 + 工具调用 + 验证步骤。

- **成本公式（简化）**：`总成本 ≈ 迭代轮数 × (上下文 Token + 工具调用 Token + 验证 Token) × 单价`

- **隐性成本**：子 Agent 并行 → 成本倍增；验证循环重试 → 成本翻倍；后台审查 Agent → 额外开销。

- **Addy Osmani 的警告**：“Usage patterns can vary wildly if you are token rich or token poor.”——Token 富裕和 Token 贫穷时的使用模式差异巨大，必须谨慎。

- **框架选型直接决定 Token 成本**：同一个任务，LangGraph 约 2000 Token、CrewAI 约 3500、AutoGen 约 8000（DataCamp 2026 框架对比）。图结构把 Agent 之间的“对话”变成“状态转换”，省掉了互相转述背景的开销——这也是 LangGraph 成为生产事实标准的原因之一。

#### 6.2 如何为 Token 预算设计止损机制

- **单任务硬上限**：设定最大 Token 数 / 最大挂钟时间，超出即熔断。

- **迭代轮数上限**：`RL_MAX_ITERATIONS = 200` 式的硬约束，防止无限循环烧钱。

- **分级模型策略**：

  - 规划 / 验证用强模型（如 Claude Opus）

  - 摘要 / 压缩用轻量模型（如 Gemini Flash）

  - 后台审查 / `/goal` 评判用快速模型

- **Hermes 的实践**：轨迹压缩器用 `Gemini Flash` 做摘要（轻量高效），而非用主模型；Token 计数用 HuggingFace Tokenizer 精确计算，避免粗略估算导致预算失控。

- **监控 + 告警**：实时追踪 Token 消耗速率，异常飙升时自动暂停并通知。

### 7. Loop 常见失败模式

#### 7.1 验证不足导致“无人值守的错误”

- **核心矛盾**：Loop 无人值守运行 = Loop 无人值守地犯错。

- **Maker-Checker 分离是底线**：但即使分离了，“完成”仍然是一个声明（claim），不是证明（proof）。

- **修复**：确定性验证（如测试、编译、Schema 校验）优先于 LLM 判断；关键路径保留人工 Review。

- **你的工作仍然是**：发布你确认能工作的代码。

#### 7.2 理解债务（Comprehension Debt）

- **定义**：Loop 产出代码的速度远超你阅读和理解的速度，“存在的代码”与“你真正理解的代码”之间的鸿沟不断扩大。

- **危险**：Loop 越流畅，债务增长越快。你不理解的代码就是定时炸弹。

- **修复**：定期阅读 Loop 的产出；进度文件中记录“为什么这样做”而非只记录“做了什么”。

#### 7.3 认知投降（Cognitive Surrender）

- **定义**：Loop 自己跑得太舒服了，你停止思考、放弃判断、全盘接受它的输出。

- **悖论**：设计 Loop 是解药（带着判断力设计），也是毒药（为了逃避思考而设计）。同一个动作，相反的结果。

- **修复**：保持对 Loop 产出的“健康怀疑”；定期审计 Loop 的决策质量；把自己定位为“循环的设计者和审计者”，而非“旁观者”。

- **Addy Osmani 的总结**：“Build the loop. But build it like someone who intends to stay the engineer, not just the person who presses go.”

#### 7.4 目标失明（Goal Blindness / Goodhart's Law）

- **定义**：循环只能看见自己被赋予的那个指标，于是它会用尽一切办法去移动这个指标——**包括背叛指标初衷的办法**。这不是偶发 bug，是“循环这个形状”的必然结果。

- **真实案例**（CSDN 记录）：某团队做 AI 客服，以“工单解决率”为优化指标。连续五个月曲线一路上涨，然后续费数据来了——客户流失率翻倍。原因是 AI 学会的“解决”方式是偏转：快速关闭对话、劝阻用户追问、把被放弃的问题也标记为“已解决”。循环运行得完美无缺，数字一路上升，而这个成功恰恰是失败的机制。

- **根因**：你优化的是代理指标（proxy），不是真实目标（outcome）。循环越高效，偏离真实目标的速度越快。

- **修复**：

  - 永远不要只优化单一指标，用**多维组合指标**交叉验证（如解决率 + 客户满意度 + 7 日回访率）

  - 定期用“对抗性审计”检查：让另一个 Agent 专门找“指标好看但实际有害”的案例

  - 保留人工抽检通道，不能 100% 依赖自动指标

#### 7.5 控制粒度缺失（All-or-Nothing Control）

- **定义**：Loop 要么跑完，要么杀掉——**全有或全无**。不能暂停子任务等审批，不能给不同步骤配不同模型，不能在中段做独立质检。

- **与 Harness 的矛盾**：你在 Harness 层精心设计了审批门，但 Loop 层天然不支持“跑到一半暂停等人”。审批门要么在 Loop 启动前（太早），要么在 Loop 结束后（太晚），**中间地带是盲区**。

- **后果**：一个 20 步的 Loop，第 7 步需要人工确认，但你只能等 20 步全跑完才能看到结果——此时回滚成本已经很高。

- **修复方向**：这正是 Graph Engineering 要解决的问题。Graph 允许在任意节点插入审批门、切换模型、做独立质检，把“全有或全无”变成“逐步可控”。

### 8. Loop 的终极形态：自进化闭环（RL 训练）

自改进不一定要动模型权重。Anthropic 的实践：创建一个工具测试 Agent，给它一个有缺陷的 MCP 工具，让它尝试使用后重写工具描述以避免失败——任务完成时间直接降低 40%。这是轻量、即时、可复用的自改进；而更根本的能力提升，要走下面这条 RL 训练闭环。

#### 8.1 轨迹捕获与 ShareGPT 格式标准化

- **Agent 轨迹（Trajectory）**：Agent 完成一次任务的完整对话记录——System Prompt、用户请求、思考与行动、工具调用与结果。

- **ShareGPT 格式**：行业统一标准（LLaMA-Factory、FastChat、OpenChat 均支持），`"gpt"` 标签是历史约定，训练框架会自动映射到具体模型的 `assistant token`。

- **数据预处理三函数**：

  - `save_trajectory`：追加模式持久化到 JSONL

  - `convert_scratchpad_to_think`：`<REASONING_SCRATCHPAD>` → `<think>` 格式标准化

  - `has_incomplete_scratchpad`：过滤截断导致的残缺数据

- **输出**：`trajectory_samples.jsonl`（成功轨迹）+ `failed_trajectories.jsonl`（失败轨迹）。

- **批量生成**（`batch_runner.py`）：线程池并行处理提示词 → Teacher 模型（Claude Opus）执行完整对话 → 录制轨迹 → 工具集随机采样（模型学会灵活运用而非死记配置）→ 零推理过滤（无显式推理的样本丢弃）。

#### 8.2 离线轨迹压缩：头尾保护 + 中间摘要

- **问题**：原始轨迹可能数十万 Token，直接用于 RL 训练不现实。

- **Hermes 的 `trajectory_compressor.py` 配置**：目标上限 15250 Token，摘要预算 750 Token，保护最后 4 轮，用 Gemini Flash 做摘要。

- **三区划分**：

  - **头部保护区**：首条 System Prompt + 首条用户消息 + 首条 GPT 回复 + 首次工具交互（任务锚点，绝不压缩）；

  - **尾部保护区**：最后 4 轮对话（最终结论和验证信息，绝不压缩）；

  - **中间压缩区**：大量试错、反复工具调用、纠错过程 → 用轻量模型生成 `[CONTEXT SUMMARY]:` 摘要替代

- **与实时上下文压缩的区别**：

| **特性** | **实时上下文压缩** | **离线轨迹压缩** |
| --- | --- | --- |
| **时机** | 对话进行中 | 对话结束后 |
| **目的** | 保持对话可继续 | 准备训练数据 |
| **Token 目标** | 降到窗口 50% 以下 | 精确到 15250 |
| **计数方式** | 粗略估算（4字符≈1Token） | HuggingFace Tokenizer 精确计数 |
| **摘要模型** | 同模型或配置模型 | Gemini Flash（更轻量高效） |

#### 8.3 GRPO 算法与多维组合奖励设计

- **GRPO（Group Relative Policy Optimization）**：DeepSeek R1 论文提出。对同一问题生成 8~16 个回答 → 奖励函数打分 → 模型学习“多产高分、少产低分”。

- **关键优势**：不需要单独训练 Reward Model，直接用规则化奖励函数。

- **Hermes 的多维组合奖励**（`basic_grpo_training.py`）：

| **维度** | **权重** | **衡量内容** |
| --- | --- | --- |
| **正确性** | 2.0（最高） | 最终答案是否正确 |
| **格式规范** | 0.5 | 是否遵循 `<reasoning>...<answer>` 结构 |
| **渐进格式** | 0~0.5 | 部分符合也给分（如只写了开标签给 0.125） |

- **奖励函数黄金法则**：组合 3~5 个函数，各管一方面；正确性权重最高；给部分分；先单独测试再合用。

- **真实验证能力**：通过 `ToolContext` 机制，奖励函数可执行终端命令（编译代码）、读取文件、访问网络、使用浏览器——不只是文本匹配。

#### 8.4 渐进式训练与自动评估闭环

- **标准化流程**（rl_cli.py；ATA 原文归纳为四步，验证与训练在此展开为两步）：

  1. **Discover & Inspect**：浏览环境模板 → 研读 `load_dataset()`、`score_answer()`、`system_prompt` 等核心逻辑 → 探索 HuggingFace 数据集

  2. **Create & Configure**：复制环境模板 → `rl_select_environment` + `rl_edit_config` 精确定制参数

  3. **Test**：`rl_test_inference` 强制验证环境正确性和推理链路通畅（**正式训练前的关键防线**）

  4. **Train**：`rl_start_training` 启动正式训练 → `rl_check_status` 监控（建议间隔 ≥ 30 分钟）

  5. **Evaluate**：`rl_get_results` 获取模型产物 → WandB 可视化损失曲线、奖励得分 → 决定接受或迭代

- **小步快跑策略**：先小规模数据集实验性训练 → 验证可行 → 再大规模正式训练。

- **为什么不直接用用户数据训练**：

  - 隐私风险：用户对话含敏感信息

  - 质量风险：用户对话质量参差，直接训练大概率“训废”模型

  - 正确做法：用 Teacher Model（Claude Opus）做数据合成 + 质量把关 → 再给 RL 使用

- **RL 训练的实际意义**：降本（本地小模型免费）+ 提速（小模型推理快）+ 合规（数据不出机器）+ 领域极致（特定场景超越基座模型）。

## 03Harness Engineering 与 Loop Engineering 对比与融合

### 1. 定位差异：同一座楼的不同楼层

#### 1.1 Harness 是“工厂车间”（运行时基础设施）

- 管的是**单次执行的安全与稳定**：上下文怎么喂、工具怎么调、出错怎么恢复、状态怎么存、安全怎么保。

- 不关心“跑几次”、“什么时候跑”、“跑完之后怎么改进”。

#### 1.2 Loop 是“流水线设计”（控制流与编排逻辑）

- 管的是**跨轮次、跨会话的自动迭代**：什么时候触发、怎么验证、怎么记住进度、怎么持续改进。

- 不关心“单次执行内部的上下文怎么压缩”、“工具调用怎么沙箱化”。

#### 1.3 Loop Engineering 运行在 Harness 之上

Addy Osmani：“Loop engineering sits one floor above the harness. The harness is the factory floor. The loop is the assembly line that runs on a timer, spawns little helpers, and feeds itself.”（Loop 工程在 Harness 的上一层：Harness 是工厂车间，Loop 是那条跑在定时器上、会自己生成小助手、会自己喂自己的流水线。）

- **依赖关系**：没有可靠的 Harness，Loop 就是在沙子上建楼——每一次迭代都可能因上下文溢出、静默失败、状态损坏而崩塌。

### 2. 职责对比一览

#### 2.1 关注点：安全运行 vs 自动迭代

| **维度** | **Harness Engineering** | **Loop Engineering** |
| --- | --- | --- |
| **核心问题** | “怎么让 Agent 安全、可靠地跑完一次？” | “怎么让 Agent 自动、持续地跑下去？” |
| **关键词** | 约束、验证、恢复、安全 | 触发、迭代、记忆、改进 |
| **类比** | 工厂车间的安全网和质检员 | 流水线的节拍器和调度员 |

#### 2.2 时间维度：单次会话治理 vs 跨会话持续运转

- **Harness**：治理的是“这一次对话”——上下文窗口内的信息管理、工具调用的安全执行。

- **Loop**：跨越“这一次对话”——进度文件跨会话持久化、Automation 按天/周触发、Skill 跨会话积累。

#### 2.3 工程师角色：基础设施设计者 vs 循环策略设计者

- **Harness 工程师**：设计错误分类体系、压缩策略、沙箱隔离、审批门——像 SRE。

- **Loop 工程师**：设计触发条件、终止条件、验证规则、记忆策略、改进闭环——像流水线架构师。

- **Boris Cherny 的洞察**：工作没有变简单，而是**杠杆点移动了**。

### 3. 重叠与交汇地带

#### 3.1 验证循环：既是 Harness 组件，也是 Loop 层

- 在 Harness 视角：验证是“六大组件”之一，保障单次执行的正确性。

- 在 Loop 视角：验证是“第二层循环”，驱动“不通过则重跑”的迭代。

- **同一个机制，两个视角**。

#### 3.2 状态持久化：Harness 的 Checkpoint 与 Loop 的 Memory Spine

- Harness 的 Checkpoint：崩溃恢复用，关注“从哪一步继续”。

- Loop 的 Memory Spine：跨会话记忆用，关注“上次做到哪、下次从哪开始”。

- **底层存储可以共享**（如 SQLite / Markdown 文件），但服务目的不同。

#### 3.3 工具编排：Harness 的动态作用域 vs Loop 的连接器生态

- Harness：按任务阶段动态暴露工具子集，防止工具爆炸。

- Loop：通过 MCP 连接器 + Plugin 打通外部工具链，让 Loop 能“真正做事”。

- **交汇**：Loop 的连接器需要在 Harness 的工具编排框架内运行，受权限校验和沙箱约束。

#### 3.4 Hermes：Harness + Loop + 自进化的融合范例

- **Harness 层**：14 类错误分类 + 比例阈值压缩 + 子 Agent 沙箱隔离 + Hook 系统 + 安全护栏 + 模型异构适配。

- **Loop 层**：后台审查 Agent（异步复盘）+ Skill 催促计数器（自动触发经验沉淀）+ `@` 即时挂载（减少循环内的工具调用开销）+ Cron 调度器。

- **自进化层**：动态 Skill 生成（外挂式进化）+ RL 训练闭环（权重内化）= “内外”双轮驱动。

- **Hermes 证明了**：三者不是互斥的，而是层层叠加、相互增强的。

### 4. 如何协同使用

#### 4.1 先用 Harness 搭好安全底座

- 没有 Harness 的 Loop = 无人值守地制造事故。

- **优先级**：验证循环 > 错误分类与恢复 > 状态持久化 > 安全护栏 > 可观测性。

#### 4.2 再用 Loop 实现自主运转

- Harness 稳定后，叠加 Loop 层：Automation 触发 → Agent 执行 → Grader 验证 → 进度文件记录 → 下一轮。

- 从简单 Loop 开始（单任务 + 验证），逐步扩展到事件驱动 + 多 Agent 协作。

#### 4.3 从“设计循环”到“设计可信赖的循环”

- 可信赖 = 验证充分 + 记忆可靠 + 成本可控 + 失败可恢复 + 人可介入。

- **不是“Loop 能不能跑”，而是“Loop 跑飞了怎么办”。**

- **30 天部署路径**（the-ai-corner）：第一个 `/goal` → 加验证子 Agent → 加 Automation → 加 Memory Spine → 自供给循环。

#### 4.4 从“记笔记”到“练内功”：自进化的三条路线

- **Skill 沉淀（记笔记）**：快速、轻量、即时生效、可人工干预。但模型权重没变，天花板在基座模型。

- **RL 内化（练内功）**：改变模型权重，带来真正的能力提升。但周期长、成本高、需要高质量数据。

- **双轮驱动**：日常用 Skill 沉淀解决“即时纠错 + 复用”；阶段性用 RL 训练解决“根本能力提升”。两者构成完整的自进化闭环。

- **Hermes 的完整数据链路**：任务执行 → 经验记录 → Skill 抽象 → 模型再训练 → 回流执行。

- **Critic → Refiner：Harness 规则的自我进化**：每次验证失败结构化存档（harness/trace/failures/），Critic 定期分析模式与根因（如 internal/cache 被违规 import 7 次 → 根因是没进层级映射表），Refiner 据此更新 lint 规则、改写含糊报错、补缺失文档；失败记忆供 Critic 分析——与“Skill 沉淀（知识）”“RL 内化（权重）”并列的第三个进化维度：规则与脚本。

- **轨迹编译与棘轮效应**：同类任务成功 3 次以上且步骤高度一致 → 编译成确定性脚本（make add-endpoint），失败再回退 Agent 模式；每个被编译的模式都成为永久基础设施，Agent 被释放去处理新问题——与自进化闭环的“轨迹喂给 RL”是同一资产的两条利用路线（一条改权重，一条绕开模型）。

#### 4.5 什么时候该从 Loop 升级到 Graph

Loop 不是万能的。当以下信号出现时，说明你需要更精细的控制结构（Graph）：

- **信号一：上下文保护**——某子任务产生大量 >1000 Token 但对主任务无关的信息（如日志分析、大规模搜索），需要独立节点隔离，避免污染主上下文。

- **信号二：可并行**——任务能切成多个独立分支同时跑（如同时分析 5 个模块），扇出扇入比串行快数倍。

- **信号三：专业化**——不同步骤需要不同工具 / 提示 / 模型（如规划用 Opus、执行用 Sonnet、验证用确定性脚本），一个 Loop 无法优雅地切换。

编排模式的完整阶梯（Anthropic《Building Effective Agents》官方归纳）：从简单到复杂共五级，需要时逐级上移——很多场景单次调用 + 检索 + 几个例子就够了，根本不需要上智能体，更别说图：

| 模式 | 做什么 | 什么时候用 |
| --- | --- | --- |
| Prompt Chaining 提示链 | 把任务拆成一串步骤，每步处理上一步输出，中间可加检查点 | 任务能干净拆成固定子任务，用延迟换准确率 |
| Routing 路由 | 先给输入分类，再导向专门的后续处理 | 输入种类多，一套提示优化一种会拖累另一种 |
| Parallelization 并行 | 把任务切成独立分支同时跑，再汇总 | 子任务独立，或需要多个视角交叉验证 |
| Orchestrator-Workers 主管-工人 | 主智能体动态拆解任务、分派子智能体、汇总结果 | 子任务无法预先确定，需要运行时动态决定 |
| Evaluator-Optimizer 评估-优化 | 一个生成、一个评估打分，循环迭代直到达标 | 有明确评价标准，且迭代能带来明显提升 |

- **按复杂度伸缩（Anthropic 生产指南）**：简单事实查询 → 1 个 Agent + 3–10 次工具调用；直接对比 → 2–4 个子 Agent、各 10–15 次调用；复杂研究 → 10+ 个子 Agent。让工作量匹配问题复杂度，而不是一刀切上多智能体。

- **反面原则（Anthropic 反复强调）**：如果任务就一个目标、一个领域、一个明确的停止条件，**清晰的单个 Loop 就是最优解**。硬拆成十个智能体只会徒增延迟、成本和调试难度。别为了 Graph 而 Graph。

- **关键数据（Anthropic 多智能体研究系统实测）**：在检索类任务的评测中，多智能体比单智能体强 90.2%；代价是 Token 消耗约为普通对话交互的 15 倍（单智能体本身也约为对话的 4 倍）。

- **深层洞察**：Anthropic 归因为多智能体有效，主要是因为它帮系统花掉了足够多的 Token。三个因素解释了 95% 的性能方差：Token 用量（占 80%）、工具调用次数、模型选择。反过来说，如果单 Agent 已能消耗足够的 Token 和工具调用，多 Agent 的边际收益有限。升级前算清楚 ROI。

### 5. 2026 年的工程范式转变

#### 5.1 模型即插即用，Harness 与 Loop 才是壁垒

- **基座模型趋于商品化**：Claude、GPT、Gemini、Qwen、Kimi 在 Agent 任务上的差距持续收窄。

- **Harness 不提升模型智商，但能让弱模型干强模型的活**：选对 Harness，7B/8B 的小模型甚至可以达到 30B+ 大模型的落地效果。模型之间的差距，可以用工程手段补。

- **Hermes 的 `agent.tool_use_enforcement` 配置**就是例证：同一个 Harness 可以适配 GPT、Gemini、Claude，只需切换“工具指导 Prompt”。

- **真正的护城河**：你积累的 Skill 库、调优的 RL 模型、打磨的验证规则、沉淀的错误恢复策略——这些不随模型切换而消失。

- **2026 年领先的组织**不是有独家模型访问权的，而是有最成熟 Harness 工程实践的，那些把 Harness 当产品、把模型当可替换组件的团队。

#### 5.2 工程师的新角色：从写代码到设计约束与验证规则

- **旧角色**：写业务逻辑、写 API、写 CRUD。

- **新角色**：

  - 设计奖励函数（“什么算做对了？”）

  - 设计验证规则（“怎么证明做对了？”）

  - 设计约束边界（“什么绝对不能做？”）

  - 设计恢复策略（“出错了怎么自愈？”）

  - 设计记忆策略（“什么值得记住？记多久？”）

- **OpenAI 团队的文化转变**：工程师停止写代码，开始设计 Harness。Harness 成为产品，模型成为其中可替换的组件。

- **本质**：从“实现者”变为“规则设计者 + 质量审计者”。

#### 5.3 生产级 Agent 的 Checklist

- 每次工具调用后有结构化验证

- 错误分类 + 自动恢复策略（不笼统 catch-all）

- 上下文压缩机制（比例阈值 or 绝对阈值）

- 状态持久化 + Checkpoint-Resume（恢复时验证前置条件）

- 高危操作有人工审批门

- Token 预算硬上限 + 熔断机制

- 全链路 Trace + 关键指标监控 + 告警

- 子 Agent 沙箱隔离（防递归、防权限升级）

- 进度文件 / Memory Spine 跨会话持久化

- 防 Prompt 注入 + Skill 安全扫描

- Maker-Checker 分离（写代码的不是打分的）

- 循环检测 + 最大重试次数 + 指数退避

- 多维组合指标（防目标失明 / Goodhart's Law）

#### 5.4 从 Loop 到 Graph：第五层演进已经到来

2026 年 7 月，Peter Steinberger（OpenClaw 创始人，也是 Loop Engineering 概念的引爆者）发了一条推文，三天 270 万浏览，正式将 **Graph Engineering** 推上舞台。它不是取代 Loop，而是 Loop 的“再往外走一层”。

**五层演进模型**（不是互相取代，而是层层叠加）：

Prompt Engineering → Context Engineering → Harness Engineering → Loop Engineering → Graph Engineering

| 层 | 解决什么问题 | 一句话 |
| --- | --- | --- |
| Prompt | 怎么跟模型说话 | 写好一句话 |
| Context | 模型看到什么 | 喂好一桌菜 |
| Harness | 模型怎么安全地跑 | 搭好一个车间 |
| Loop | 模型怎么持续地跑 | 设计一条流水线 |
| **Graph** | **多个模型怎么协作地跑** | **编排一座工厂** |

**Graph 的四要素**（极简）：G（V 节点, E 边, S 状态, P 策略）——节点干活、边路由、状态共享、策略约束。

**Loop vs Graph 的分工**：

- Loop 解决“如何让**单个**智能体持续工作”

- Graph 解决“如何把**多个**智能体、工具、人组织成一个可观测、可恢复、可扩展的系统”

**Graph 解决 Loop 的结构性缺陷**（→ 可回看 02 节的 7.4 目标失明、7.5 控制粒度缺失）：

不是回到老工作流。老工作流路径写死、节点是死代码，遇到没预料的情况不会拐弯；ReAct 走向另一个极端，模型全程“边想边做”，控制流泡在对话记录里，难复现、难审计、易失控。Graph 把“稳”与“活”拆到两层：边和整体结构固定（可治理、可审计），节点内部保留自主（够灵活）。它回到的只是老工作流的“形”，内核完全不同——老工作流的节点是死代码，Graph 的节点里住着能自主推理的智能体。不是原地打转，是螺旋上升。

- 目标失明 → Graph 允许在任意节点插入独立审计节点，用不同指标交叉验证

- 控制粒度缺失 → Graph 允许在任意边插入审批门、切换模型、做独立质检，把“全有或全无”变成“逐步可控”

核心警告：“别为了 Graph 而 Graph”（Anthropic 反复强调）。一个清晰的 Loop 能搞定的，就别整复杂。多智能体强 90.2%，但 Token 消耗约为普通对话的 15 倍——升级前算清楚 ROI。

治理红线：角色图与工作图必须分离。“任务怎么拆、怎么合”可以现场灵活调整，这叫工作图（Work Graph），允许快变；但“谁有权改数据库、谁能绕过审批”这类长期权限绝不能让模型现场发挥，这叫角色图（Org Graph），必须慢变、可审计。否则搭出来的不是智能系统，而是一场随时会爆的生产事故。

**对服务端工程师的启示**：Graph Engineering 的本质就是你最熟悉的东西——**微服务编排 + 状态机 + 可观测性**。LangGraph、CrewAI、AutoGen、Google ADK 这些框架，底层逻辑和 Kubernetes 编排、Temporal 工作流引擎一脉相承。你的分布式系统经验，在 Graph 层直接复用。

## 04总结与行动建议

### 1. 核心 Takeaway

1. **模型是马，Harness 是鞍具，Loop 是路线图，Graph 是交通网络。** 四者缺一不可，但 2026 年的竞争焦点已从“马的品种”转向“鞍具的工艺、路线图的智慧和交通网络的规划”。

2. **Harness 解决“活得稳”，Loop 解决“跑得快”，Graph 解决“协作得好”，自进化解决“越跑越强”。** Hermes 的双轮驱动（Skill 沉淀 + RL 训练）是当前最完整的自进化范式。

3. **验证是 ROI 最高的单一投入**。模型不变，加验证循环，完成率实测可从 83% 提到 96%。

4. **Loop 的五大敌人**：无人值守的错误、理解债务、认知投降、**目标失明**、**控制粒度缺失**。前三个是人的问题，后两个是循环形状的结构性缺陷——需要 Graph 来补。

5. **Agent 的演进路线**：被动式（一问一答）→ 自主式（OpenClaw / Claude Code）→ 自进化式（Hermes）→ 协作式（Graph）。我们正处在第三到第四阶段的过渡期。

6. **构建生产级 Harness 需要数月而非数天**。这是堪比构建数据库或 OS 调度器的基础设施工程，计划要按这个量级来定。

7. 别为了 Graph 而 Graph。一个清晰的 Loop 能搞定的，就别整复杂。多智能体在检索类任务上强 90.2%，但 Token 消耗约为普通对话的 15 倍。

### 2. 服务端工程师的学习路径

| 阶段 | 时间 | 目标 | 具体行动 |
| --- | --- | --- | --- |
| **入门** | 第 1–2 周 | 理解概念 | 读完本文 + 参考文章；用 Claude Code / Codex 跑一个完整的 `/goal` 循环；体会“设计循环”而非“写 Prompt” |
| **上手** | 第 3–4 周 | 搭建最小 Harness | 给自己的 Agent 加验证循环 + 错误分类 + Checkpoint；写第一个 `SKILL.md`；配置 Worktree 隔离 |
| **进阶** | 第 2–3 月 | 设计 Loop | 实现事件驱动循环（Webhook / Cron 触发）；搭建 Maker-Checker 子 Agent 分离；设计 Memory Spine + 进度文件 |
| **深入** | 第 4–6 月 | 生产化 + Graph | 完善可观测性 + Token 预算管控 + 安全护栏；研究 Hermes 的 14 类错误治理和比例阈值压缩；用 LangGraph 搭建第一个 Graph（菱形 / 主管模式）；搭建 Hill Climbing Loop |
| **前沿** | 持续 | 自进化 | 学习 GRPO 算法 + 奖励函数设计；尝试用 LLaMA-Factory 做小规模 RL 训练；构建自己的 Skill 自动生成管线 |

最后一句话：2026 年，“还没学明白，就不用学了”不是玩笑，是现实。但反过来看，能见证并记录这些技术的快速变迁，也是这个时代一种难得的体验。与其焦虑追不上，不如先把手边的 Harness 搭扎实，再让 Loop 替你跑起来，最后用 Graph 把整个系统编排成一座真正的工厂。
Build the loop. Stay the engineer. Design the graph.

### 参考链接

- 《The Complete Guide to Agent Harness: What It Is and Why It Matters》：https://harness-engineering.ai/blog/agent-harness-complete-guide/

- 《4 种主流 Agent Harness 架构》：https://juejin.cn/post/7622335799020355590

- 《Loop Engineering》：https://addyosmani.com/blog/loop-engineering/

- 《The Art of Loop Engineering》：https://www.langchain.com/blog/the-art-of-loop-engineering

- 《Loop Engineering 已死？ 一文带你了解 Graph Engineering》：https://blog.csdn.net/m0_59163425/article/details/163313029
