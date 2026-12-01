# 05 · 异常边界与资源释放

考虑一个批量导入任务。配置缺失可以取默认值，格式错误需要报告，而已经打开的文件在成功和失败时都必须关闭。把这三种行为写成可观察的断言，能避免错误输入被当成默认配置，也能定位打开一半就失败的资源泄漏。

在仓库根目录运行 `python -m examples.ch05_resources`。文件由实验在临时目录中生成。[配套代码](../examples/ch05_resources.py)

## 1. 把可恢复的错误圈在最小范围内

在 `configured_port()` 中，`try` 只读 `fields["port"]`，`except KeyError` 为缺失的字段返回 8000。`else` 表示读取成功后继续转换，这个分支的转换错误会传给调用者。若一个宽泛的异常处理把两步都包住并返回默认值，无效配置就可能悄悄启用另一个端口。[官方文档 · 处理异常与 else](https://docs.python.org/3.13/tutorial/errors.html#handling-exceptions)

```python
from examples.ch05_resources import configured_port

assert configured_port({}) == 8000
assert configured_port({"port": "9000"}) == 9000
```

**实验 `missing_or_invalid()`** 还传入 `{"port": "nine"}` 并断言转换必须失败。预期输出 `ports: 8000, 9000, ValueError`。

## 2. 把底层异常转换成领域异常并保留原因

接口层需要识别无效的订单号，排错时又需要知道转换在哪里失败。`raise InvalidOrderId(...) from exc` 给上层一个稳定的异常类型，并把原异常记录在新异常的 `__cause__` 上。调用者可以捕获 `InvalidOrderId`，日志中的 traceback 仍能显示原始异常链。[官方文档 · 异常链](https://docs.python.org/3.13/tutorial/errors.html#exception-chaining)

```python
from examples.ch05_resources import decode_order_id, InvalidOrderId

try:
    decode_order_id("broken")
except InvalidOrderId as exc:
    assert type(exc.__cause__) is ValueError
```

**实验 `chained_error()`** 还检查合法订单号 `"17"` 转为整数 17。预期输出 `cause: InvalidOrderId <- ValueError`。

## 3. 用上下文管理器保证已获取的资源被释放

`@contextmanager` 包装的生成器在 `yield` 之前获取资源，向 `with ... as` 提供一个对象。代码块正常结束时生成器从 `yield` 继续。代码块抛出异常时，异常会在 `yield` 处重新引发。`finally` 在这两种路径上都会关闭缓冲区。若上下文管理器自己捕获异常用来记日志，需要重新抛出才能让调用者感知失败。[官方文档 · contextmanager](https://docs.python.org/3.13/library/contextlib.html#contextlib.contextmanager)

```python
from examples.ch05_resources import upload_buffer

with upload_buffer() as stream:
    stream.write(b"ok")
    assert stream.getvalue() == b"ok"
assert stream.closed
```

**实验 `managed_buffer()`** 对第二个缓冲区写入一部分数据后主动抛出异常，在外层检查异常内容和两次关闭状态。预期输出 `buffers closed: True, True`。

## 4. 用 ExitStack 处理数量可变的资源

文件名来自用户清单，进入循环前不知道要打开几个文件。每次调用 `stack.enter_context(...)` 成功后，`ExitStack` 便登记相应的退出操作。第三个文件打开失败时，内部异常离开 `with ExitStack()`，前两个文件按登记的逆序关闭。等所有文件都成功打开后才统一登记，会遗漏这个失败窗口。[官方文档 · ExitStack](https://docs.python.org/3.13/library/contextlib.html#contextlib.ExitStack)

**实验 `partial_batch()`** 创建 `a.csv` 和 `b.csv`，按顺序尝试打开它们和 `missing.csv`。它检查异常中的文件名、两个真实文件句柄的 `closed` 属性和释放顺序。单独复现可运行

```shell
python -c "from examples.ch05_resources import partial_batch; partial_batch()"
```

预期输出 `batch: 2 closed, b.csv -> a.csv`。

**合上笔记自测**　把缺失的文件移到清单首位，应该关闭几个文件？把缺失文件移到第二位，又应该关闭哪一个？改变清单后同步修改断言，再运行实验。
