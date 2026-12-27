## 一、后训练强化学习路线：RLHF vs RLAIF 与 PO 算法统一视角

### RLHF vs RLAIF 对比与 Policy Optimization（PO）统一优化框架

> **来源**：[[B · MiniMind 大语言模型]] · Ⅳ 强化学习 · 路线对比与 PO 算法的统一视角

在 LLM 的后训练实践中，常见的强化学习路径主要有两条：

1. **基于人类反馈的强化学习 (Reinforcement Learning from Human Feedback, RLHF)**

- 通过**人类**对模型输出的偏好进行评价来训练模型，使其生成更符合人类价值观和偏好的内容。

2. **基于AI反馈的强化学习 (Reinforcement Learning from AI Feedback, RLAIF)**

- 使用**AI模型**或其他可自动验证的机制来提供反馈，而不直接依赖人类标注。
- 这里的“AI feedback”在广义上也可以扩展到规则奖励、Ground Truth 校验、代码解释器、环境反馈等自动化信号。

|类型|裁判|优点|缺点|
|---|---|---|---|
|RLHF|人类|更贴近真实人类偏好|成本高、效率低|
|RLAIF|模型|自动化、可扩展性强|可能偏离人类真实偏好|

二者本质上都属于利用某种形式的"**反馈**"来优化模型行为的强化学习范式。

不过在具体实践里，它们并不只是反馈来源不同：奖励是否可验证、是否连续、是否依赖环境交互、是否延迟到整轮结算，都会直接影响训练形态与工程实现。

#### 👀 PO算法的统一视角

在介绍实现具体算法之前，我先以个人理解的极简视角，阐述所有Policy Optimization (PO)算法的统一共性。

说到底，这里讨论的 PO 算法都只是在优化一个期望：

JPO=Eq∼P(Q),,o∼πθ(⋅∣q)[Φ(rt,At)⏟策略目标−h(KLt)⏟正则项]

训练时，只需**最小化负目标函数**，即：

LPO=−JPO

这个框架只包含三个核心组件：

- **策略项** Φ(rt,At): 如何结合概率比 rt 和优势 At 更新策略
- **优势项** At: 如何计算优势，这很重要！大模型算对定积分也不足为奇，小模型回答对加减法优势通常都是正的
- **正则项** h(KLt): 如何约束变化幅度 KLt, 既防止跑偏又防止管的太死

（展开）符号说明

|符号|含义|说明|值域|
|---|---|---|---|
|q|问题/提示词|从数据集 P(Q) 中采样|-|
|o|模型输出序列|由策略 π 生成|-|
|rt|概率比|rt=πθ(ot∣q,o<t)πold(ot∣q,o<t)|(0,+∞)|
|At|优势函数|衡量某个动作相比基线有多好|(−∞,+∞)|
|KLt|KL散度|防止策略偏离参考模型太远|[0,+∞)|

不同的**xxPO算法**本质上只是对这三个组件的不同设计的实例化！

---

### RLAIF / RLVR 广义反馈、奖励机制多样性与奖励稀疏问题

> **来源**：[[B · MiniMind 大语言模型]] · 7' RLAIF · 数据格式、Model/Rule/Environment 奖励与奖励稀疏分析

稍微花篇幅解释一下，我还是更想把这一节叫作 `RLAIF`，虽然严格来说，这个命名并不完全准确。像 RLVR 这类依赖可验证奖励的路线，本身有相对独立的脉络，很难被简单并进狭义的 AI feedback 里。 但如果把“AI”理解得稍微宽一点，我又觉得这个名字并非完全说不通：奖励既可以来自奖励模型、judge model 这类显式的智能体，也可以来自规则函数、Ground Truth校验、工具调用结果、环境返回状态这类可自动获得的信号。规则足够复杂、符号系统足够丰富时，它们和“智能反馈”之间的边界，本来就未必那么泾渭分明。 因此这一章更想讨论的，其实是 LLM 在 SFT 之后，借助各种**非人工、可自动获得的反馈信号**继续做强化学习优化的方法。比如数学题答案是否正确、工具调用执行代码能否通过测试用例、推理过程是否符合格式...都可以自动化判断。 对于单轮可验证任务，这类反馈往往更接近“即时打分”；而在 Agentic RL 场景中，奖励则更常表现为多步交互后的延迟结算，甚至直接来自环境本身。 它们共同的特点通常都是**On-Policy**与**可扩展性强**——不需要昂贵的人工标注，可以生成海量训练样本，让模型在在线大量试错中快速进化。

MiniMind 着手实现**2+N**种基本+前沿的RLAIF方法：

- **PPO**、**GRPO** 被大规模验证的经典RL算法
- N种前沿RL算法（不定期以Exp性质更新）

数据格式与 SFT 一致，但 assistant 字段不需要真实内容，因为训练过程中完全由 Π 策略模型实时采样生成。因此形如：

```
{
    "conversations": [
        {"role": "user", "content": "请解释一下什么是光合作用？"},
        {"role": "assistant", "content": "无"}
    ]
}
```

RLAIF的训练过程中，模型会基于user的问题生成1或多个候选回答，然后由奖励函数/模型对回答打分， 分数高的回答会被鼓励（增加 Π 策略概率），分数低的回答会被抑制（降低 Π 策略概率）。这个"打分->调整"的循环就是强化学习的核心。

**1. 奖励机制的多样性**

RLAIF中的"奖励信号"来源可以非常灵活：

- **Model-based奖励**：可使用专门的Reward Model（如InternLM2-Reward），也可使用通用LLM+提示词进行打分（如Qwen3-as-a-Judge）。奖励模型规模和架构均可自由选择。
    
- **Rule-based奖励**：可以基于规则函数构造奖励信号，例如：
    
    - 数学题答案正确性验证（Ground Truth对比）
    - SQL执行成功率与结果准确性
    - 代码解释器运行结果（pass@k）
    - 工具调用返回状态（API成功/失败）
    - 格式合规性检查（JSON/XML解析）
    - 推理链完整性评估（CoT步骤数）
- **Environment-based奖励**：在Agent场景中，环境反馈本身即为天然奖励（如游戏得分、Research完整度、任务完成度）。
    

任何能够量化"回答质量"的机制都可作为RL的奖励来源。DeepSeek R1就是典型案例：使用规则函数验证数学答案正确性作为奖励，无需额外的Reward Model。

**2. MiniMind限制：奖励稀疏问题**

RLAIF训练既可以针对推理模型也可以针对非推理模型，区别仅在于格式。

然而对于 MiniMind 这种 0.1B 参数量、能力较弱的模型，在通用任务（如 R1 风格的数学数据集）上会遇到严重的奖励稀疏（Reward Sparsity）问题：

- **现象**：模型生成的候选回答几乎全部错误，导致所有奖励分数 r(x,y)≈0
- **后果**：优势函数 A(x,y)=r(x,y)−b(x)≈0，策略梯度信号消失，无法有效更新参数 θ

如同让小学生做高考数学题，无论尝试多少次都得零分，无法通过分数差异学习改进策略。这属于 RL 算法在奖励稀疏场景下的根本限制。

为缓解此问题，MiniMind的实现选择了**model-based的连续性奖励信号**：

- Reward Model输出连续分数（如-2.5到+3.0），而非二元的0/1
- 即使回答质量都差，也仍能区分“更差”(-3.0)和“没那么差”(-2.8)的细微差异。所以这种**稠密且连续**的奖励信号能够为优势函数 A(x,y) 提供非零梯度，使得策略网络得以渐进式优化
- 也可以混合多种奖励源: rtotal=α⋅rmodel+β⋅rrule (例如既可以检测 thinking 标签格式奖励，又可以综合回答本身质量的 reward 分数)
- MiniMind 实践中避免直接使用 rule-based 二元奖励 + 超纲难度数据（如 MATH500），易导致奖励全零；
- 监控训练时观察奖励分数的方差 Var(r)，若持续接近0则需调整数据或奖励机制

**对于生产级大模型的Agentic RL场景**：

在真实Agent系统（代码生成、工具调用、检索-规划-执行的多轮链路）中，奖励是“延迟整轮结算”的不同范式：

- LLM需要逐token生成工具调用指令（tool_call），经历解析（tool_parse）、工具执行（tool_exec），再把结果拼接回上下文继续下一步；循环往复直到完成。
- 一次完整的任务链路包含多次调用+思考，直到终止条件满足时计算一次总reward（如任务是否完成、测试是否通过、目标是否命中）。

因此，Agentic RL更接近稀疏/延迟奖励设定：梯度回传在“整轮结束后”才发生，和非Agentic RL任务在对话单轮上“即时评分即时更新”有很大不同。 这也解释了Agent任务上更偏向环境反馈（environment-based reward），而非凭Reward Model进行静态打分。

- **环境交互反馈**：最终以执行结果为准（代码是否跑通、API是否返回成功、子目标是否完成）；
- **Model-based奖励局限**：对长链路、可执行语义的全貌捕捉有限，且大概率和真实环境反馈不一致（reward hacking）。

---

## 二、主流后训练 RL 算法演进：PPO、GRPO、CISPO 与统一对比

### PPO（Proximal Policy Optimization）与 DPO 对比及双网络收敛特征

> **来源**：[[B · MiniMind 大语言模型]] · 7.1 PPO（已略去启动脚本）

PPO 是 2017 年 OpenAI 提出的非常经典的强化学习算法，也是 LLM RL 领域最常见的基线方法之一。

**PPO损失**： LPPO=−E[min(rt⋅At,clip(rt,1−ε,1+ε)⋅At)]+β⋅E[KL]

其中：

- **策略项**: f(rt)=min(rt,clip(rt,1−ε,1+ε)) (裁剪概率比防止更新过激)
- **优势项**: At 通常由Critic网络估计，也可以使用GAE进行计算
- **正则项**: h(KLt)=β⋅E[KL] (全局KL散度约束)

对比DPO而言，

- DPO (Off-Policy)：训练数据是静态偏好对（chosen vs rejected），可以反复使用同一批数据训练多个 epoch，像传统监督学习一样。数据效率高、成本低，且无需 Reward Model。
- PPO (On-Policy)：必须用当前策略实时采样新数据，旧策略数据只能有限复用，否则就会出现 distribution shift。虽然 importance sampling 和 clip 允许轻微偏移，但本质上仍要求数据来自较新的策略。数据效率更低，但更适合探索式学习。

简单来说：

- 前者按离线预定的「好/坏标准」学习；
- 后者则基于最新 policy 在线采样并实时纠偏。

MiniMind 的 PPO 实现包含 Actor（生成回答）、Critic（评估回答价值）以及完整的 GAE（Generalized Advantage Estimation）优势函数计算。

> 训练后的模型权重文件默认每隔`save_interval步`保存为: `ppo_actor_*.pth`（*为模型具体dimension）

[![ppo_loss](https://github.com/jingyaogong/minimind/raw/master/images/ppo_loss.jpg)](https://github.com/jingyaogong/minimind/blob/master/images/ppo_loss.jpg)

> MiniMind 在 PPO 训练阶段的优化走势

从训练曲线可以看出，PPO存在**reward提升缓慢**的问题。私以为这主要源于**PPO双网络联合优化**方法：Critic需要逐步收敛以准确估计价值函数，而Actor的策略更新依赖Critic提供的优势估计，两者相互依赖形成复杂的优化过程。训练初期Critic估计不准会影响Actor梯度方向，导致整体收敛缓慢。此外，PPO 需要同时维护两个网络，在当前实现下显存占用约为单网络方法的 1.5–2 倍。

---

### GRPO（Group Relative Policy Optimization）分组相对优势与退化组分析

> **来源**：[[B · MiniMind 大语言模型]] · 7.2 GRPO（已略去启动脚本）

2025 年初，随着 DeepSeek-R1 火爆出圈，来自 DeepSeekMath 论文的 GRPO 也迅速进入主流视野，一度成为最受关注的 RL 算法之一。不过 AI 领域向来迭代极快。时至今日，GRPO 更多已经演变成各类 XXPO 变体（如 DAPO、GSPO、CISPO 等）的共同基线。一句话概括它的核心创新，就是“分组相对价值估计”。

**GRPO损失**：

LGRPO=−E[min(rt⋅At,clip(rt,1−ε,1+ε)⋅At)−β⋅KLt]

其中：

- **策略项**: f(rt,At)=min(rt⋅At,clip(rt,1−ε,1+ε)⋅At) (对概率比和优势项一起做裁剪，防止更新过激)
- **优势项**: g(Ai,j)=Ri,j−μiσi+ϵ (组内归一化，消除Critic网络)
- **正则项**: h(KLt)=β⋅KLt (token级KL散度约束)

对于同一个问题，模型生成 N 个回答并计算各自奖励，再用组内平均奖励作为 baseline。高于 baseline 的回答被鼓励，低于 baseline 的回答被抑制，因此无需额外训练 critic 网络。

GRPO 更显著的问题是退化组（Degenerate Groups）：如果某个问题上 N 个回答的奖励几乎一样，那么这一组的学习信号就会接近 0。在 MiniMind 这种超小模型上，这个问题尤其明显，所以训练必须限制在合理的能力边界内。

**训练方式**：

> MiniMind 在 GRPO 训练阶段的优化走势

从训练曲线可以看出，GRPO的**reward呈现更加稳定的上升趋势**，达到4左右，说明GRPO本身能更好地利用RLAIF信号。相比PPO的双网络优化，GRPO单网络架构训练更稳定且收敛上限更高。

需要说明的是，Policy Loss 并不是监督学习里那种“越低越好”的 loss：它是按一阶导等于策略梯度构造的代理目标（TRPO like），并且每一轮都会做组内优势归一化，因此它的绝对值主要取决于当前策略与采样分布的偏离程度，“整体下降平稳”并不等于模型在变好。判断 GRPO 是否收敛，应该看 reward 和实际生成质量。

---

### CISPO（Clipped Importance Sampling Policy Optimization）与 RL 统一框架总结表

> **来源**：[[B · MiniMind 大语言模型]] · 7.3 CISPO 与 RL 小结

##### 7.3 [Clipped Importance Sampling Policy Optimization](https://huggingface.co/papers/2506.13585)

我自己在众多眼花缭乱的XXPO里反而对它印象很深，CISPO没有重新发明一整套复杂框架，而是抓住了 PPO/GRPO 里一个长期让人别扭的问题——ratio 被 clip 之后，梯度流直接就被硬截断了。 CISPO 的关注点并不是重新设计 group baseline，而是用非常小的 loss 改动，更直接地修正这个问题。

**CISPO损失**：

LCISPO=−E[min(rt,εhigh)⋅At⋅log⁡πθ(at|s)−β⋅KLt]

其中：

- **策略项**: f(rt)=min(rt,εhigh)⋅log⁡πθ(at|s) (ratio 只作为裁剪后的权重)
- **优势项**: g(Ai,j)=Ri,j−μiσi+ϵ (可直接沿用 GRPO 的组内相对优势)
- **正则项**: h(KLt)=β⋅KLt (token级KL散度约束)

CISPO在GRPO基础上，把原本容易被clip成常数的策略项改写成“裁剪权重 × log 概率”的形式。这样ratio即使被截断，也不会把梯度路径一起截断。因此可以直接把CISPO视作GRPO的loss变体来实现，而不是单独维护一套独立脚本。这里不再单列实验。只需在 `train_grpo.py` 把 `loss_type` 配置为 `cispo`，其余训练流程仍沿用 GRPO 的分组采样、奖励计算与优势构造逻辑即可。

#### 🖊️ RL小结

我们收束回“**统一框架**”：不同 PO 算法本质上只是对三个核心组件的不同实例化，见下表。

|算法|策略项 f(rt)|优势项 g(At)|正则项 h(KLt)|训练模型数|
|---|---|---|---|---|
|**DPO**|log⁡rw−log⁡rl|无显式优势项|隐含在 β 中|1 (前向参与 2)|
|**PPO**|min(rt⋅At,clip(rt,1−ε,1+ε)⋅At)|At（通常由 Critic 估计，也可以使用 GAE）|β⋅E[KL]|2|
|**GRPO**|min(rt⋅At,clip(rt,1−ε,1+ε)⋅At)|Ai,j=Ri,j−μiσi+ϵ|β⋅KLt|1|
|**CISPO**|clip(r,0,εhigh)⋅At⋅log⁡πθ|R−μσ|β⋅KLt|1|

**说白了，这些 RL 算法不是割裂独立的，而是在统一优化视角下，对同一目标函数进行不同设计权衡后形成的自然变体，呈现为一种优美自洽的统一。**

## 三、Agentic RL：多轮工具调用轨迹优化与训推分离

### 多轮 Tool-Use Rollout、延迟联合奖励与训推分离架构

> **来源**：[[B · MiniMind 大语言模型]] · 7.4 Agentic RL（已略去训练与评估 CLI 命令）

“Agentic”的概念其实很大，所以这里说的 Agentic 只能是一个相对狭义的版本：它更聚焦于让 MiniMind 这样的~百M小模型在有限工具集上学会基础的调用、观察与再规划能力，而不是去覆盖完整 Agent 系统里更大范围的状态管理、长期记忆与复杂工作流编排。

`2026-03` 起，仓库新增 `train_agent`，开始支持一种更贴近真实交互流程的多轮 Tool-Use RL。这是我自己很喜欢的一个训练脚本：它把 RLVR / RLAIF 风格的数据组织方式与 online RL 的 rollout 过程揉在了一起，中间来回调过很多版，也踩过收敛失败、奖励 hack、多轮上下文错位之类的 bug，最后仍然保持了 MiniMind 一贯的简洁性和可读性。

此部分的数据为 `agent_rl.jsonl` / `agent_rl_math.jsonl`。它们相比普通对话数据多了 `gt` 作为最终校验目标；若把一条样本记作 (x,T,gt)，那么训练时优化的对象就不再是单轮回答 y，而是一条多轮轨迹 τ：

τ=(a1,o1,a2,o2,…,aT),at∼πθ(⋅∣st,T)

其中 `chat_template` 统一组织 `tools / tool_calls / tool` 消息；若某一步生成了 `tool_call`，就执行工具并把 observation 拼回上下文，再继续 rollout。

主线流程可以压缩成：

rollout batch→calculate rewards→policy update

reward 也是对整条轨迹联合打分：

R(τ)=Ranswer+Rtool+Rformat+Rrm−Runfinished

这里同时考虑工具调用合法性、`gt` 命中、格式闭合、未完成惩罚与 Reward Model 分数。和普通 PPO / GRPO 相比，这里是多轮 rollout、延迟 reward。

这里顺带提一下 `rollout_engine`。所谓“训推分离”，就是把 **参数更新** 和 **轨迹展开** 拆开：训练侧负责优化 policy，rollout 侧负责高吞吐采样，对上统一表现为“给我 prompt，我返回 rollout 结果；训练完以后，再把新权重同步回来”。因此训练脚本并不需要关心底层到底是本地 `generate` 还是远端 `inference` 引擎。需要说明的是，当前实现仍是**同步**模式（采样完一批再更新），还不是纯 rollout buffer 的异步训练。

[![rl-structure](https://github.com/jingyaogong/minimind/raw/master/images/rl-structure.jpg)](https://github.com/jingyaogong/minimind/blob/master/images/rl-structure.jpg)

> MiniMind 中训练侧、轨迹侧与 rollout 侧解耦的 RL 结构示意图

如果类比到更大规模系统里，它其实已经具备 openrlhf/verl/slime 等大规模RL框架的味道：

- 左边是训练侧，负责 policy 更新
- 右边是 rollout / inference 侧，负责吞吐采样
- 中间通过轨迹与权重同步完成衔接
- 工具执行与环境反馈本身不直接进入 loss，但会直接影响整条轨迹的 reward 质量

所以我自己会把这套实现视为 MiniMind 里一个很有意思的过渡版本：虽然还远不是工业级 Agent 训练框架，但已经把 **模板组织、工具执行、多轮 rollout、延迟奖励、训推分离** 这些关键元素真正实现了最小串联（也许目前没有比它更简洁的了）。

---

## 资料

- [Agent Lightning · 智能体强化学习框架](<https://arxiv.org/abs/2508.03680>)
- [DeepSeekMath · GRPO 与强化学习](<https://arxiv.org/abs/2402.03300>)
- [[F · 监督微调与参数高效训练|监督微调与参数高效训练]]
- [Agent Lightning v1.0 开源：面向真实Agent Harness的轻量级强化学习框架](<https://zhuanlan.zhihu.com/p/2074220666811949400>)　·　知乎　·　微软亚洲研究院　·　2026-08-22 ^cn2612-z27
- [[B · MiniMind 大语言模型#Ⅳ 强化学习（可选）|MiniMind · 后训练强化学习与 Agentic RL 原文]]
