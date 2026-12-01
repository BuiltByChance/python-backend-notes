# 08 · asyncio 与阻塞 I/O

一个订单详情接口需要同时查询价格和库存。创建协程对象、调度任务和等待结果分别发生在什么时刻？接着考虑一个子任务出错时谁负责清理，以及最多允许多少个下游查询同时进行。本章用本地事件代替远程请求，因此无需网络。[本章完整代码](../examples/ch08_concurrency.py)

在仓库根目录运行整章。

```console
python -m examples.ch08_concurrency
```

## 1. 调用异步函数与执行协程

调用 `async def` 函数会创建协程对象。`coroutine_start()` 先调用 `pending = lookup()`，此时查询记录仍为空。执行 `await pending` 后函数体才向记录追加一项并返回 `42`。如果在一个协程里连续写 `await lookup_a()` 和 `await lookup_b()`，第二次调用要等第一次完成。独立查询可以通过创建任务让它们并发推进。[协程与可等待对象](https://docs.python.org/3.13/library/asyncio-task.html#coroutines)

```console
python -c "import asyncio; from examples.ch08_concurrency import coroutine_start; asyncio.run(coroutine_start())"
```

预期输出 `coroutine: before=0, after=1, result=42`。

## 2. 子任务失败时由 TaskGroup 收尾

`group_failure()` 在一个 `async with asyncio.TaskGroup()` 中发起两个查询。库存任务通过 `Event` 通知价格任务自己已启动，随后等待。价格任务抛出 `LookupError` 后，任务组取消库存任务，等待它的 `finally` 完成，再向外抛出异常组。外层 `except* LookupError` 提取匹配的错误。离开处理块后，例子同时断言错误内容、库存任务被取消、清理动作已发生。[任务组](https://docs.python.org/3.13/library/asyncio-task.html#task-groups) · [任务取消](https://docs.python.org/3.13/library/asyncio-task.html#task-cancellation)

```console
python -c "import asyncio; from examples.ch08_concurrency import group_failure; asyncio.run(group_failure())"
```

预期输出 `group: errors=1, inventory=cancelled, cleanup=done`。

## 3. 用信号量限制下游并发

`limited_batch()` 在创建五个任务之前初始化 `slots = asyncio.Semaphore(2)`。五个任务都在 `async with slots:` 中执行查询。每个任务进入时增加活动计数，退出时减少。为了稳定测出上限，前两个任务进入后发出信号，驱动协程才放行。五个任务都完成，区段内同时活动的峰值恰好是二。这个数字约束同时占用的名额，每秒能完成的请求数仍取决于每个请求的耗时。[asyncio.Semaphore](https://docs.python.org/3.13/library/asyncio-sync.html#asyncio.Semaphore)

```console
python -c "import asyncio; from examples.ch08_concurrency import limited_batch; asyncio.run(limited_batch())"
```

预期输出 `limit: peak=2, completed=5`。

## 4. 给等待设期限，在 finally 中释放资源

`timeout_cleanup()` 用 `asyncio.timeout(0)` 人为制造一个立即到期的期限，并等待一个永远不会被设置的事件。事件循环下一轮发出取消，`finally` 先记录资源释放，超时上下文退出时把这次取消转换为 `TimeoutError`，外层再处理。实际请求可以用允许等待的秒数替换 `0`。若业务代码显式捕获 `CancelledError`，通常应在清理后重新抛出，让超时或任务组继续处理。[asyncio.timeout](https://docs.python.org/3.13/library/asyncio-task.html#asyncio.timeout) · [取消与清理](https://docs.python.org/3.13/library/asyncio-task.html#task-cancellation)

```console
python -c "import asyncio; from examples.ch08_concurrency import timeout_cleanup; asyncio.run(timeout_cleanup())"
```

预期输出 `timeout: released -> timed-out`。两个词的顺序体现清理发生在调用方处理超时之前。

## 5. 将同步 I/O 交给工作线程

同步驱动和普通文件读取可能阻塞事件循环。`threaded_read()` 把同步函数与路径分开传入 `await asyncio.to_thread(read_config, path)`。若提前写成 `read_config(path)`，读取会在构造参数时发生。示例比较读取线程和事件循环线程的标识，并断言读回的值为 `ready`。在启用 GIL 的常规 CPython 中，这个做法主要适合阻塞 I/O。纯 Python 的 CPU 密集循环通常应考虑进程方式并行。[在线程中运行阻塞函数](https://docs.python.org/3.13/library/asyncio-task.html#running-in-threads)

在仓库根目录打开 Python 解释器，粘贴以下代码。

```python
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from examples.ch08_concurrency import threaded_read

with TemporaryDirectory() as directory:
    path = Path(directory) / "config.txt"
    _ = path.write_text("ready", encoding="utf-8")
    asyncio.run(threaded_read(path))
```

预期输出 `thread: worker=separate, value=ready`。

## 自测

库存查询是否需要主动轮询价格查询的状态？回看 `group_failure()` 中的 `finally` 和 `except*`。库存查询只需响应取消并清理自己的资源，任务组会在其清理结束后把价格查询的异常交给调用方。若移除库存任务的清理动作，预测例子中哪一个断言会失败，再对照第二节的源码。
