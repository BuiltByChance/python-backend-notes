# 12 · 综合练习：一次订单查询

从 `GET /order?id=A-17` 出发，沿着查询参数、数据库行、响应字节走一遍。本章用标准库的 WSGI 接口调用应用，用内存 SQLite 保存一张订单表。执行 `python -m examples.ch12_endpoint` 会经过真实的查询和序列化过程，整个实验在当前进程内完成。[完整代码](../examples/ch12_endpoint.py) · [WSGI 应用接口规范](https://peps.python.org/pep-3333/#the-application-framework-side)

## 1. 一个查询参数可能包含几个值？

`parse_order_id` 接受恰好一个名为 `id` 的参数，其值须为一个大写 ASCII 字母、短横线、两位数字。`parse_qs` 把每个键映射到值列表，所以重复传 `id` 是可检测的。`keep_blank_values=True` 保留显式空值，`strict_parsing=True` 会拒绝缺少等号的字段；应用再校验字段名、数量和格式。[parse_qs](https://docs.python.org/3.13/library/urllib.parse.html#urllib.parse.parse_qs)

```python
from examples.ch12_endpoint import parse_order_id

assert parse_order_id("id=A%2D17") == "A-17"
try:
    parse_order_id("id=A-17&id=A-99")
except ValueError as error:
    assert "exactly one" in str(error)
else:
    raise AssertionError("重复参数应被拒绝")
```

整章示例验证六种不合约定的输入，输出 `invalid queries: 400`。这类错误在读取数据库前就能判定。

## 2. 合法的订单号为什么也可能返回 404？

`lookup_order` 通过 `WHERE id = ?` 绑定已经校验的参数。`fetchone()` 返回 `None` 说明此查询没有命中记录，对应 `404`；命中后才构造 `{"id": ..., "item": ...}`。测试只把输入解析的 `ValueError` 映射为 `400`，数据库故障可以沿调用链传播。[SQLite 占位符](https://docs.python.org/3.13/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries) · [fetchone](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Cursor.fetchone)

```python
from contextlib import closing
import sqlite3
from examples.ch12_endpoint import lookup_order

with closing(sqlite3.connect(":memory:")) as db:
    db.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, item TEXT)")
    assert lookup_order(db, "id=A-99") == (404, {"error": "missing_order"})
    db.execute("INSERT INTO orders VALUES (?, ?)", ("A-17", "咖啡"))
    assert lookup_order(db, "id=A-17") == (200, {"id": "A-17", "item": "咖啡"})
```

整章示例的第二行是 `order A-17: 200, 29 bytes; order A-99: 404`。

## 3. 在协议边界验证响应体与头部

`make_app` 创建 WSGI 应用。应用先把 JSON 文本编码成 UTF-8，用字节数写 `Content-Length`，再调用 `start_response` 报告状态和头部，最后返回能产出字节块的可迭代对象。`request` 用 `wsgiref.validate` 包装应用、消费所有字节块并关闭结果。这样除了看业务数据，也能发现 WSGI 接口形状的错误。[WSGI 验证器](https://docs.python.org/3.13/library/wsgiref.html#module-wsgiref.validate) · [HTTP HEAD 语义](https://www.rfc-editor.org/rfc/rfc9110.html#name-head)

```python
import json

payload = {"id": "A-17", "item": "咖啡"}
text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
assert len(text) == 25
assert len(text.encode("utf-8")) == 29
```

| 请求 | 可观察结果 |
| --- | --- |
| `GET /order?id=A-17` | `200`，响应体是 29 字节的 JSON |
| `HEAD /order?id=A-17` | `200`，响应体为空，`Content-Length` 仍为 `29` |
| `POST /order?id=A-17` | `405`，`Allow` 为 `GET, HEAD` |
| `GET /other` | `404`，错误码 `unknown_route` |

最后一行预期是 `HEAD: empty body; POST: 405; unknown route: 404`。`setup_testing_defaults` 和内存数据库都用于进程内测试。[wsgiref 测试环境](https://docs.python.org/3.13/library/wsgiref.html#wsgiref.util.setup_testing_defaults)

**自测**　把“咖啡”换成“茶”，然后重新推导 GET 和 HEAD 的 `Content-Length`。少一个汉字会少三个 UTF-8 字节，两者的头部都变成 `26`，只有 GET 带回响应体。
