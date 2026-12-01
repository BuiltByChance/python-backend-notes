"""请求对象、缓存键、服务协议和输入校验。"""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class RequestContext:
    request_id: str
    tags: list[str] = field(default_factory=list)


def independent_defaults() -> None:
    first = RequestContext("req-1")
    second = RequestContext("req-2")
    first.tags.append("urgent")
    assert first.tags == ["urgent"] and second.tags == []
    assert first.tags is not second.tags
    print(f"tags: {first.tags} / {second.tags}")


@dataclass(frozen=True)
class CacheKey:
    tenant: str
    order_id: int


def cache_key_lookup() -> None:
    stored = CacheKey("north", 17)
    rebuilt = CacheKey("north", 17)
    cache = {stored: "ready"}
    assert stored is not rebuilt and stored == rebuilt
    assert hash(stored) == hash(rebuilt)
    assert cache[rebuilt] == "ready"
    assert CacheKey("south", 17) not in cache
    print(f"cache: {cache[rebuilt]} / {cache.get(CacheKey('south', 17), 'miss')}")


class OrderReader(Protocol):
    def status(self, order_id: int) -> str: ...


class MemoryOrders:
    def status(self, order_id: int) -> str:
        return {17: "paid"}[order_id]


def order_label(reader: OrderReader, order_id: int) -> str:
    return f"{order_id}/{reader.status(order_id)}"


def protocol_dependency() -> None:
    label = order_label(MemoryOrders(), 17)
    assert label == "17/paid"
    print(f"protocol: {label}")


@dataclass
class Page:
    size: int


def parse_page_size(value: object) -> Page:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("page size must be an integer")
    if not 1 <= value <= 100:
        raise ValueError("page size must be between 1 and 100")
    return Page(value)


def validate_boundary() -> None:
    unchecked = Page("20")  # 故意传错类型，演示解释器的行为。
    assert unchecked.size == "20"
    assert parse_page_size(20).size == 20
    for invalid, error in [("20", TypeError), (True, TypeError), (101, ValueError)]:
        try:
            parse_page_size(invalid)
        except error:
            pass
        else:
            raise AssertionError(f"accepted invalid page size {invalid!r}")
    print(f"boundary: unchecked={unchecked.size!r}, valid={parse_page_size(20).size}")


if __name__ == "__main__":
    independent_defaults()
    cache_key_lookup()
    protocol_dependency()
    validate_boundary()
