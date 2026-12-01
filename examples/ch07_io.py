"""Offline examples for file, JSON, and time boundaries."""

import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory


def utf8_file() -> None:
    text = "订单\n"
    with TemporaryDirectory() as directory:
        path = Path(directory) / "receipt.txt"
        path.write_text(text, encoding="utf-8", newline="\n")
        raw = path.read_bytes()
        restored = path.read_text(encoding="utf-8")
    assert restored == text
    assert raw == b"\xe8\xae\xa2\xe5\x8d\x95\n"
    print(f"file: characters={len(restored)}, bytes={len(raw)}")


def order_quantity(document: str) -> int:
    record = json.loads(document)
    if not isinstance(record, dict):
        raise ValueError("expected an object")
    quantity = record.get("quantity")
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("expected a positive integer")
    return quantity


def json_contract() -> None:
    quantity = order_quantity('{"quantity":2}')
    assert quantity == 2
    invalid = ['{"quantity":true}', '{"quantity":0}', '[]', '{}']
    for document in invalid:
        try:
            order_quantity(document)
        except ValueError as error:
            assert str(error) in {"expected an object", "expected a positive integer"}
        else:
            raise AssertionError(f"accepted an invalid order: {document}")
    print(f"contract: quantity={quantity}, rejected={len(invalid)}")


def json_lines() -> None:
    events = [{"id": 17, "city": "成都"}, {"id": 18, "city": "杭州"}]
    with TemporaryDirectory() as directory:
        path = Path(directory) / "events.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as stream:
            for event in events:
                stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        identifiers = []
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                identifiers.append(json.loads(line)["id"])
    assert identifiers == [17, 18]
    print(f"jsonl: ids={identifiers}")


def parse_instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("event time must include an offset")
    return parsed.astimezone(UTC)


def utc_instant() -> None:
    instant = parse_instant("2025-01-01T00:15:00+08:00")
    assert instant == datetime(2024, 12, 31, 16, 15, tzinfo=UTC)
    try:
        parse_instant("2025-01-01T00:15:00")
    except ValueError as error:
        assert str(error) == "event time must include an offset"
    else:
        raise AssertionError("expected a missing offset to be rejected")
    print(f"time: utc={instant.isoformat()}, naive=rejected")


if __name__ == "__main__":
    utf8_file()
    json_contract()
    json_lines()
    utc_instant()
