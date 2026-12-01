# Python 后端开发复习笔记

这套中文笔记写给已经做过后端、想系统复习 Python 的开发者。全书 13 章、49 个核心知识点。每个知识点都有后端场景、可复现的例子、预期结果和官方文档链接。最后一章把请求解析、数据库查询、JSON 编码和 HTTP 响应连成一次可测试的订单查询。

## 在本地复现

选用带 `venv` 和 `sqlite3` 的完整 Python 3.13 或 3.14。示例全部使用标准库，克隆后可以离线运行。在 Windows 上已用 CPython 3.13.14 和 3.14.6 完整验证。

```console
git clone https://github.com/BuiltByChance/python-backend-notes.git
cd python-backend-notes
python --version
python -m examples
```

总入口会为每章启动独立的 Python 进程，任一章失败都会返回非零退出码。全部成功时，最后一行是 `13 chapters passed.`。示例依靠断言检查结果，请使用默认运行模式。如果系统使用 `python3` 或 Windows 启动器 `py -3.13`，将命令里的 `python` 换成对应命令即可。

只看某一章时，可以直接运行对应模块。例如 `python -m examples.ch09_sqlite` 的最后一行是 `delivery: created, replay, conflict, rows=1`。它依次提交原请求、相同重试和金额不同的重试，再检查数据库里最终只剩一行。

## 复习目录

| 章 | 用这个问题检验自己 | 示例 |
| --- | --- | --- |
| [00 · 默认值、控制流与金额](docs/00-control.md) | 怎样保留零次重试？三件单价 0.335 元的商品应在哪一步舍入？ | [ch00_control.py](examples/ch00_control.py) |
| [01 · 对象、容器与文本](docs/01-data.md) | 为什么给请求追加标签会改到模板？怎样按租户去重并保留顺序？ | [ch01_data.py](examples/ch01_data.py) |
| [02 · 函数、闭包与装饰器](docs/02-functions.md) | 默认值什么时候求值？循环注册的回调为什么会读到相同的路由名？ | [ch02_functions.py](examples/ch02_functions.py) |
| [03 · 迭代与生成器](docs/03-iteration.md) | 扫日志找到两条错误就停，上游实际读取多少行？ | [ch03_iteration.py](examples/ch03_iteration.py) |
| [04 · 对象建模与类型](docs/04-models.md) | 缓存键如何按值比较？类型注解能帮你发现哪些输入错误？ | [ch04_models.py](examples/ch04_models.py) |
| [05 · 异常与资源释放](docs/05-resources.md) | 如何保留原始异常？打开第三份文件失败时，谁关闭前两份？ | [ch05_resources.py](examples/ch05_resources.py) |
| [06 · 模块、包与虚拟环境](docs/06-modules.md) | 为什么从包入口运行？怎样证明程序确实用了虚拟环境？ | [ch06_modules.py](examples/ch06_modules.py) |
| [07 · 文件、JSON 与时间戳](docs/07-io.md) | JSON 解析成功后还要校验什么？两个不同偏移的时间戳是否指向同一瞬间？ | [ch07_io.py](examples/ch07_io.py) |
| [08 · asyncio 与阻塞 I/O](docs/08-concurrency.md) | 一个子任务失败时谁清理其余任务？怎样验证同时在途的查询最多两个？ | [ch08_concurrency.py](examples/ch08_concurrency.py) |
| [09 · SQLite、事务与幂等](docs/09-sqlite.md) | 整个批次何时回滚？同一个事件键带着不同金额再次到达会怎样？ | [ch09_sqlite.py](examples/ch09_sqlite.py) |
| [10 · 单元测试与日志](docs/10-testing.md) | 怎样稳定复现“先超时、再返回零库存”，并验证确实只重试一次？ | [ch10_testing.py](examples/ch10_testing.py) |
| [11 · 剖析、缓存与计时](docs/11-performance.md) | 如何分别测出解析调用次数、缓存命中数和一次调用的耗时？ | [ch11_performance.py](examples/ch11_performance.py) |
| [12 · 综合练习：订单查询](docs/12-endpoint.md) | 怎样在同一进程内验证 400、404、405，以及中文 JSON 的响应长度？ | [ch12_endpoint.py](examples/ch12_endpoint.py) |

## 按问题复习

| 复习路线 | 阅读顺序 | 合上笔记后动手验证 |
| --- | --- | --- |
| Python 语言与运行机制 | 00 → 01 → 02 → 03 → 04 → 05 → 06 | 写出一个按租户保留首次投递顺序的函数，再用生成器按批输出，测一个未满批次的结尾。 |
| 请求、存储与协议 | 07 → 09 → 12 | 给订单传两个 `id`，再传一个合法但不存在的 `id`，从代码指出 400 和 404 分别在哪一步产生。 |
| 并发、测试与性能 | 08 → 10 → 11 | 给任务组制造一次失败，确认同组任务完成清理；给读取函数制造两次超时，确认调用方收到最后的异常。 |

每读一个小节，先按输入写下自己预测的返回值、异常或副作用，再运行例子对照。第二遍只看目录中间一栏：如果能解释结果，改一个边界条件再跑；如果预测错了，就回到该节的官方条目查具体语义。

正文主要依据 Python 3.13 文档，涉及协议或数据库实现时另引 PEP、HTTP RFC 和 SQLite 官方资料。中文官方入口可按需要查阅。[Python 教程](https://docs.python.org/zh-cn/3.13/tutorial/index.html) · [语言参考](https://docs.python.org/zh-cn/3.13/reference/index.html) · [标准库参考](https://docs.python.org/zh-cn/3.13/library/index.html)
