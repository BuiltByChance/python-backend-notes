"""迭代与惰性处理。运行 python -m examples.ch03_iteration。"""

from itertools import batched, islice


def demo_cursor():
    ids = [101, 102, 103]
    cursor = iter(ids)
    first = next(cursor)
    remaining = list(cursor)
    assert iter(cursor) is cursor
    assert first == 101 and remaining == [102, 103]
    assert next(cursor, None) is None and list(cursor) == []
    assert list(ids) == [101, 102, 103]
    print(f"cursor: first={first}, remaining={remaining}, replay={list(cursor)}")


def demo_paged_records():
    opened = []

    def records():
        for page_number, ids in enumerate(((11, 12), (21,)), start=1):
            opened.append(page_number)
            yield from ids

    stream = records()
    assert opened == []
    first = next(stream)
    assert first == 11 and opened == [1]
    second = next(stream)
    assert second == 12 and opened == [1]
    tail = list(stream)
    assert tail == [21] and opened == [1, 2]
    print(f"pages: first={first}, tail={tail}, opened={opened}")


def demo_status_projection():
    attempts = [("job7", 503), ("job2", 404), ("job7", 200)]
    failures = [job for job, status in attempts if status >= 400]
    latest = {job: status for job, status in attempts}
    assert failures == ["job7", "job2"]
    assert list(latest.items()) == [("job7", 200), ("job2", 404)]
    print(f"projection: failures={failures}, latest={latest}")


def demo_limited_scan():
    scanned = []

    def statuses():
        for code in (200, 503, 204, 500, 502):
            scanned.append(code)
            yield code

    failures = (code for code in statuses() if code >= 500)
    first_two = list(islice(failures, 2))
    assert first_two == [503, 500] and scanned == [200, 503, 204, 500]
    print(f"scan: first_two={first_two}, rows_read={len(scanned)}")


def demo_write_batches():
    ids = (1, 2, 3, 4, 5)
    groups = list(batched(ids, 2))
    assert groups == [(1, 2), (3, 4), (5,)]
    strict_groups = batched(ids, 2, strict=True)
    full_groups = list(islice(strict_groups, 2))
    assert full_groups == [(1, 2), (3, 4)]
    try:
        next(strict_groups)
    except ValueError as exc:
        error = type(exc).__name__
    else:
        raise AssertionError("An incomplete strict batch must raise ValueError")
    print(f"batch: groups={groups}, strict_tail={error}")


if __name__ == "__main__":
    demo_cursor()
    demo_paged_records()
    demo_status_projection()
    demo_limited_scan()
    demo_write_batches()
