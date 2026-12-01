# 00 · 默认值、控制流与金额

把下面三个输入当成一次代码审查：显式传入零次重试、所有只读副本都不健康、三件单价 0.335 元的商品。先预测三个结果，再从仓库根目录运行 `python -m examples.ch00_control`。[完整示例](../examples/ch00_control.py)

## 1. 零次重试应该保留吗？

接口允许客户端提交 0 到 3 的整数，省略或传入 `None` 时默认重试三次。`requested or 3` 会把合法的 `0` 也替换成三次，因为 `or` 测试左操作数的真值。`retry_limit` 先用 `is None` 处理默认值，再校验范围。JSON 布尔值在 Python 中是 `bool`，它继承自 `int`。这里用 `type(requested) is int` 限定接口接受的整数类型。[真值判断与布尔运算](https://docs.python.org/3.13/library/stdtypes.html#truth-value-testing) · [布尔类型](https://docs.python.org/3.13/library/stdtypes.html#boolean-type-bool)

```python
from examples.ch00_control import retry_limit

assert retry_limit() == 3
assert (retry_limit(None), retry_limit(0), retry_limit(2)) == (3, 0, 2)
assert (0 or 3) == 3
```

模块还断言 `-1`、`4` 和 `True` 均触发 `ValueError`。预期第一行是 `retry limits: 3, 0, 2`。

## 2. 副本列表为空时，循环走哪里？

读请求按配置顺序挑选第一个健康副本。`choose_replica` 找到健康副本就 `break`，循环后的 `else` 在循环正常耗尽时运行。这样“全部不健康”和“列表为空”自然共用回退到主库的分支。留意 `else` 的缩进，它和 `for` 对齐。[循环的 else 子句](https://docs.python.org/3.13/tutorial/controlflow.html#else-clauses-on-loops)

```python
from examples.ch00_control import choose_replica

assert choose_replica([("east", False), ("west", True), ("north", True)]) == "west"
assert choose_replica([("east", False)]) == "primary"
assert choose_replica([]) == "primary"
```

整章示例用名为 `replica-b` 的健康副本，输出 `read targets: replica-b, primary`。

## 3. 账单在哪一步舍入？

本例约定单价可以有三位小数，整行货款在数量乘完后按分舍入，中点用 `ROUND_HALF_UP`。从十进制文本构造 `Decimal` 可以保留录入值。如果用 `Decimal(0.335)`，构造器会接收该二进制浮点数实际代表的值。`quantize` 固定结果的小数位，具体舍入时机由计价规则决定。[Decimal 构造与舍入](https://docs.python.org/3.13/library/decimal.html#decimal.Decimal) · [quantize](https://docs.python.org/3.13/library/decimal.html#decimal.Decimal.quantize)

```python
from decimal import Decimal
from examples.ch00_control import invoice_total

assert invoice_total("0.335", 3) == Decimal("1.01")
assert invoice_total("0.335", 1) * 3 == Decimal("1.02")
```

预期第三行是 `round at total: 1.01; round per item: 1.02`。

**自测**　把数量改成 2，两种算法分别得到多少？整行结算为 `0.67`，逐件结算为 `0.68`。回头检查实际服务的计价约定，再决定哪一个应该进入测试断言。
