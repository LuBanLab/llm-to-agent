**原文链接**　[MCP Python SDK · 结构化输出](<https://py.sdk.modelcontextprotocol.io/zh/servers/structured-output/>)

# 结构化输出

返回普通 `str` 的工具会把结果产出两次：一次是 `content` 里的文本，一次是 `structured_content` 里的 `{"result": "..."}`。

本页讲的就是这第二个通道：它从哪里来、可能有哪些形态，以及 SDK 如何保证它货真价实。

一句话概括：**返回类型注解就是输出模式（output schema）**。你其实已经写好了。

## 输出模式
   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial001.py)

```python
from mcp.server import MCPServer

mcp = MCPServer("Weather")

READINGS = {"London": 17, "Cairo": 34, "Reykjavik": 4}

@mcp.tool()
def get_temperature(city: str) -> int:
    """Current temperature in a city, in whole degrees Celsius."""
    return READINGS[city]
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_temperature",
      "description": "Current temperature in a city, in whole degrees Celsius.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {"result": {"type": "integer"}},
        "required": ["result"],
        "type": "object"
      }
    }
  ]
}
```

重要的是签名那一行：`-> int`。

有了它，SDK 在 `tools/list` 时发出的工具除了根据参数构建的输入模式（详见 **[工具](https://py.sdk.modelcontextprotocol.io/zh/servers/tools/)**），还会带上一个 `output_schema`：

```json
{
  "properties": {
    "result": {"type": "integer"}
  },
  "required": ["result"],
  "type": "object"
}
```

单独一个 `int` 不是 JSON 对象，所以 SDK 把它**包装**进 `{"result": ...}`。调用这个工具，两个通道都有内容：

```
result.content             # [TextContent(text="17")]
result.structured_content  # {"result": 17}
```

所有标量都是同样的包装：`str`、`int`、`float`、`bool`、`bytes`、`None`。

`bytes` 值以文本而不是 base64 的形式发送，所以必须是有效的 UTF-8，否则调用会失败。如果是二进制数据，改为返回 `Image`、`Audio` 或 `EmbeddedResource`（参见 **[图像、音频与图标](https://py.sdk.modelcontextprotocol.io/zh/servers/media/)**）。

## 两个通道
为什么同一个值要发两次？

- `content` 是给**模型**看的。语言模型读的是文本；整个结果里它只看得到这一部分。
- `structured_content` 是给模型所在的**应用程序**用的：代码想要的是 `17`，而不是一句含有“17”的话。
- `output_schema` 是二者之间的契约，早在工具被调用之前就已发布。

你只返回一个 Python 值，SDK 把这三样全部填好。

## 返回模型
用 Pydantic `BaseModel` 声明形状，并返回一个实例：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial002.py)

```python
from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer("Weather")

class WeatherData(BaseModel):
    temperature: float = Field(description="Degrees Celsius.")
    humidity: float = Field(description="Relative humidity, 0 to 1.")
    conditions: str

@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Current weather for a city."""
    return WeatherData(temperature=16.2, humidity=0.83, conditions="Overcast")
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_weather",
      "description": "Current weather for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {
          "temperature": {"description": "Degrees Celsius.", "type": "number"},
          "humidity": {
            "description": "Relative humidity, 0 to 1.",
            "type": "number"
          },
          "conditions": {"type": "string"}
        },
        "required": ["temperature", "humidity", "conditions"],
        "title": "WeatherData",
        "type": "object"
      }
    }
  ]
}
```

现在 `WeatherData` **就是**模式。没有包装，也没有 `result` 键：

```json
{
  "properties": {
    "temperature": {"description": "Degrees Celsius.", "type": "number"},
    "humidity": {"description": "Relative humidity, 0 to 1.", "type": "number"},
    "conditions": {"type": "string"}
  },
  "required": ["temperature", "humidity", "conditions"],
  "title": "WeatherData",
  "type": "object"
}
```

`structured_content` 就是这个对象，字段逐一对应：

```
result.structured_content  # {"temperature": 16.2, "humidity": 0.83, "conditions": "Overcast"}
```

语言模型也没有被落下。SDK 把同一个对象序列化为 JSON 文本，放进 `content`：

```json
{
  "temperature": 16.2,
  "humidity": 0.83,
  "conditions": "Overcast"
}
```

注意，`temperature` 和 `humidity` 上的 `Field(description=...)` 进入了模式。描述**输入**的那个 `Field`，同样描述了输出。

信息

如果用过 FastAPI 的 `response_model`，这一套你已经熟悉：把 Pydantic 模型声明为响应，序列化和文档都替你做好。唯一的不同是，在这里返回注解就是全部的声明。

## `TypedDict`
不是每种形状都值得专门写一个类。`TypedDict` 产出的模式完全一样：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial003.py)

```python
from typing import TypedDict

from mcp.server import MCPServer

mcp = MCPServer("Weather")

class WeatherData(TypedDict):
    temperature: float
    humidity: float
    conditions: str

@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Current weather for a city."""
    return WeatherData(temperature=16.2, humidity=0.83, conditions="Overcast")
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_weather",
      "description": "Current weather for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {
          "temperature": {"type": "number"},
          "humidity": {"type": "number"},
          "conditions": {"type": "string"}
        },
        "required": ["temperature", "humidity", "conditions"],
        "title": "WeatherData",
        "type": "object"
      }
    }
  ]
}
```

`TypedDict` 在运行时就是普通的 `dict`，所以构建并返回的也就是它。模式、校验和 `structured_content` 遵循与 `BaseModel` 版本相同的规则：加上类的 docstring 或 `Annotated[..., Field(description=...)]`，它们就成为描述；dict 里省略不写的 `NotRequired` 键也不会出现在 `structured_content` 中。

## dataclass
dataclass 也行，任何属性带类型提示的普通类同样可以。SDK 会在幕后根据注解构建出一个 Pydantic 模型。   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial004.py)

```python
from dataclasses import dataclass

from mcp.server import MCPServer

mcp = MCPServer("Weather")

@dataclass
class WeatherData:
    temperature: float
    humidity: float
    conditions: str

@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Current weather for a city."""
    return WeatherData(temperature=16.2, humidity=0.83, conditions="Overcast")
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_weather",
      "description": "Current weather for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {
          "temperature": {"type": "number"},
          "humidity": {"type": "number"},
          "conditions": {"type": "string"}
        },
        "required": ["temperature", "humidity", "conditions"],
        "title": "WeatherData",
        "type": "object"
      }
    }
  ]
}
```

三种写法，一个模式。代码库里本来用哪种，就用哪种。

## 列表
`list[...]` 也不是 JSON 对象，所以同样套上 `{"result": ...}` 包装，元素类型以 `$defs` 引用的形式放在里面：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial005.py)

```python
from pydantic import BaseModel

from mcp.server import MCPServer

mcp = MCPServer("Weather")

class WeatherData(BaseModel):
    temperature: float
    humidity: float
    conditions: str

@mcp.tool()
def get_forecast(city: str, days: int) -> list[WeatherData]:
    """Daily forecast for a city."""
    return [WeatherData(temperature=16.2 + day, humidity=0.83, conditions="Overcast") for day in range(days)]
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_forecast",
      "description": "Daily forecast for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}, "days": {"type": "integer"}},
        "required": ["city", "days"]
      },
      "outputSchema": {
        "$defs": {
          "WeatherData": {
            "properties": {
              "temperature": {"type": "number"},
              "humidity": {"type": "number"},
              "conditions": {"type": "string"}
            },
            "required": ["temperature", "humidity", "conditions"],
            "title": "WeatherData",
            "type": "object"
          }
        },
        "properties": {
          "result": {"items": {"$ref": "#/$defs/WeatherData"}, "type": "array"}
        },
        "required": ["result"],
        "type": "object"
      }
    }
  ]
}
```

```json
{
  "$defs": {
    "WeatherData": {
      "properties": {
        "temperature": {"type": "number"},
        "humidity": {"type": "number"},
        "conditions": {"type": "string"}
      },
      "required": ["temperature", "humidity", "conditions"],
      "title": "WeatherData",
      "type": "object"
    }
  },
  "properties": {
    "result": {"items": {"$ref": "#/$defs/WeatherData"}, "type": "array"}
  },
  "required": ["result"],
  "type": "object"
}
```

请求两天的预报，`structured_content` 就是 `{"result": [{...}, {...}]}`。`content` 则变成**两个** `TextContent` 块，每个元素一个：列表会为模型逐项展开，而不是整个转储成一个字符串。空列表会变成单独一个 `[]` 块，所以模型仍然能得到答复。

`tuple[...]`、`set[...]`、`frozenset[...]`、联合类型和 `Optional[...]` 的包装方式相同。不带类型参数的 `list`、`tuple`、`set` 或 `frozenset` 不会有结构化输出，除非传入 `structured_output=True`。如果是 `list` 或 `tuple`，先读一下 **[内容块与媒体](https://py.sdk.modelcontextprotocol.io/zh/servers/structured-output/#content-blocks-and-media)**。

## 字典
`dict[str, ...]`（或 `typing.Dict[str, ...]`）是唯一一个本身**就是** JSON 对象的泛型，所以不会被包装：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial006.py)

```python
from mcp.server import MCPServer

mcp = MCPServer("Weather")

READINGS = {"London": 16.2, "Cairo": 34.1, "Reykjavik": 4.4}

@mcp.tool()
def get_temperatures(cities: list[str]) -> dict[str, float]:
    """Current temperature for each city, in degrees Celsius."""
    return {city: READINGS[city] for city in cities}
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_temperatures",
      "description": "Current temperature for each city, in degrees Celsius.",
      "inputSchema": {
        "type": "object",
        "properties": {"cities": {"items": {"type": "string"}, "type": "array"}},
        "required": ["cities"]
      },
      "outputSchema": {"additionalProperties": {"type": "number"}, "type": "object"}
    }
  ]
}
```

```json
{
  "additionalProperties": {"type": "number"},
  "type": "object"
}
```

```
result.structured_content  # {"London": 16.2, "Reykjavik": 4.4}
```

键必须是 `str`。`dict[int, float]` 成不了 JSON 对象，所以会退回到 `{"result": ...}` 包装。不带类型参数的 `dict` 没有给出键和值的任何信息，所以不会有结构化输出。想得到模式，就写成 `dict[str, Any]`，或者传入 `structured_output=True`，后者会把 `dict` 当作 `dict[str, Any]`。

字典结果使用 Pydantic 的 `TypeAdapter` 做校验和序列化。如果查看某个工具的 `FuncMetadata.output_model`，会发现它保存的就是字典类型注解本身。

## `RootModel`
Pydantic 的 `RootModel` 也是模型，所以即使根值是列表、标量或联合类型，也不会被包装。返回一个 `RootModel[list[str]]`，`structured_content` 就是列表本身：`["rain", "wind"]`。

**[旧版客户端](https://py.sdk.modelcontextprotocol.io/zh/run/legacy-clients/)** 在这个位置只接受对象，所以 SDK 会为它们把模式和值都包装起来：`{"result": ["rain", "wind"]}`。

## 校验
`output_schema` 并非只是文档。函数返回的任何内容，在离开服务器之前都会**对照它校验**。

手工构建值的时候你察觉不到：Pydantic 早已保证你的 `WeatherData` 确实是 `WeatherData`。等到哪天数据来自你控制不了的地方，你就会察觉了：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial007.py)

```python
import json

from pydantic import BaseModel

from mcp.server import MCPServer

mcp = MCPServer("Weather")

UPSTREAM = {"London": '{"temperature": 16.2, "conditions": "Overcast"}'}

class WeatherData(BaseModel):
    temperature: float
    humidity: float
    conditions: str

@mcp.tool()
def get_weather(city: str) -> WeatherData:
    """Current weather for a city."""
    return json.loads(UPSTREAM[city])
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_weather",
      "description": "Current weather for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {
          "temperature": {"type": "number"},
          "humidity": {"type": "number"},
          "conditions": {"type": "string"}
        },
        "required": ["temperature", "humidity", "conditions"],
        "title": "WeatherData",
        "type": "object"
      }
    }
  ]
}
```

注解承诺的是 `WeatherData`，上游响应却不再发送 `humidity` 了。

检查

调用 `get_weather`，它不会悄悄把一个缺了一半的对象递给客户端。调用会失败：客户端收到 `is_error=True` 和 `Error executing tool get_weather`，于是模型知道调用失败了，而不会信心十足地去读根本不存在的天气数据。字段名是留给你看的，记录在服务器日志的 `ERROR` 级别：

```
Tool 'get_weather' raised an unexpected exception
...
pydantic_core._pydantic_core.ValidationError: 1 validation error for WeatherData
humidity
  Field required [type=missing, input_value={'temperature': 16.2, 'conditions': 'Overcast'}, input_type=dict]
```

顺带一提，从 `-> WeatherData` 的工具里返回普通 `dict` 完全没问题。`json.loads` 产出的正是它。校验针对的是值，而不是 Python 类型。

### NaN 与无穷大
JSON 无法表示 `nan` 或 `inf`，所以它们在 `structured_content` 中会以 `null` 发送。

服务器发现不了这个问题，因为二者都是合法的 Python 浮点数。但普通 `float` 的模式不允许 `null`，所以客户端只要检查结果，就会拒绝它。本 SDK 的 `Client` 会抛出 `RuntimeError`。

如果某个数值可能没有定义，就把它声明为 `float | None`：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial010.py)

```python
import math

from mcp.server import MCPServer

mcp = MCPServer("Weather")

READINGS = {"London": 0.83, "Reykjavik": math.nan}

@mcp.tool()
def get_humidity(city: str) -> float | None:
    """Relative humidity in a city, if its sensor is working."""
    return READINGS[city]
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_humidity",
      "description": "Relative humidity in a city, if its sensor is working.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      },
      "outputSchema": {
        "properties": {"result": {"anyOf": [{"type": "number"}, {"type": "null"}]}},
        "required": ["result"],
        "type": "object"
      }
    }
  ]
}
```

查询 Reykjavik，调用会成功：

```
result.structured_content  # {"result": None}
```

## 选择退出
有时返回注解是写给类型检查器看的，而不是给协议的。传入 `structured_output=False`，工具就变成纯文本：   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial008.py)

```python
from mcp.server import MCPServer

mcp = MCPServer("Weather")

@mcp.tool(structured_output=False)
def weather_report(city: str) -> str:
    """A human-readable weather report for a city."""
    return f"{city}: 17 degrees, overcast, light rain easing by evening."
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "weather_report",
      "description": "A human-readable weather report for a city.",
      "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      }
    }
  ]
}
```

没有 `output_schema`，没有包装，没有校验。`structured_content` 为 `None`，`content` 就是你返回的字符串。

反过来，`structured_output=True` 会把自动检测变成硬性要求：返回类型产不出模式的工具会在导入时直接抛错，而不是退回到纯文本。

## 内容块与媒体
内容块与媒体（`TextContent`、`EmbeddedResource`、`Image`、`Audio` 等等，无论是单独返回、作为 `list`、`tuple` 或 `Sequence` 的元素，还是作为联合类型的分支）已经替你退出了：它们是给模型读的，所以自动检测不会从中推导出模式（`Image` 和 `Audio` 详见 **[图像、音频与图标](https://py.sdk.modelcontextprotocol.io/zh/servers/media/)**）。对内容块类，`structured_output=True` 仍然会强制生成一个模式。

不带类型参数的 `list` 或 `tuple` 同样会退出，因为其中的元素可能是内容块。要是有输出模式，SDK 就会把每张图像发送两次：一次是给模型的内容块，一次是 `structured_content` 里的 base64。写明元素类型（`list[str]`、`tuple[int, ...]`）就能得到模式，也可以传入 `structured_output=True` 来允许任意类型的元素。这时 SDK 必须把每个元素都序列化为 JSON，所以 `Image` 或 `Audio` 元素会导致调用失败。不带类型参数的 `list` 或 `tuple` 只有单独作为整个注解时才会退出：`list | None` 会像其他联合类型一样照常包装。

## 没有类型提示的类
有一种情况，你没有要求也会落得非结构化：返回一个**类体上没有任何注解**的类。   server.py [源码](https://github.com/modelcontextprotocol/python-sdk/blob/528341bdd3b0a60b68823050865b18243e6c49ac/docs_src/structured_output/tutorial009.py)

```python
from mcp.server import MCPServer

mcp = MCPServer("Weather")

class Station:
    def __init__(self, name: str, online: bool):
        self.name = name
        self.online = online

@mcp.tool()
def get_station(name: str) -> Station:
    """Look up a weather station by name."""
    return Station(name=name, online=True)
```

  客户端收到的内容

tools/list

```json
{
  "tools": [
    {
      "name": "get_station",
      "description": "Look up a weather station by name.",
      "inputSchema": {
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "required": ["name"]
      }
    }
  ]
}
```

`Station` 在 `__init__` 里设置了 `name` 和 `online`，但**类**本身什么都没声明。SDK 去读类注解，一个也没找到，于是放弃。

警告

而且是**悄无声息地**放弃。`output_schema` 是 `None`，`structured_content` 是 `None`，模型读到的文本是这个对象的 `repr`：

```
"<server.Station object at 0x7f539d75b230>"
```

没有报错，没有警告，只剩一个没用的工具。把注解挪到类体上，或者传入 `structured_output=True`——后者会在模块导入的那一刻就让它直接报错：`Function get_station: return type <class 'server.Station'> is not serializable for structured output`。

提示

需要完全掌控（自己构建 `CallToolResult`，或者附加应用程序看得见、模型看不见的 `_meta`）？详见 **[底层 Server](https://py.sdk.modelcontextprotocol.io/zh/advanced/low-level-server/)**。

## 回顾
- **返回类型注解**就是输出模式，在 `tools/list` 中以 `output_schema` 发布。
- 标量、`list[...]`、`tuple[...]`、`set[...]` 和联合类型会被包装进 `{"result": ...}`。模型、`TypedDict`、dataclass、带注解的类以及 `dict[str, ...]` 本身已是对象，保持原样。
- 每个结果都同时带有 `content`（文本，给模型）**和** `structured_content`（数据，给应用程序）。
- 返回的内容会对照模式校验。不匹配就是工具错误，而不是一个损坏的结果。
- `structured_output=False` 让工具退出结构化输出。内容块、`Image`、`Audio` 以及不带类型参数的 `dict`、`list`、`tuple`、`set` 或 `frozenset` 默认退出；没有类型提示的类会悄无声息地退出，要当心。

至此，工具能回传的一切都由你掌控。接下来是第二种原语：**[资源](https://py.sdk.modelcontextprotocol.io/zh/servers/resources/)**。
