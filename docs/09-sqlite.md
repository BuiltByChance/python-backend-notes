# 09 · SQLite、事务与幂等写入

输入值怎样传给 SQL？批次中有一条记录写入失败，之前的记录怎么办？客户端发起重试，数据库最终会留下几条记录？本章的三个示例分别创建独立的 `:memory:` 数据库，重复运行会从空库开始。[本章完整代码](../examples/ch09_sqlite.py)

在仓库根目录运行整章。

```console
python -m examples.ch09_sqlite
```

## 1. 用占位符传值，按列名读取

`bound_values()` 插入并查询名字为 `O'Brien` 的客户。查询使用 `WHERE name = ?`，参数单独传入 `("O'Brien",)`，驱动负责绑定值，单引号也会按普通字符处理。单个位置参数仍需传序列，元组末尾的逗号有实际作用。连接提前设置 `row_factory = sqlite3.Row` 后，查询结果可用 `row["name"]` 读取。占位符用于值。动态选择排序字段时，可以在应用代码中将支持的字段映射到固定 SQL 片段。[绑定查询参数](https://docs.python.org/3.13/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries) · [行工厂](https://docs.python.org/3.13/library/sqlite3.html#how-to-create-and-use-row-factories)

```console
python -c "from examples.ch09_sqlite import bound_values; bound_values()"
```

预期输出 `binding: id=7, name=O'Brien`。

## 2. 让整个批次共同提交或回滚

`batch_transaction()` 显式设置 `autocommit=False`。初始化表结构的事务先提交，再用 `with db:` 包住整个数据批次。正常退出会提交，异常从块内传出会回滚。外层 `closing(...)` 负责关闭连接。事务边界和连接生命周期各有自己的上下文。[事务控制](https://docs.python.org/3.13/library/sqlite3.html#transaction-control-via-the-autocommit-attribute) · [连接上下文管理器](https://docs.python.org/3.13/library/sqlite3.html#how-to-use-the-connection-context-manager)

数量列有 `NOT NULL CHECK (qty > 0)` 约束。第一批按顺序写入 `2` 和 `0`，第二条触发 `IntegrityError`。代码在 `with db:` **外面**捕获，回滚后再查询，行数为 `0`。第二批写入 `2` 和 `3`，正常提交。可以单独运行这两个批次。

```console
python -c "from examples.ch09_sqlite import batch_transaction; batch_transaction()"
```

预期输出 `transaction: after_rollback=0, committed=[2, 3]`。[SQLite 的 CHECK 约束](https://www.sqlite.org/lang_createtable.html#check_constraints)

## 3. 用唯一业务键识别重试

服务可能已经写入回执，调用方却没有收到响应。`record_delivery()` 将事件键声明为 `TEXT PRIMARY KEY NOT NULL`，先尝试写入键和以分计的金额。当数据库报告主键冲突时，它按键查询已有记录。同键同金额返回 `replay`，同键异金额抛出 `ValueError`，并保留原金额。代码检查 `sqlite_errorcode`，让其他约束错误继续上抛。这里可以在同一事务中查询旧记录，因为 SQLite 默认的 `ABORT` 冲突处理会撤销失败语句并保持当前事务有效。[sqlite3 异常与扩展错误码](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Error.sqlite_errorcode) · [SQLite 冲突处理](https://www.sqlite.org/lang_conflict.html)

`idempotent_delivery()` 依次提交 `("evt-9", 250)`、`("evt-9", 250)`、`("evt-9", 300)`，最终数据库中只有第一笔金额。这个幂等范围是单表写入。如果同一事件还会触发其他操作，需要考虑这些操作各自的重复执行行为。单独重放相同和冲突的请求。

```console
python -c "from examples.ch09_sqlite import idempotent_delivery; idempotent_delivery()"
```

预期输出 `delivery: created, replay, conflict, rows=1`。

## 自测

如果在第二节的 `with db:` **里面**捕获并吞掉约束异常，第一条 `2` 会怎样？SQLite 默认只撤销违反约束的那条语句，Python 的上下文管理器随后观察到正常退出并提交，第一条就会留下。对照第二节的断言，验证异常跨出块边界时数据库中剩余的行数。
