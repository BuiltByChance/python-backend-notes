# 01 · 对象、容器与文本边界

给请求打标签、给消息去重、处理配置更新、计算响应大小，这四处都要先弄清手里的值代表什么。从仓库根目录运行本章示例，每一行输出对应下文同序的一个实验。[完整示例](../examples/ch01_data.py)

```console
python -m examples.ch01_data
```

## 1. 改了请求的标签，为什么模板也变了？

`alias = template` 把两个名字绑定到同一对象。`dict.copy()` 创建一个外层字典，但仍引用原来的值。如果值是列表，对它调用 `append` 后，从其他引用读取这个列表时也会看到修改。`is` 检查对象身份，`==` 检查值是否相等。对于本例这种由内置字典、列表和字符串组成的模板，`deepcopy` 会另建内部列表。[官方文档 · 浅复制与深复制](https://docs.python.org/3.13/library/copy.html)

```python
from copy import deepcopy

template = {"tags": ["api"]}
shallow = template.copy()
independent = deepcopy(template)
shallow["tags"].append("retry")
independent["tags"].append("audit")
assert template["tags"] == ["api", "retry"]
assert independent["tags"] == ["api", "audit"]
```

运行 `demo_request_copy`。两个外层字典可以各自重新绑定键，内部列表是否共享要单独检查。

```text
copy: shared=['api', 'retry'], independent=['api', 'audit']
```

## 2. 如何按租户去重，同时保留投递顺序？

列表适合按顺序记录每次投递。同一个数字 ID 可出现在不同租户中，因此用 `(tenant, event_id)` 标识事件。这两个字段都可哈希，组成的元组可以用作字典键或集合元素。集合适合查询是否见过某个键。需要保留第一次出现的顺序时，字典的插入顺序提供了这个保证。[官方教程 · 元组、集合和字典](https://docs.python.org/3.13/tutorial/datastructures.html#tuples-and-sequences) · [官方文档 · 字典](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict)

```python
events = [("acme", 7), ("acme", 3), ("acme", 7), ("beta", 7)]
assert ("beta", 7) in set(events)
assert list(dict.fromkeys(events)) == [("acme", 7), ("acme", 3), ("beta", 7)]
```

运行 `demo_delivery_keys`。两家租户的事件 7 各保留一次。

```text
deliveries: unique=3, order=[('acme', 7), ('acme', 3), ('beta', 7)]
```

## 3. PATCH 请求怎样区分缺失、空值和零？

假设当前允许重试 5 次，服务默认值为 3。接口约定缺失字段就保持当前值，显式传 `null` 就恢复默认值，传 `0` 就停用重试。这里输入已经通过类型校验。`dict.get` 的第二个参数仅在键缺失时生效，使用同一个 `object()` 作为哨兵，就能用 `is` 单独识别这个分支。表达式 `value or 3` 会把零也替换成 3。[官方文档 · dict.get](https://docs.python.org/3.13/library/stdtypes.html#dict.get) · [官方文档 · 真值判断](https://docs.python.org/3.13/library/stdtypes.html#truth-value-testing)

```python
missing = object()
assert {}.get("retries", missing) is missing
assert {"retries": None}.get("retries", missing) is None
assert {"retries": 0}.get("retries", missing) == 0
```

运行 `demo_patch_fields`。三个输入在相同初始配置上分别执行。

```text
patch: missing/null/zero=[5, 3, 0]
```

## 4. 为什么响应长度要在编码后计算？

`str` 保存 Unicode 文本，`len(text)` 统计码点。`encode("utf-8")` 把文本编码成 `bytes`，此时 `len` 才得到传输字节数。`decode` 按指定编码将字节还原为文本。一个码点可能占多个 UTF-8 字节，恰好落在分块边界时，单独解码半个字符会触发 `UnicodeDecodeError`。[官方文档 · Unicode 与编码转换](https://docs.python.org/3.13/howto/unicode.html#converting-to-bytes)

```python
body = "猫A"
wire = body.encode("utf-8")
assert wire.hex() == "e78cab41"
assert len(body) == 2 and len(wire) == 4
assert wire.decode("utf-8") == body
```

运行 `demo_utf8_body`。它还尝试解码 `wire[:2]`，此时“猫”的第三个字节尚未到达。

```text
body: codepoints=2, bytes=4, partial=UnicodeDecodeError
```

**自测**　把第一个实验中的 `shallow["tags"].append("retry")` 换成 `shallow["tags"] = ["retry"]`，模板里剩下什么？先预测再运行上方代码片段，注意同步修改断言。答案是 `["api"]`，赋值替换了浅副本中的键值绑定。
