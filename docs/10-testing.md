# 10 · 测试失败路径与日志

库存网关有两个容易混淆的结果：返回 `0` 表示售罄，抛出 `TimeoutError` 表示这次读取没完成。这里的读取操作允许在超时后再试一次。测试要能证明零库存顺利返回、重试次数有界，而且值班人员能从日志找出受影响的商品。[完整代码和测试](../examples/ch10_testing.py)

从仓库根目录运行 `python -m unittest -v examples.ch10_testing`，会看到三个具名测试各自通过，末尾为 `OK`。也可以按下列命令单独复现。

## 1. 用子测试记录是哪一个边界值失败

`test_retry_boundaries` 复用第 00 章的 `retry_limit`。合法输入覆盖默认值和两个端点；非法输入覆盖上下界之外以及布尔值。`subTest` 将本轮输入附在失败报告里。`assertRaises(ValueError)` 同时区分“没有抛异常”和“抛了另一种异常”。[子测试](https://docs.python.org/3.13/library/unittest.html#distinguishing-test-iterations-using-subtests) · [assertRaises](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertRaises)

```console
python -m unittest -v examples.ch10_testing.InventoryTests.test_retry_boundaries
```

预期 `None → 3`、`0 → 0`、`3 → 3`；`-1`、`4`、`True` 均触发 `ValueError`。六组输入通过后，测试运行器报告一个测试方法通过。

## 2. 让库存读取按指定次序超时、成功

`fetch_stock(sku, read)` 接收可调用的读取函数。`create_autospec` 根据真实网关应有的签名创建替身，`side_effect=[TimeoutError(), 0]` 让第一次调用抛错、第二次返回零。只检查返回值会漏掉多查库存的问题，`call_args_list` 还校验两次调用的参数和顺序。第二组让每次读取都超时，预期第二次异常传给调用方，总调用次数仍为二。[按签名创建替身](https://docs.python.org/3.13/library/unittest.mock.html#unittest.mock.create_autospec) · [side_effect](https://docs.python.org/3.13/library/unittest.mock.html#unittest.mock.Mock.side_effect)

```console
python -m unittest -v examples.ch10_testing.InventoryTests.test_retry_once
```

预期 `OK`。成功重试的返回值是 `0`，记录到的调用是 `[call("A-7"), call("A-7")]`。

## 3. 验证日志里的业务上下文

`logging.getLogger("backend.inventory")` 给库存日志固定命名。`extra={"sku": sku}` 把商品编号写入 `LogRecord` 的独立字段，供格式化器或采集器使用。`assertLogs` 可直接取得记录，这样改变时间格式也不会破坏测试。`assertNoLogs` 用于验证首次查询成功时没有警告。[日志记录与 extra](https://docs.python.org/3.13/library/logging.html#logging.Logger.debug) · [assertLogs 与 assertNoLogs](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertLogs)

```console
python -m unittest -v examples.ch10_testing.InventoryTests.test_log_context
```

预期 `OK`。超时后成功的分支产生一条 `WARNING`，其中 `record.sku == "A-7"`，消息为 `stock timeout; retrying`。成功直返的分支没有 `WARNING` 或更高级别的记录。

**自测**　如果把读取改成遇到超时就无限重试，哪个用例会暴露问题？`test_retry_once` 的第二组只提供了两次超时。发生第三次调用时，序列耗尽，替身会抛出 `StopIteration`，测试原本期待的 `TimeoutError` 就会落空。
