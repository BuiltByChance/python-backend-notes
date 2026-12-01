# 02 · 函数调用、作用域与装饰器

读一个处理请求的函数时，可以先看实参怎样绑定，再看连续调用共享哪些对象，最后检查装饰后实际执行哪个函数。从仓库根目录运行这五个实验。[完整示例](../examples/ch02_functions.py)

```console
python -m examples.ch02_functions
```

## 1. 用签名写清调用约定

假设分页接口要求资源名按位置提供，分页数量按关键字提供。参数列表里的 `/` 将左侧参数标为仅限位置，裸 `*` 将右侧参数标为仅限关键字。错误的调用形式会在实参绑定时触发 `TypeError`。[官方教程 · 特殊参数](https://docs.python.org/3.13/tutorial/controlflow.html#special-parameters)

```python
def page(resource, /, *, limit=20):
    return resource, limit

assert page("orders", limit=5) == ("orders", 5)
assert page("orders") == ("orders", 20)
```

`demo_call_contract` 还尝试 `page(resource="orders")` 和 `page("orders", 5)`，统计触发异常的次数。

```text
call: value=('orders', 5), rejected=2
```

## 2. 默认列表的生命周期有多长？

每执行一次 `def` 语句，Python 就计算一次该函数的默认值。只要调用的是同一个函数对象，省略参数就会取得同一个默认对象。请求标签若写在默认列表中，就可能一直累积。允许省略标签列表时，可用 `None` 标记省略，并在函数体里新建列表。`if tags is None` 也确保调用方显式传入的空列表会被保留。[官方教程 · 默认参数值](https://docs.python.org/3.13/tutorial/controlflow.html#default-argument-values)

```python
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags

assert add_tag("r1") == ["r1"]
assert add_tag("r2") == ["r2"]
```

`demo_default_lifetime` 连续调用带默认列表的版本和上面的版本，并检查调用方传入的空列表的身份。

```text
defaults: shared=['r1', 'r2'], isolated=[['r1'], ['r2']]
```

## 3. 闭包保存哪一份计数？

内部函数能访问包围它的函数作用域。计数器需要给外层的 `total` 重新赋值，因此使用 `nonlocal` 声明已有绑定。去掉它后，`total += 1` 会尝试先读取尚未初始化的局部变量，触发 `UnboundLocalError`。每调用一次工厂函数，就创建一份新的计数状态。[语言参考 · 名称解析](https://docs.python.org/3.13/reference/executionmodel.html#resolution-of-names)

```python
def make_counter():
    total = 0
    def increment():
        nonlocal total
        total += 1
        return total
    return increment

a, b = make_counter(), make_counter()
assert [a(), a(), b()] == [1, 2, 1]
```

`demo_counter_closure` 在同一个进程内分别调用两个计数器。

```text
closure: calls=[1, 2, 1]
```

## 4. 循环注册回调时，路由名何时确定？

注册两个回调、等循环结束后再执行，`lambda: route` 会在执行时读取同一个外层名字，那时它已经等于最后一条路由。用 `lambda route=route: route` 可以在每次创建函数时把当时的字符串存入该函数的默认参数。这里的字符串不可变，后续循环只会重新绑定外层名字。[官方 FAQ · 循环中定义的 lambda](https://docs.python.org/3.13/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)

```python
handlers = [lambda route=route: route for route in ("orders", "users")]
assert [handler() for handler in handlers] == ["orders", "users"]
```

`demo_deferred_routes` 注册两组回调，第一组在调用时查找路由，第二组在定义时绑定路由。

```text
routes: late=['users', 'users'], bound=['orders', 'users']
```

## 5. 给处理函数加追踪时，怎样保留调用行为？

装饰器接收原函数并返回一个可调用对象。单层 `@trace` 在定义完成后等价于把 `trace(order_label)` 绑定到 `order_label`。包装函数用 `*args, **kwargs` 转发两类实参，用 `return` 传回原函数的结果。`@wraps` 复制函数名称等元数据，并将原函数保存在 `__wrapped__`，便于检查调用链。[官方文档 · functools.wraps](https://docs.python.org/3.13/library/functools.html#functools.wraps)

```python
from functools import wraps

events = []
def trace(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        events.append(handler.__name__)
        return handler(*args, **kwargs)
    return wrapped

@trace
def order_label(order_id, *, prefix):
    return f"{prefix}-{order_id}"

assert order_label(7, prefix="ORD") == "ORD-7"
assert events == ["order_label"]
```

`demo_traced_handler` 还直接调用一次 `order_label.__wrapped__`，验证事件列表只有包装器记录的那一次。

```text
decorator: value=ORD-7, events=['order_label'], name=order_label
```

**自测**　若 `wraps` 得以保留，但包装函数漏掉 `return`，调用方会收到什么？把上例的 `return handler(*args, **kwargs)` 改为 `handler(*args, **kwargs)` 后运行。追踪记录仍会写入，但返回值变为 `None`，第一个断言失败。
