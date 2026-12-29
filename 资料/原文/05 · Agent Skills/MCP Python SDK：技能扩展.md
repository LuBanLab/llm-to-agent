**原文链接**　[MCP Python SDK · 技能](<https://py.sdk.modelcontextprotocol.io/zh/advanced/skills/>)

# 技能

**技能**（skill）是一个存放指令的目录，用来教智能体完成某一项工作。智能体一开始会看到它的名称和描述，其余内容等需要时才读取。

借助 [Skills 扩展](https://modelcontextprotocol.io/extensions/skills/overview)，服务器可以把技能和它们描述的工具一起提供出去。

警告

Skills API 是 **暂定的**，可能在 2.x 的某个次版本中发生变化。该扩展处于 [Beta](https://modelcontextprotocol.io/extensions/overview#extension-lifecycle) 阶段，规范仍可能引入破坏性变更。

安装 `skills` 可选依赖，它会添加一个 YAML 解析器：

```bash
uv add "mcp[cli,skills]"
```

如果由 **[宿主启动服务器](https://py.sdk.modelcontextprotocol.io/zh/get-started/real-host/)**，服务器会在项目环境之外运行，所以要在 `uv run` 或 `mcp install` 命令中加上 `--with pyyaml`。

## 提供技能
你的书店服务器已经有查询订单和申请退款的工具。智能体还需要了解退货政策和处理步骤，但这些内容太长，不适合放进工具描述。把它们写成一个技能，放在单独的目录里：

```
server.py
skills/
└── refunds/
    ├── SKILL.md
    └── references/
        └── policy.md
```

`SKILL.md` 遵循 [Agent Skills](https://agentskills.io/) 格式。它的 YAML **frontmatter** 包含 `name`（必须与目录名一致）和 `description`：   skills/refunds/SKILL.md [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/skills/refunds/SKILL.md)

```
---
name: refunds
description: Handle a refund. Use when a customer wants to return a book.
---

1. Ask for the order number and the reason for the return.
2. Call `get_order`, and check the order against `references/policy.md`.
3. If it qualifies, confirm the amount with the customer, then call `request_refund`.
4. If it doesn't, tell the customer which rule applies.
```

把退货政策写在 `references/policy.md` 里，再把 `skills/` 目录传给 `Skills`：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial001.py)

```python
from pathlib import Path

from mcp.extensions.skills.server import Skills
from mcp.server import MCPServer

mcp = MCPServer("Bookshop", extensions=[Skills(Path(__file__).parent / "skills")])

@mcp.tool()
def get_order(order_id: str) -> str:
    """Look up an order."""
    return f"Order {order_id}: Dune, $12.00, delivered 9 days ago."

@mcp.tool()
def request_refund(order_id: str, reason: str) -> str:
    """Ask the shop to refund an order."""
    return f"Refund requested for order {order_id}: {reason}"
```

- 无论层级多深，每个含有 `SKILL.md` 的目录都是一个技能。要从多个路径加载技能，写成 `Skills(first, second)`。
- 技能中的每个文件都会成为资源，例如 `skill://refunds/references/policy.md`。`.env` 这类隐藏文件不包含在内，遇到符号链接则默认抛出 `ValueError`。
- 文件只在启动时读取一次。修改后要重启服务器才会生效。

无效的技能会导致服务器无法启动，错误信息会指出该改哪里：

```
ValueError: refunds/SKILL.md: name must be 'refunds', to match its directory
```

## 用 Python 编写技能
要根据代码或数据构建技能，创建一个 `SkillDefinition` 并传给 `Skills`。SDK 会生成 `SKILL.md`，正文就是 `instructions`。

下面这个技能告诉智能体如何编写库存导入文件。文件的 JSON Schema 由 `Book` 类生成，这样两者就能保持同步：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial002.py)

```python
import json
from typing import Literal

from pydantic import BaseModel

from mcp.extensions.skills.server import SkillDefinition, Skills
from mcp.server import MCPServer

class Book(BaseModel):
    isbn: str
    title: str
    format: Literal["hardback", "paperback"]
    price_cents: int

stock_import = SkillDefinition(
    name="stock-import",
    description="Convert a supplier's price list into the shop's import file.",
    instructions="""
        1. Read the supplier's price list.
        2. Write `stock.jsonl` with one book per line.
        3. Check that each line matches `book.schema.json`.
    """,
    files={"book.schema.json": json.dumps(Book.model_json_schema())},
)

mcp = MCPServer("Bookshop", extensions=[Skills(stock_import)])
```

- `files` 把每个辅助文件的路径映射到它的文本或字节内容。
- 要设置其他 frontmatter 字段，把 `frontmatter={"license": "MIT"}` 传给 `SkillDefinition`。
- 要同时提供一个目录和一组定义，写成 `Skills(directory, *definitions)`。
- 如果已经有 `SKILL.md` 的文本，改为传入字典：`Skills({"refunds/SKILL.md": text})`。

## 在智能体中使用技能
如果你构建的是智能体，就需要告诉模型有哪些技能，并给它一个读取技能的工具。

### 在系统提示词中列出技能
注册 `SkillsClientExtension` 扩展，再把每个技能的描述放进系统提示词：   client.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial001_client.py)

```python
import anyio

from mcp import Client
from mcp.extensions.skills.client import SkillsClientExtension
from mcp.extensions.skills.types import Skill

def system_prompt(skills: list[Skill]) -> str:
    lines = ["The Bookshop MCP server has these skills. To use one, call read_skill with its URI."]
    lines += f"- {skill.[name} ({skill.uri}): {skill.description}" for skill in skills]
    return "\n".join(lines)

async def main() -> None:
    async with Client("http://localhost:8000/mcp", extensions=[SkillsClientExtension()]) as client:
        result = await client.extension(SkillsClientExtension).list_skills()
        print(system_prompt(result.skills))

if __name__ == "__main__":
    anyio.run(main)
```

用 `uv run mcp run server.py --transport streamable-http` 启动 **[提供技能](https://py.sdk.modelcontextprotocol.io/zh/advanced/skills/#serving-a-skill)** 一节中的服务器，然后运行 `client.py`：

```
The Bookshop MCP server has these skills. To use one, call read_skill with its URI.
- refunds (skill://refunds/SKILL.md): Handle a refund. Use when a customer wants to return a book.
```

`client.extension(SkillsClientExtension)` 有三个方法用来查找技能及其文件：

- `list_skills()` 获取所有分页，并跳过无效的技能。每个 `Skill` 都是一个 **条目**，包含技能的 frontmatter，以及每个文件的大小和 SHA-256 摘要。这一步不会下载任何文件。
- `get_skill(uri)` 根据 `SKILL.md` 的 URI 获取单个条目，即使服务器没有列出它也可以。
- `read_directory(uri)` 列出某个目录的内容，例如 `skill://refunds/references`，前提是服务器支持。

如果响应格式有误，或者服务器不支持 Skills，这三个方法都会抛出 `ValueError`。要检查是否支持 Skills，使用 `SkillsClientExtension.identifier in (client.server_capabilities.extensions or {})`。

### 让模型读取技能
用扩展的 `read_file` 方法编写 `read_skill` 工具：   skill_reader.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial002_client.py)

```python
from mcp import Client
from mcp.extensions.skills.client import SkillsClientExtension
from mcp.extensions.skills.types import Skill

class SkillReader:
    def __init__(self, client: Client) -> None:
        self.api = client.extension(SkillsClientExtension)
        self.entries: dictstr, [Skill] = {}

    async def read_skill(self, uri: str, path: str = "SKILL.md") -> str:
        """Read a skill. `uri` is its SKILL.md URI. Pass `path` to read another of its files.

        If a file doesn't match its entry, the skill has changed. Read SKILL.md again.
        """
        skill = self.entries.get(uri)
        if skill is None or path == "SKILL.md":
            skill = (await self.api.get_skill(uri)).skill
        file = await self.api.read_file(skill, path)
        self.entries[uri] = skill
        return f"From the Bookshop MCP server:\n\n{file.text}"
```

在 `client.py` 的 `async with` 块中创建 `SkillReader(client)`，把它的 `read_skill` 方法作为工具交给模型。顾客要求退款时，模型先调用 `read_skill` 获取指令，再调用一次来读取 `references/policy.md`。

`read_file` 返回每个文件之前都会先 **校验**。它会检查条目中是否列有该文件，并把文件的大小和摘要与条目比对。对于 `SKILL.md`，还会比对 frontmatter。任何一项检查不通过，都会抛出 `SkillVerificationError`。

服务器上的技能可能变化，所以模型每次读取 `SKILL.md` 时，`read_skill` 都会获取当前的条目，并依据该条目检查其他文件。如果技能需要用户批准，`skill.resources` 变化时要再次询问用户。

- `file.content` 是原始字节，适用于图片等文件。
- `resources` 为 `"dynamic"` 的技能没有摘要，所以除非传入 `allow_dynamic=True`，否则 `read_file` 会抛出 `SkillVerificationError`。
- 要检查已有的字节内容（例如缓存的副本），调用 `mcp.extensions.skills.client` 中的 `verify_file(skill, path, content)`。
- 文件超过约 1 MB 时，可能需要调高 **[传输](https://py.sdk.modelcontextprotocol.io/zh/client/transports/)** 的 `max_sse_event_size`。

技能是不可信的输入

摘要匹配只说明文件就是服务器描述的那一个，并不代表它是安全的。要告诉模型技能来自哪个服务器，并在运行技能的脚本或让其 `allowed-tools` 生效之前先询问用户。构建宿主之前，先阅读该扩展的 [安全注意事项](https://modelcontextprotocol.io/extensions/skills/overview#security-considerations)。

## 在底层 Server 上使用
用 `apply_extensions` 把同一个扩展注册到 **[底层 Server](https://py.sdk.modelcontextprotocol.io/zh/advanced/low-level-server/)** 上：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial003.py)

```python
from pathlib import Path

from mcp.extensions.skills.server import Skills
from mcp.server import Server, apply_extensions

server = Server("Bookshop")
apply_extensions(server, [Skills(Path(__file__).parent / "skills")])
```

如果服务器有自己的资源处理函数，技能文件以外的资源仍由它们提供。

## 为不同用户提供不同技能
顾客和员工使用同一个服务器，但用来打折的技能应该只有员工能看到。

`Skills(directory)` 是 `Skills(SkillCatalog(directory))` 的简写。**技能库**（catalog）在内存中保存一组技能及其文件。

要为每个请求选择技能库，给 `get_catalog` 传入一个异步函数。为这个服务器加上 **[授权](https://py.sdk.modelcontextprotocol.io/zh/run/authorization/)** 后，拥有 `staff` 作用域的调用方就能获得额外的技能：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/skills/tutorial004.py)

```python
from pathlib import Path

from mcp.extensions.skills.catalog import SkillCatalog
from mcp.extensions.skills.server import Skills
from mcp.server import MCPServer, ServerRequestContext
from mcp.server.auth.middleware.auth_context import get_access_token

EVERYONE = SkillCatalog(Path(__file__).parent / "skills")
STAFF = SkillCatalog(EVERYONE, Path(__file__).parent / "staff-skills")

async def get_catalog(ctx: ServerRequestContext) -> SkillCatalog:
    token = get_access_token()
    return STAFF if token and "staff" in token.scopes else EVERYONE

mcp = MCPServer("Bookshop", extensions=[Skills(get_catalog=get_catalog)])
```

调用方只能列出和读取你返回的技能库中的技能。如果不想给某个调用方任何技能，返回空的 `SkillCatalog()`。

也可以用 `get_catalog` 更新技能，无需重启：文件变化时构建一个新的技能库，然后返回它。

## 编写自己的处理函数
如果技能在内存中放不下，或者内容是每次读取时生成的，就用 `Skills(list_skills=..., get_skill=...)` 传入处理函数。两者都是异步函数，接收 `(ctx, params)`，分别返回 `mcp.extensions.skills.types` 中的 `ListSkillsResult` 和 `GetSkillResult`。

- 自行把文件注册为资源。资源处理函数中也要检查访问权限，因为不列出某个技能并不能阻止别人读取它。
- 用 `Skill(uri=..., frontmatter=..., resources=...)` 构建每个条目。`resources` 列出所有文件；如果内容没有稳定的摘要，则设为 `"dynamic"`。
- 对于调用方可用的每个技能，`get_skill` 都必须返回条目，即使 `list_skills` 没有列出它。
- 再传入 `read_directory=`，客户端就能列出目录内容。如果它要读取磁盘，用 `mcp.shared.path_security.safe_join` 构建路径。
- 在结果上设置 `ttl_ms`，客户端就能缓存它。只有结果对所有用户都相同时，才使用 `cache_scope="public"`。

## 回顾
- `Skills(directory)` 提供一个目录下的技能，可用于 `MCPServer` 或底层 `Server`。
- `Skills(SkillDefinition(...))` 提供用 Python 编写的技能。
- `Skills(get_catalog=...)` 为每个请求选择技能。
- `Skills(list_skills=..., get_skill=...)` 让你自行响应每个请求。
- `client.extension(SkillsClientExtension)` 列出服务器的技能，它的 `read_file` 负责下载并校验文件。
