from __future__ import annotations

from collections.abc import Callable
from threading import Event, RLock, Thread
from time import perf_counter
from typing import Protocol

from pynput.mouse import Button, Controller

ScreenPosition = tuple[int, int]


class MouseController(Protocol):
    @property
    def position(self) -> tuple[int, int]: ...

    @position.setter
    def position(self, position: ScreenPosition) -> None: ...

    def click(self, button: Button, count: int = 1) -> None: ...


class ClickerEngine:
    MIN_CPS = 1
    MAX_CPS = 100

    def __init__(
        self,
        cps: int = 10,
        *,
        mouse: MouseController | None = None,
        error_callback: Callable[[str], None] | None = None,
    ) -> None:
        self._lock = RLock()
        self._wake_event = Event()
        self._shutdown_event = Event()
        self._mouse: MouseController = mouse if mouse is not None else Controller()
        self._error_callback = error_callback
        self._target: ScreenPosition | None = None
        self._cps = self._validated_cps(cps)
        self._clicking = False

        self._worker = Thread(
            target=self._run,
            name="ClickBar-clicker",
            daemon=True,
        )
        self._worker.start()

    @classmethod
    def _validated_cps(cls, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("CPS must be an integer")
        if not cls.MIN_CPS <= value <= cls.MAX_CPS:
            raise ValueError(f"CPS must be between {cls.MIN_CPS} and {cls.MAX_CPS}")
        return value

    @property
    def cps(self) -> int:
        with self._lock:
            return self._cps

    @property
    def target(self) -> ScreenPosition | None:
        with self._lock:
            return self._target

    @property
    def is_clicking(self) -> bool:
        with self._lock:
            return self._clicking

    @property
    def worker_is_alive(self) -> bool:
        return self._worker.is_alive()

    def capture_target(self) -> ScreenPosition:
        x, y = self._mouse.position
        target = (int(x), int(y))
        self.set_target(target)
        return target

    def set_target(self, position: ScreenPosition) -> None:
        x, y = position
        with self._lock:
            self._target = (int(x), int(y))
        self._wake_event.set()

    def set_cps(self, cps: int) -> None:
        with self._lock:
            self._cps = self._validated_cps(cps)
        self._wake_event.set()

    def start(self) -> bool:
        with self._lock:
            if self._target is None:
                return False
            self._clicking = True
        self._wake_event.set()
        return True

    def stop(self) -> None:
        with self._lock:
            self._clicking = False
        self._wake_event.set()

    def toggle(self) -> bool | None:
        with self._lock:
            if self._clicking:
                self._clicking = False
                new_state: bool | None = False
            elif self._target is None:
                new_state = None
            else:
                self._clicking = True
                new_state = True
        self._wake_event.set()
        return new_state

    def shutdown(self, timeout: float = 2.0) -> None:
        with self._lock:
            self._clicking = False
        self._shutdown_event.set()
        self._wake_event.set()
        if self._worker.is_alive():
            self._worker.join(timeout=timeout)

    def _snapshot(self) -> tuple[bool, ScreenPosition | None, int]:
        with self._lock:
            return self._clicking, self._target, self._cps

    def _report_error(self, error: Exception) -> None:
        with self._lock:
            self._clicking = False
        if self._error_callback is not None:
            self._error_callback(str(error) or error.__class__.__name__)

    def _run(self) -> None:
        while not self._shutdown_event.is_set():
            clicking, target, cps = self._snapshot()
            if not clicking or target is None:
                self._wake_event.wait()
                self._wake_event.clear()
                continue

            cycle_started = perf_counter()
            try:
                self._mouse.position = target
                self._mouse.click(Button.left)
            except Exception as error:
                self._report_error(error)
                continue

            remaining = max(0.0, (1.0 / cps) - (perf_counter() - cycle_started))
            self._wake_event.wait(timeout=remaining)
            self._wake_event.clear()
