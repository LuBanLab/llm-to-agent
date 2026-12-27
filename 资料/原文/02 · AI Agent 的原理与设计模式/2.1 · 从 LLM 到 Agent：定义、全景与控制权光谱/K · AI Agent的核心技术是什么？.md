**原文链接**　[AI Agent的核心技术是什么？](<https://www.zhihu.com/question/1906023807417811104/answer/2050850428087170579?share_code=s9XBHfVUmVtr&utm_psn=2051397915340550608>)

> 知乎作者：程墨Morgan

**Agent的核心技术是如何体面地应对失败**。

其实Agent本身的技术含量真不高，所有Agent的架构抽象出来都是长得下面这样：

![](https://pic1.zhimg.com/v2-9e234d53704f98ca6c89a3d8fcbf57a6_r.jpg?source=2c26e567)

一个Loop，备好提示词框架，接入Tools（包括MCP），管理好记忆存储，然后把智能的事尽量交给LLM去处理。

我自己写过一个Coding Agent，几千多行就囊括上面的功能了，但是肯定没法和Claude Code和Codex这样的Agent比。

那么Claude Code和Codex这种级别的Agent高级在哪里呢？或者说，他们的核心技术在哪里呢？

我看了Claude Code泄露出来的代码，体会就是——**高级的Agent的核心就是如何体面地应对Fail**。

简单Demo级的Agent只处理最顺风顺水的情况，然而高级的Agent需要处理所有一场情况，就拿最简单的Context Window满了会让LLM犯傻这种fail场景来说，Claude Code就有多种层面的应对方法。

- Snip Compact，最轻量的方法，直接从Context里删掉一些老消息。
- Micro Compact，压缩Tool的返回结果，而不是傻傻所有内容都放在Context里。
- Auto Compact，当Context达到一个阈值，通过一个API call把整个对话历史都总结压缩。
- Reactive Compact，上面3层防护都失效，API返回413 `prompt_too_long` 错误的时候，就启动这种应急压缩机制。

你看，这一层层的机制，都是设计出来对付Fail的，LLM可不能主动做这些，需要Agent的Code逻辑来实现。

当Compact连续多次失效之后，Claude Code要知道认输，别傻呵呵继续消耗Tokens了，把错误抛给用户，让用户去解决。

光是一个Context Compact，就是一个很复杂的过程，下图来自于github项目OpenedClaude^([[1]](#ref_1))。

![](https://picx.zhimg.com/v2-99a2bcfc1ffd8e4e77128be564333f78_r.jpg?source=2c26e567)

Context Compact决策流程

上面说的Context Compact只是冰山一角，Claude Code源代码中充斥着处理各种异常失败情况的代码，占了代码大多数。

所有这些技术，肯定不是Claude Code开发第一天就想到的，而是在后面长时间的演化过程中，见招拆招，一点一点补充上去的。

如果你从头开始做一个Agent，过了Demo阶段真要处理实际问题，一样要走同样的路，一样要打补丁应对各种异常失败情况，让Agent优雅体面地应对失败。

其实Agent就是软件，和Windows、Linux、Office这些软件一样，说透了，**核心技术都不是什么技术原理，而是技术积累。**

技术原理说白了都没有什么神奇之处，技术积累才是不可替代的。

花了大量时间积累的应对各种case的积累，就是构成这个软件的核心技术。

## 参考

1. [^](#ref_1_0)<https://github.com/openedclaude/claude-reviews-claude/blob/main/architecture/11-compact-system.md>
