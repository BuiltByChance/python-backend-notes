# 11 · 调用剖析、缓存与微基准

一个批处理任务反复收到内容相同的 JSON 事件。这里依次回答三个不同的问题：解析函数调用几次？给定容量的缓存命中几次？在当前机器上，一次缓存命中与一次解析各花多长时间？从仓库根目录运行 `python -m examples.ch11_performance`。[完整示例](../examples/ch11_performance.py)

## 1. 用调用次数定位重复工作

`profile_calls` 用 `cProfile.Profile.runcall` 包住三条事件的处理过程，再从 `pstats.Stats` 读出 `parse_tenant` 的调用次数。输入依次对应 `shop, news, shop`，第三条和第一条完全相同，解析函数仍运行三次。查看实际任务时，`ncalls` 能提示重复工作，`cumtime` 包含子调用耗时，有助于找到值得继续检查的路径。[Python 性能剖析器](https://docs.python.org/3.13/library/profile.html#instant-user-s-manual) · [get_stats_profile](https://docs.python.org/3.13/library/profile.html#pstats.Stats.get_stats_profile)

```console
python -c "from examples.ch11_performance import profile_calls; profile_calls()"
```

预期 `parse_tenant calls: 3`。

## 2. 用相同输入验证缓存命中与淘汰

`cache_hits` 给结果只依赖输入文本的解析函数加上 `lru_cache(maxsize=2)`。这里缓存键是完整的 JSON 字符串。格式不同但语义相同的字符串会占用不同条目。前两种输入分别未命中，第三次查回 `shop` 时命中。此时 `news` 距上次访问最久，加入 `arts` 时它会最先被淘汰。业务数据可能变化时，缓存键或失效机制还须反映这种变化。[lru_cache 与 cache_info](https://docs.python.org/3.13/library/functools.html#functools.lru_cache)

```console
python -c "from examples.ch11_performance import cache_hits; cache_hits()"
```

预期 `cache hits=1 misses=2 size=2`。示例接着读取 `arts` 和 `news`，断言累计未命中变为 4。

## 3. 用 timeit 测量同一种工作负载

`benchmark` 先断言两种实现给出同一租户，并在计时前填充缓存。随后两种实现都对同一条字符串执行三轮，每轮 1000 次。`repeat` 返回每轮总秒数；下方命令用最快一轮的总秒数除以 1000，得到该轮单次耗时，再换算成微秒。缓存命中率在这个实验中是 100%，推算线上收益还需要线上输入的重复比例。[timeit.Timer.repeat](https://docs.python.org/3.13/library/timeit.html#timeit.Timer.repeat)

```console
python -c "from examples.ch11_performance import benchmark; a, b = benchmark(); print(len(a), len(b)); print(round(min(a)*1000, 3), round(min(b)*1000, 3))"
```

预期第一行为 `3 3`，第二行为两个以微秒计的非负数，依次是直接解析与缓存命中。耗时会随机器和负载变化，所以整章示例只校验样本数量、时间范围及结果一致性。

**自测**　将容量改为 1，调入同样的 `shop, news, shop`。第二次访问 `shop` 前它已被逐出，此时应得到 0 次命中、3 次未命中和 1 个缓存条目。
