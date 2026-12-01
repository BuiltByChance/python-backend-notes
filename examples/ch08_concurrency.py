"""Deterministic asyncio examples using events instead of timing races."""

import asyncio
import threading
from pathlib import Path
from tempfile import TemporaryDirectory


async def coroutine_start() -> None:
    calls = []

    async def lookup() -> int:
        calls.append("lookup")
        return 42

    pending = lookup()
    assert calls == []
    result = await pending
    assert calls == ["lookup"] and result == 42
    print(f"coroutine: before=0, after={len(calls)}, result={result}")


async def group_failure() -> None:
    started = asyncio.Event()
    cleaned = asyncio.Event()

    async def fetch_inventory() -> None:
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            cleaned.set()

    async def fetch_price() -> None:
        await started.wait()
        raise LookupError("price unavailable")

    errors = []
    try:
        async with asyncio.TaskGroup() as group:
            inventory = group.create_task(fetch_inventory())
            group.create_task(fetch_price())
    except* LookupError as group_error:
        errors.extend(str(error) for error in group_error.exceptions)

    assert errors == ["price unavailable"]
    assert inventory.cancelled() and cleaned.is_set()
    print(f"group: errors={len(errors)}, inventory=cancelled, cleanup=done")


async def limited_batch() -> None:
    slots = asyncio.Semaphore(2)
    first_pair_inside = asyncio.Event()
    release = asyncio.Event()
    active = peak = 0

    async def fetch(identifier: int) -> int:
        nonlocal active, peak
        async with slots:
            active += 1
            try:
                peak = max(peak, active)
                if active == 2:
                    first_pair_inside.set()
                await release.wait()
                return identifier
            finally:
                active -= 1

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(fetch(i)) for i in range(5)]
        await first_pair_inside.wait()
        release.set()
    results = [task.result() for task in tasks]
    assert results == list(range(5)) and peak == 2 and active == 0
    print(f"limit: peak={peak}, completed={len(results)}")


async def timeout_cleanup() -> None:
    trace = []
    try:
        async with asyncio.timeout(0):
            try:
                await asyncio.Event().wait()
            finally:
                trace.append("released")
    except TimeoutError:
        trace.append("timed-out")
    assert trace == ["released", "timed-out"]
    print("timeout: " + " -> ".join(trace))


async def threaded_read(path: Path) -> None:
    loop_thread = threading.get_ident()

    def read_config(path: Path) -> tuple[str, int]:
        return path.read_text(encoding="utf-8"), threading.get_ident()

    value, reader_thread = await asyncio.to_thread(read_config, path)
    assert reader_thread != loop_thread and value == "ready"
    print(f"thread: worker=separate, value={value}")


async def main(config_path: Path) -> None:
    await coroutine_start()
    await group_failure()
    await limited_batch()
    await timeout_cleanup()
    await threaded_read(config_path)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "config.txt"
        path.write_text("ready", encoding="utf-8")
        asyncio.run(main(path))
