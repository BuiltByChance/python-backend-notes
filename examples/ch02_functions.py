"""函数与作用域。运行 python -m examples.ch02_functions。"""

from functools import wraps


def demo_call_contract():
    def page(resource, /, *, limit=20):
        return resource, limit

    value = page("orders", limit=5)
    assert value == ("orders", 5) and page("orders") == ("orders", 20)
    rejected = 0
    for args, kwargs in [((), {"resource": "orders"}), (("orders", 5), {})]:
        try:
            page(*args, **kwargs)
        except TypeError:
            rejected += 1
    assert rejected == 2
    print(f"call: value={value}, rejected={rejected}")


def demo_default_lifetime():
    def shared(tag, tags=[]):  # 用于重现跨调用共享的错误
        tags.append(tag)
        return tags

    def isolated(tag, tags=None):
        if tags is None:
            tags = []
        tags.append(tag)
        return tags

    first = shared("r1")
    second = shared("r2")
    independent = [isolated("r1"), isolated("r2")]
    provided = []
    assert isolated("r3", provided) is provided
    assert first is second and first == ["r1", "r2"]
    assert independent == [["r1"], ["r2"]]
    print(f"defaults: shared={second}, isolated={independent}")


def demo_counter_closure():
    def make_counter():
        total = 0

        def increment():
            nonlocal total
            total += 1
            return total

        return increment

    worker_a = make_counter()
    worker_b = make_counter()
    calls = [worker_a(), worker_a(), worker_b()]
    assert calls == [1, 2, 1]
    print(f"closure: calls={calls}")


def demo_deferred_routes():
    late = []
    bound = []
    for route in ("orders", "users"):
        late.append(lambda: route)
        bound.append(lambda route=route: route)

    late_names = [handler() for handler in late]
    bound_names = [handler() for handler in bound]
    assert late_names == ["users", "users"]
    assert bound_names == ["orders", "users"]
    print(f"routes: late={late_names}, bound={bound_names}")


def demo_traced_handler():
    events = []

    def trace(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            events.append(handler.__name__)
            return handler(*args, **kwargs)

        return wrapped

    @trace
    def order_label(order_id, *, prefix):
        return f"{prefix}-{order_id}"

    result = order_label(7, prefix="ORD")
    assert result == "ORD-7" and events == ["order_label"]
    assert order_label.__name__ == "order_label"
    assert order_label.__wrapped__(8, prefix="ORD") == "ORD-8"
    assert events == ["order_label"]
    print(f"decorator: value={result}, events={events}, name={order_label.__name__}")


if __name__ == "__main__":
    demo_call_contract()
    demo_default_lifetime()
    demo_counter_closure()
    demo_deferred_routes()
    demo_traced_handler()
