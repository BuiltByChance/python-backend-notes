"""对象、容器与文本边界。运行 python -m examples.ch01_data。"""

from copy import deepcopy


def demo_request_copy():
    template = {"tags": ["api"]}
    alias = template
    shallow = template.copy()
    independent = deepcopy(template)
    shallow["tags"].append("retry")
    independent["tags"].append("audit")

    assert alias is template and shallow is not template
    assert shallow["tags"] is template["tags"]
    assert independent["tags"] is not template["tags"]
    assert alias["tags"] == ["api", "retry"]
    assert independent["tags"] == ["api", "audit"]
    print(f"copy: shared={alias['tags']}, independent={independent['tags']}")


def demo_delivery_keys():
    deliveries = [("acme", 7), ("acme", 3), ("acme", 7), ("beta", 7)]
    unique_in_order = list(dict.fromkeys(deliveries))
    seen = set(deliveries)

    assert unique_in_order == [("acme", 7), ("acme", 3), ("beta", 7)]
    assert ("acme", 7) in seen and ("beta", 3) not in seen
    print(f"deliveries: unique={len(seen)}, order={unique_in_order}")


def demo_patch_fields():
    missing = object()

    def apply_retries(patch, current):
        value = patch.get("retries", missing)
        if value is missing:
            return current
        if value is None:
            return 3  # 本服务的默认重试次数
        return value

    values = [apply_retries(p, 5) for p in ({}, {"retries": None}, {"retries": 0})]
    assert values == [5, 3, 0]
    print(f"patch: missing/null/zero={values}")


def demo_utf8_body():
    body = "猫A"
    wire = body.encode("utf-8")
    assert len(body) == 2 and len(wire) == 4
    assert wire.decode("utf-8") == body
    try:
        wire[:2].decode("utf-8")
    except UnicodeDecodeError as exc:
        error = type(exc).__name__
    else:
        raise AssertionError("A partial UTF-8 character must fail strict decoding")
    print(f"body: codepoints={len(body)}, bytes={len(wire)}, partial={error}")


if __name__ == "__main__":
    demo_request_copy()
    demo_delivery_keys()
    demo_patch_fields()
    demo_utf8_body()
