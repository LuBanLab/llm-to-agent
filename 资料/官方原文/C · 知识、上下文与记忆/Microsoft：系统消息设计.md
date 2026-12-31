**原文链接**　[Microsoft · 系统消息设计](<https://learn.microsoft.com/zh-cn/azure/foundry/openai/concepts/advanced-prompt-engineering>)

# Azure OpenAI 的系统消息设计 - Microsoft Foundry

系统消息可帮助你引导 Azure OpenAI 聊天模型，以处理所需的行为、音调和输出格式。 本文介绍什么是系统消息、它们如何影响响应，以及如何为一致性和安全设计它们。

## 本文介绍的内容

本文重点介绍基于聊天的体验的**系统消息**（有时称为*系统提示*或*元提示*）。

如果你希望获得更广泛的提示指南（少样本示例、排序和令牌效率），请参阅[提示工程技术](https://learn.microsoft.com/zh-cn/azure/foundry/openai/concepts/prompt-engineering)。

## 先决条件

要使用系统消息，您需要访问一个部署了聊天完成模型的 Azure OpenAI 资源。 有关设置说明，请参阅 [创建并部署 Azure OpenAI 资源](https://learn.microsoft.com/zh-cn/azure/foundry-classic/openai/how-to/create-resource)。

## 什么是系统消息？

系统消息是向模型提供的一组说明和上下文，用于指导其响应。 通常您使用它来：

- 定义助理的角色和边界。
- 设置音调和沟通风格。
- 指定输出格式（例如 JSON）。
- 为方案添加安全和质量约束。

系统消息可以是一个简短句子：

```
You are a helpful AI assistant.
```

或者，它可以是具有结构化规则和格式要求的多行。

重要

系统消息会影响模型，但不能保证符合性。 你仍然需要测试和迭代，并且应该结合其他缓解措施对系统消息进行分层处理（例如，筛选和评估）。

## 系统消息的工作原理

在基于聊天的 API 中，可以发送一组消息，其中包括 **系统**、 **用户**和 **助理**等角色。 系统消息通常首先出现，并充当会话的最高级别的指令集。

![展示系统消息和用户提示如何影响模型响应的图示，其中安全堆栈应用了护栏。](https://learn.microsoft.com/zh-cn/azure/foundry/openai/media/concepts/system-message-flow.svg)

系统消息在以下情况下最有效：

- 确保说明不含糊。
- 避免冲突规则。
- 明确“回退行为”（助手缺少信息或请求超出范围时执行的操作）。

## 关键概念

### 角色和范围

定义助理的角色以及其允许和不允许的操作范围。 范围语句对于领域专用助手尤其重要。

### 输出协定

如果应用需要结构化输出，请指定输出协定（例如，具有固定键的 JSON）。 保持合同较小且稳定。

### 安全约束

添加可降低方案风险行为的约束，例如拒绝不允许的请求或避免敏感信息泄露。

有关专为安全设计的指南和模板，请参阅 [安全系统消息](https://learn.microsoft.com/zh-cn/azure/foundry/openai/concepts/system-message) 和安全 [系统消息模板](https://learn.microsoft.com/zh-cn/azure/foundry/openai/concepts/safety-system-message-templates)。

## 系统消息示例

以下示例显示了系统消息和生成的模型响应。

| 系统消息 | 用户 | 助理 |
| --- | --- | --- |
| 你是一个 AI 助手，可帮助人们在韵律中查找信息和响应。 如果用户询问你不知道答案的问题，请这样说。 | 关于我 John Doe 你知道些什么？ | 亲爱的约翰， 我很抱歉地说：但我今天没有关于你的信息。我只是一个拥有知识的人工智能。但是，如果没有你的输入，我无法解释。因此，请告诉我更多关于你寻求的内容，我会尽我最大的努力给你一个独特的答案。 |

下面是可以调整的几个示例。

### 示例：带有回退功能的技术支持助手

```
You are a technical support assistant for an internal product.
If you don't have enough information to answer, ask a clarifying question.
If you still can't answer, say you don't know.
```

### 示例：结构化实体提取

```
You extract entities from user text.
Return only JSON, using this schema:
{
   "name": "",
   "company": "",
   "phone_number": ""
}
```

## 设计清单

使用此清单设计更易于维护和评估的系统消息。

### 1.从助理的工作开始

为典型请求声明角色和预期结果。

### 2. 定义边界

请列出在您的情况下，助手必须避免的主题、操作和内容类型。

### 3.指定输出格式

如果需要特定格式，请明确指定并使其保持一致。

### 4.添加“不确定时”策略

告知模型在以下情况下要执行的操作：

- 用户的请求不明确。
- 请求超出范围。
- 模型缺少信息。

### 5. 测试、度量和迭代

系统消息可以过度适应特定示例，或者在边缘情况下失败。 使用现实和对抗性提示进行测试，并根据结果迭代。

如果要将提示作为评估工作流的一部分进行优化，还可以在 [提示工程技术](https://learn.microsoft.com/zh-cn/azure/foundry/openai/concepts/prompt-engineering)中使用更广泛的指导。

## 常见陷阱

- **相互冲突的说明**：例如，“简短”和“全面”且没有优先顺序。
- **系统消息过长**：较长的消息会占用上下文窗口，减少用户内容的空间余地。
- **隐藏的要求**：如果输出格式重要，请显式声明它。

## 限制

- 系统消息不保证模型遵循每个规则。
- 响应可能因模型和版本而异。
- 当用户内容与系统指令冲突时（尤其是在长时间对话中）时，行为可能会改变。
