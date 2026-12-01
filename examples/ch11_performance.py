"""对同一批事件依次做调用剖析、缓存复查和微基准。"""

import cProfile
from functools import lru_cache
import json
from pstats import Stats
from timeit import Timer


EVENTS = ('{"tenant":"shop"}', '{"tenant":"news"}', '{"tenant":"shop"}')


def parse_tenant(event: str) -> str:
    return json.loads(event)["tenant"]


def profile_calls() -> None:
    profiler = cProfile.Profile()
    tenants = profiler.runcall(lambda: [parse_tenant(event) for event in EVENTS])
    profile = Stats(profiler).get_stats_profile()
    assert tenants == ["shop", "news", "shop"]
    assert int(profile.func_profiles["parse_tenant"].ncalls) == 3
    print("parse_tenant calls: 3")


def cache_hits() -> None:
    cached = lru_cache(maxsize=2)(parse_tenant)
    assert [cached(event) for event in EVENTS] == ["shop", "news", "shop"]
    info = cached.cache_info()
    assert (info.hits, info.misses, info.currsize) == (1, 2, 2)
    print(f"cache hits={info.hits} misses={info.misses} size={info.currsize}")

    cached('{"tenant":"arts"}')  # 最近访问过 shop，此时淘汰 news。
    cached(EVENTS[1])
    assert cached.cache_info().misses == 4


def benchmark(samples: int = 3, loops: int = 1000) -> tuple[list[float], list[float]]:
    event = EVENTS[0]
    cached = lru_cache(maxsize=2)(parse_tenant)
    warm_result = cached(event)
    assert parse_tenant(event) == warm_result == "shop"
    uncached_times = Timer(lambda: parse_tenant(event)).repeat(samples, loops)
    cached_times = Timer(lambda: cached(event)).repeat(samples, loops)
    return uncached_times, cached_times


def main() -> None:
    profile_calls()
    cache_hits()
    direct, cached = benchmark()
    assert len(direct) == len(cached) == 3
    assert all(duration >= 0 for duration in direct + cached)
    print("benchmark: 3 samples x 1000 calls per implementation")


if __name__ == "__main__":
    main()
