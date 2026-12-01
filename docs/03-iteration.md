# 03 · 迭代、生成器与惰性流水线

处理查询结果和分页任务时，要知道谁记住了当前读取位置，以及下游停止时上游已经做了多少工作。从仓库根目录运行以下命令。分页、日志和批处理的输入都由本地固定数据提供。[完整示例](../examples/ch03_iteration.py)

```console
python -m examples.ch03_iteration
```

## 1. 同一游标读第二遍会发生什么？

列表是可迭代对象，可以多次取得新迭代器。对同一个迭代器调用 `next` 则会沿同一个位置向前移动。`for` 通常取得迭代器后持续读取，直到 `StopIteration` 结束循环。`next(cursor, default)` 可以给耗尽的情况一个返回值。当流中本来就可能出现 `None` 时，可以选择独立哨兵作为默认值。[官方教程 · 迭代器](https://docs.python.org/3.13/tutorial/classes.html#iterators) · [官方文档 · next](https://docs.python.org/3.13/library/functions.html#next)

```python
ids = [101, 102, 103]
cursor = iter(ids)
assert next(cursor) == 101
assert list(cursor) == [102, 103]
assert next(cursor, None) is None
assert list(ids) == [101, 102, 103]
```

`demo_cursor` 模拟先读一条观察数据、再把游标交给下游的情形。下游只能看到剩余记录。

```text
cursor: first=101, remaining=[102, 103], replay=[]
```

## 2. 用生成器把分页结果逐条交给调用者

调用含有 `yield` 的普通函数会得到生成器对象，第一次向它取值时才进入函数体。产出一个值会暂停执行，下次读取从停下的位置继续。`yield from ids` 可以依次产出当前页里的记录，然后才回到外层循环取下一页。[官方教程 · 生成器](https://docs.python.org/3.13/tutorial/classes.html#generators) · [语言参考 · yield 表达式](https://docs.python.org/3.13/reference/expressions.html#yield-expressions)

```python
opened = []
def records():
    for page, ids in enumerate(((11, 12), (21,)), start=1):
        opened.append(page)
        yield from ids

stream = records()
assert opened == []
assert next(stream) == 11 and opened == [1]
assert next(stream) == 12 and opened == [1]
assert list(stream) == [21] and opened == [1, 2]
```

`demo_paged_records` 用 `opened` 记录实际进入的页。读取第一条时，第二页还没有被访问。

```text
pages: first=11, tail=[21], opened=[1, 2]
```

## 3. 用推导式筛选记录，或构建索引

列表推导式可以一次写出遍历、筛选和投影，结果立即存入列表。字典推导式适合通过业务键查询最新值。同一个键出现多次时，后写入的值覆盖旧值，键仍处于首次插入的位置。因此，“哪些任务曾失败”和“各任务最后状态”应从原始尝试记录分别计算。[官方教程 · 列表推导式](https://docs.python.org/3.13/tutorial/datastructures.html#list-comprehensions) · [官方文档 · 字典顺序](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict)

```python
attempts = [("job7", 503), ("job2", 404), ("job7", 200)]
failures = [job for job, status in attempts if status >= 400]
latest = {job: status for job, status in attempts}
assert failures == ["job7", "job2"]
assert list(latest.items()) == [("job7", 200), ("job2", 404)]
```

`demo_status_projection` 保留每次失败尝试，随后重试成功的 `job7` 在索引中状态为 200。

```text
projection: failures=['job7', 'job2'], latest={'job7': 200, 'job2': 404}
```

## 4. 只取前两次服务端错误，要读多少行？

生成器表达式按消费进度执行筛选。`islice(errors, 2)` 最多向下游交付两个匹配项。命中稀疏时，为找到它们可能需要读取很多输入。若只有一次命中，就会读到输入末尾。把源先转为 `list`，会提前承担收集全部输入的成本。下面第 5 项仍在上游。[语言参考 · 生成器表达式](https://docs.python.org/3.13/reference/expressions.html#generator-expressions) · [官方文档 · itertools.islice](https://docs.python.org/3.13/library/itertools.html#itertools.islice)

```python
from itertools import islice

source = iter([200, 503, 204, 500, 502])
errors = (code for code in source if code >= 500)
assert list(islice(errors, 2)) == [503, 500]
assert next(source) == 502
```

`demo_limited_scan` 记录了源流实际产出的每个状态码，可以同时检查筛选结果和读取数量。

```text
scan: first_two=[503, 500], rows_read=4
```

## 5. 批量写入时如何处理末尾不满一批的数据？

`itertools.batched(items, n)` 在被消费时从上游取值，每次产出至多 `n` 项组成的元组。默认允许最后一批不足 `n` 项。Python 3.13 新增 `strict=True`，在取到不足一批的尾部时抛出 `ValueError`。调用者此时可能已处理若干完整批次，严格分批本身不会回滚之前的写入。[官方文档 · itertools.batched](https://docs.python.org/3.13/library/itertools.html#itertools.batched)

```python
from itertools import batched

ids = (1, 2, 3, 4, 5)
assert list(batched(ids, 2)) == [(1, 2), (3, 4), (5,)]
groups = batched(ids, 2, strict=True)
assert next(groups) == (1, 2)
assert next(groups) == (3, 4)
# 再调用 next(groups) 会抛出 ValueError。
```

`demo_write_batches` 真正读取第三批，并检验异常类型。批处理逻辑若要求整组原子性，还需要相应的事务边界。

```text
batch: groups=[(1, 2), (3, 4), (5,)], strict_tail=ValueError
```

**自测**　在第 4 节把状态码 500 改成 200。第二个匹配项会变为 502，第 5 行也会被读取。此时 `next(source, None)` 会返回 `None`。
