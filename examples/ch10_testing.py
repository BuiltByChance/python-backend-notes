"""用真实单元测试复习边界值、可控的 I/O 替身与日志。"""

from collections.abc import Callable
import logging
import unittest
from unittest.mock import call, create_autospec

from examples.ch00_control import retry_limit

logger = logging.getLogger("backend.inventory")


def fetch_stock(sku: str, read: Callable[[str], int]) -> int:
    try:
        return read(sku)
    except TimeoutError:
        logger.warning("stock timeout; retrying", extra={"sku": sku})
    return read(sku)


def inventory_read(sku: str) -> int:
    """库存网关的调用签名。测试由替身返回数据。"""
    raise NotImplementedError


class InventoryTests(unittest.TestCase):
    def test_retry_boundaries(self) -> None:
        for value, expected in [(None, 3), (0, 0), (3, 3)]:
            with self.subTest(value=value):
                self.assertEqual(retry_limit(value), expected)
        for invalid in [-1, 4, True]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                retry_limit(invalid)

    def test_retry_once(self) -> None:
        read = create_autospec(inventory_read, side_effect=[TimeoutError(), 0])
        with self.assertLogs(logger, level="WARNING"):
            self.assertEqual(fetch_stock("A-7", read), 0)
        self.assertEqual(read.call_args_list, [call("A-7"), call("A-7")])

        read = create_autospec(inventory_read, side_effect=[TimeoutError(), TimeoutError()])
        with self.assertLogs(logger, level="WARNING"), self.assertRaises(TimeoutError):
            fetch_stock("A-7", read)
        self.assertEqual(read.call_count, 2)

    def test_log_context(self) -> None:
        read = create_autospec(inventory_read, side_effect=[TimeoutError(), 5])
        with self.assertLogs(logger, level="WARNING") as captured:
            fetch_stock("A-7", read)
        (record,) = captured.records
        self.assertEqual(record.name, "backend.inventory")
        self.assertEqual(record.levelno, logging.WARNING)
        self.assertEqual(record.sku, "A-7")
        self.assertEqual(record.getMessage(), "stock timeout; retrying")
        with self.assertNoLogs(logger, level="WARNING"):
            self.assertEqual(fetch_stock("A-7", lambda sku: 5), 5)


if __name__ == "__main__":
    unittest.main()
