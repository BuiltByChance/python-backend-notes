"""配置默认值、副本选择和账单舍入。"""

from decimal import Decimal, ROUND_HALF_UP


def retry_limit(requested: int | None = None) -> int:
    if requested is None:
        return 3
    if type(requested) is not int or not 0 <= requested <= 3:
        raise ValueError("retry limit must be an integer from 0 to 3")
    return requested


def choose_replica(replicas: list[tuple[str, bool]]) -> str:
    for name, healthy in replicas:
        if healthy:
            break
    else:
        return "primary"
    return name


def invoice_total(unit_price: str, quantity: int) -> Decimal:
    subtotal = Decimal(unit_price) * quantity
    return subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main() -> None:
    assert retry_limit() == 3
    assert [retry_limit(value) for value in (None, 0, 2)] == [3, 0, 2]
    for invalid in (-1, 4, True):
        try:
            retry_limit(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid retry limit {invalid!r}")
    print("retry limits: 3, 0, 2")

    assert choose_replica([("replica-a", False), ("replica-b", True)]) == "replica-b"
    assert choose_replica([("replica-a", False)]) == choose_replica([]) == "primary"
    print("read targets: replica-b, primary")

    assert invoice_total("0.335", 3) == Decimal("1.01")
    assert invoice_total("0.335", 1) * 3 == Decimal("1.02")
    print("round at total: 1.01; round per item: 1.02")


if __name__ == "__main__":
    main()
