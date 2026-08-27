from __future__ import annotations

import threading
import time
import unittest
from collections.abc import Callable
from typing import cast

from pynput.mouse import Button

from autoclicker.clicker import ClickerEngine


class FakeMouse:
    def __init__(self) -> None:
        self._position = (0, 0)
        self.assignments: list[tuple[int, int]] = []
        self.clicks: list[tuple[Button, tuple[int, int], float]] = []
        self._lock = threading.Lock()

    @property
    def position(self) -> tuple[int, int]:
        with self._lock:
            return self._position

    @position.setter
    def position(self, position: tuple[int, int]) -> None:
        with self._lock:
            self._position = position
            self.assignments.append(position)

    def click(self, button: Button, count: int = 1) -> None:
        with self._lock:
            for _ in range(count):
                self.clicks.append((button, self._position, time.perf_counter()))

    @property
    def click_count(self) -> int:
        with self._lock:
            return len(self.clicks)


def wait_until(predicate: Callable[[], bool], timeout: float = 0.6) -> bool:
    deadline = time.perf_counter() + timeout
    while time.perf_counter() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return False


class ClickerEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mouse = FakeMouse()
        self.engine = ClickerEngine(cps=10, mouse=self.mouse)

    def tearDown(self) -> None:
        self.engine.shutdown()

    def test_cannot_start_without_target(self) -> None:
        self.assertFalse(self.engine.start())
        self.assertIsNone(self.engine.toggle())
        self.assertFalse(self.engine.is_clicking)
        self.assertEqual(self.mouse.click_count, 0)

    def test_clicks_at_target_and_repositions_before_each_click(self) -> None:
        self.engine.set_target((420, 240))
        self.assertTrue(self.engine.start())
        self.assertTrue(wait_until(lambda: self.mouse.click_count >= 2))
        self.engine.stop()

        self.assertTrue(all(item[1] == (420, 240) for item in self.mouse.clicks))
        self.assertGreaterEqual(len(self.mouse.assignments), 2)
        self.assertTrue(all(item == (420, 240) for item in self.mouse.assignments))

    def test_stop_interrupts_long_interval(self) -> None:
        self.engine.set_cps(1)
        self.engine.set_target((1, 2))
        self.engine.start()
        self.assertTrue(wait_until(lambda: self.mouse.click_count == 1))

        self.engine.stop()
        count_at_stop = self.mouse.click_count
        time.sleep(0.12)
        self.assertEqual(self.mouse.click_count, count_at_stop)
        self.assertFalse(self.engine.is_clicking)

    def test_cps_change_wakes_worker_immediately(self) -> None:
        self.engine.set_cps(1)
        self.engine.set_target((12, 34))
        self.engine.start()
        self.assertTrue(wait_until(lambda: self.mouse.click_count == 1))

        self.engine.set_cps(100)
        self.assertTrue(wait_until(lambda: self.mouse.click_count >= 4, timeout=0.25))

    def test_repeated_start_uses_the_same_worker(self) -> None:
        worker = self.engine._worker
        self.engine.set_target((9, 9))
        self.assertTrue(self.engine.start())
        self.assertTrue(self.engine.start())
        self.assertIs(self.engine._worker, worker)
        self.assertTrue(self.engine.worker_is_alive)

    def test_cps_validation(self) -> None:
        for invalid in (0, 101, -1, True, 2.5):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    self.engine.set_cps(cast(int, invalid))


if __name__ == "__main__":
    unittest.main()
