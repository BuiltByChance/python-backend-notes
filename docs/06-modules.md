# 06 · 模块、包入口与虚拟环境

一段代码被导入几次、从哪个目录启动、由哪个解释器运行，会直接影响处理器注册、命令行任务和依赖加载。下面三个实验都在临时目录中运行子进程，结束后自动清理。只需要带有标准库 `venv` 的 Python 3.13。

在仓库根目录运行 `python -m examples.ch06_modules`。[配套代码](../examples/ch06_modules.py)

## 1. 同一解释器按模块全名缓存导入

导入一个模块时，Python 会先查 `sys.modules`。在正常导入流程里，第二次导入同一全名会得到同一个模块对象，顶层初始化代码只在首次加载时运行。因此，在模块级列表里注册处理器，同一进程中的其他导入者会看到该列表的变化。另一个独立启动的解释器有自己的模块缓存。[官方文档 · 模块缓存](https://docs.python.org/3.13/reference/import.html#the-module-cache)

**实验 `module_cache()`** 在临时模块顶层打印 `initializing` 并创建 `handlers = []`。第一个子进程执行下面的代码，原始输出依次为 `initializing` 和 `True ['health']`。第二个子进程只导入一次，仍然打印一行 `initializing`。

```python
import review_registry as first
first.handlers.append("health")
import review_registry as second
print(first is second, second.handlers)
```

实验核对两个子进程的实际输出后，打印 `import: one initialization per process, shared handlers=['health']`。

## 2. 用包入口启动命令，用相对导入引用同包模块

批处理任务的统计逻辑可以被其他服务调用，读取命令行参数和打印结果则放在入口。`python -m review_billing` 先定位包，再执行其 `__main__.py`。包内的 `from .totals import total` 依赖当前包的位置解析。直接执行某个包内文件的路径时，它可能缺少解析相对导入所需的包信息。[官方文档 · 包的 __main__.py](https://docs.python.org/3.13/library/__main__.html#main-py-in-python-packages) · [官方文档 · 包内引用](https://docs.python.org/3.13/tutorial/modules.html#intra-package-references)

**实验 `package_entry_point()`** 临时生成这个普通包，并从它的上一级目录启动两个新进程。

```text
review_billing/
    __init__.py     声明普通包
    totals.py       定义 total(amounts)
    cli.py          定义 main()，从 .totals 导入 total
    __main__.py     从 .cli 导入并调用 main()
```

| 子进程实际执行的命令 | 预期标准输出 |
| --- | --- |
| `python -c "import review_billing.cli"` | 空 |
| `python -m review_billing 3 5` | `8` |

这两个命令由实验在临时包目录的上一级运行。从仓库根目录单独复现整个实验可运行 `python -c "from examples.ch06_modules import package_entry_point; package_entry_point()"`，预期输出 `package: import silent, command total=8`。

## 3. 用虚拟环境解释器确定依赖安装位置

虚拟环境有自己的包安装目录，并与基础解释器关联。运行该环境的解释器时，`sys.prefix` 指向环境目录，`sys.base_prefix` 指向基础 Python。激活脚本主要将环境的可执行目录放到 `PATH` 前面，脚本和 CI 也可以直接调用环境中的解释器。项目使用 pip 时，以同一个解释器执行 `-m pip` 可确保安装目标和运行目标一致。[官方文档 · 虚拟环境的工作原理](https://docs.python.org/3.13/library/venv.html#how-venvs-work) · [官方文档 · 安装 Python 模块](https://docs.python.org/3.13/installing/index.html#basic-usage)

**实验 `isolated_environment()`** 调用 `venv.EnvBuilder(with_pip=False)` 在临时目录创建 `.venv`，直接启动其中的 `Scripts/python.exe`（Windows）或 `bin/python`（POSIX）。子进程检查三个判断，并将结果传回父进程。

```python
from pathlib import Path
import sys
import sysconfig

prefix = Path(sys.prefix).resolve()
assert sys.prefix != sys.base_prefix
assert prefix == Path(".venv").resolve()  # 子进程的当前目录是环境的上一级
assert Path(sysconfig.get_path("purelib")).resolve().is_relative_to(prefix)
```

第三个判断检查当前解释器安装纯 Python 包的路径。实验使用标准库，不需要下载或安装任何包。预期输出 `venv: distinct prefix, packages inside .venv`。

**合上笔记自测**　同一服务部署四个独立解释器进程时，模块级列表能否充当全服务的唯一注册表？如何运行包以保留相对导入所需的上下文？解释器处于虚拟环境的证据应该取自哪个进程？
