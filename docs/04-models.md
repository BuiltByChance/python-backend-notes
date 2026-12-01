# 04 · 对象建模与类型

一个订单查询请求涉及四种约束。请求标签归单个请求所有，缓存键要能按值查找，服务代码要能替换数据源，来自客户端的分页参数要经过校验。选哪种 Python 写法，取决于需要保证哪一个约束。

在仓库根目录运行 `python -m examples.ch04_models`。四段实验相互独立，可在[配套代码](../examples/ch04_models.py)中按函数名定位。

## 1. 用默认工厂隔离每个请求的可变状态

`@dataclass` 根据带注解的字段生成初始化方法。对请求标签这样的列表，`field(default_factory=list)` 会在调用者省略参数时为该字段调用一次 `list()`。如果调用者主动把同一个列表传给两个实例，两者仍会共享它。[官方文档 · 默认工厂](https://docs.python.org/3.13/library/dataclasses.html#default-factory-functions)

```python
from examples.ch04_models import RequestContext

first = RequestContext("req-1")
second = RequestContext("req-2")
first.tags.append("urgent")
assert second.tags == []
```

**实验 `independent_defaults()`** 同时检查两份标签的内容和对象身份，输出 `tags: ['urgent'] / []`。

## 2. 用冻结数据类构造缓存键

从队列重新读到的租户标识和订单号，会构造出一个全新的键对象。使用默认的 `eq=True` 时，数据类比较同类型实例参与比较的字段。设置 `frozen=True` 后，在默认哈希规则下会生成 `__hash__`。这里的 `str` 和 `int` 可哈希，重建的键可以命中原条目。冻结只约束字段赋值，若把参与哈希的字段换成 `list`，求哈希仍会失败。[官方文档 · 相等性与哈希规则](https://docs.python.org/3.13/library/dataclasses.html#dataclasses.dataclass)

```python
from examples.ch04_models import CacheKey

cache = {CacheKey("north", 17): "ready"}
assert cache[CacheKey("north", 17)] == "ready"
assert CacheKey("south", 17) not in cache
```

**实验 `cache_key_lookup()`** 验证新旧键是两个对象、值相等、哈希值相等，并检查另一个租户未命中。输出 `cache: ready / miss`。

## 3. 用 Protocol 描述服务所需的最小接口

生成订单标签只需要 `status(order_id: int) -> str`。把这个方法写进 `OrderReader(Protocol)`，静态检查器便可按方法签名检查依赖。内存实现和数据库实现都可以独立提供该方法，无须继承 `OrderReader`。运行时依旧按普通的方法调用规则工作。[官方文档 · Protocol](https://docs.python.org/3.13/library/typing.html#typing.Protocol)

```python
from examples.ch04_models import MemoryOrders, order_label

assert order_label(MemoryOrders(), 17) == "17/paid"
```

**实验 `protocol_dependency()`** 将内存数据源交给业务函数，验证可观察的返回值，输出 `protocol: 17/paid`。

## 4. 在输入边界执行类型和取值范围校验

字段注解 `size: int` 能供编辑器和静态检查器使用。解释器执行 `Page("20")` 时照样保存字符串。若 HTTP 接口约定分页大小为 1 到 100 的 JSON 整数，就应在构造对象前验证。Python 的 `bool` 是 `int` 的子类，单用 `isinstance(value, int)` 会让 JSON 的 `true` 通过。[官方文档 · 类型注解](https://docs.python.org/3.13/library/typing.html) · [官方文档 · 布尔类型](https://docs.python.org/3.13/library/stdtypes.html#boolean-type-bool)

```python
from examples.ch04_models import Page, parse_page_size

assert Page("20").size == "20"  # 故意违反注解以观察运行时行为
assert parse_page_size(20) == Page(20)
```

**实验 `validate_boundary()`** 另外检查字符串 `"20"` 和布尔值 `True` 触发 `TypeError`，整数 `101` 触发 `ValueError`。输出 `boundary: unchecked='20', valid=20`。

**合上笔记自测**　把两个请求的 `tags` 显式指向同一个列表，修改其中一个后另一个会看到什么？将 `tenant` 从缓存键中删掉，哪个断言最先暴露跨租户问题？静态检查与输入校验各在什么时候发现字符串页码？
