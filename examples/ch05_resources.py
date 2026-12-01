"""配置、领域异常和批量导入的清理路径。"""

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import BinaryIO


def configured_port(fields: dict[str, str]) -> int:
    try:
        raw = fields["port"]
    except KeyError:
        return 8000
    else:
        return int(raw)


def missing_or_invalid() -> None:
    default = configured_port({})
    explicit = configured_port({"port": "9000"})
    assert (default, explicit) == (8000, 9000)
    try:
        configured_port({"port": "nine"})
    except ValueError as exc:
        print(f"ports: {default}, {explicit}, {type(exc).__name__}")
    else:
        raise AssertionError("invalid port accepted")


class InvalidOrderId(ValueError):
    pass


def decode_order_id(text: str) -> int:
    try:
        return int(text)
    except ValueError as exc:
        raise InvalidOrderId("order_id must be an integer") from exc


def chained_error() -> None:
    assert decode_order_id("17") == 17
    try:
        decode_order_id("broken")
    except InvalidOrderId as exc:
        assert type(exc.__cause__) is ValueError
        print(f"cause: {type(exc).__name__} <- {type(exc.__cause__).__name__}")
    else:
        raise AssertionError("invalid order id accepted")


@contextmanager
def upload_buffer() -> Iterator[BytesIO]:
    stream = BytesIO()
    try:
        yield stream
    finally:
        stream.close()


def managed_buffer() -> None:
    with upload_buffer() as first:
        first.write(b"ok")
        assert first.getvalue() == b"ok"
    try:
        with upload_buffer() as second:
            second.write(b"partial")
            raise ValueError("invalid upload")
    except ValueError as exc:
        assert str(exc) == "invalid upload"
    else:
        raise AssertionError("upload error suppressed")
    assert first.closed and second.closed
    print(f"buffers closed: {first.closed}, {second.closed}")


@contextmanager
def batch_input(path: Path, released: list[str]) -> Iterator[BinaryIO]:
    handle = path.open("rb")
    try:
        yield handle
    finally:
        handle.close()
        released.append(path.name)


def partial_batch() -> None:
    handles: list[BinaryIO] = []
    released: list[str] = []
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for name in ["a.csv", "b.csv"]:
            (root / name).write_bytes(b"amount\n17\n")
        try:
            with ExitStack() as stack:
                for name in ["a.csv", "b.csv", "missing.csv"]:
                    handle = stack.enter_context(batch_input(root / name, released))
                    handles.append(handle)
        except FileNotFoundError as exc:
            assert Path(exc.filename).name == "missing.csv"
        else:
            raise AssertionError("missing input accepted")
        assert len(handles) == 2 and all(handle.closed for handle in handles)
        assert released == ["b.csv", "a.csv"]
    print(f"batch: {len(handles)} closed, {' -> '.join(released)}")


if __name__ == "__main__":
    missing_or_invalid()
    chained_error()
    managed_buffer()
    partial_batch()
