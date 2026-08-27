from __future__ import annotations

from threading import RLock
from typing import Any

from PySide6.QtCore import QObject, Signal
from pynput import keyboard


class GlobalHotkeys(QObject):
    select_requested = Signal()
    toggle_requested = Signal()
    visibility_requested = Signal()
    error_occurred = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._listener: keyboard.Listener | None = None
        self._pressed: set[Any] = set()
        self._lock = RLock()

    def start(self) -> bool:
        if self._listener is not None and self._listener.is_alive():
            return True
        listener: keyboard.Listener | None = None
        try:
            listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release,
            )
            listener.start()
            listener.wait()
        except Exception as error:
            if listener is not None:
                listener.stop()
            self._listener = None
            self.error_occurred.emit(str(error) or error.__class__.__name__)
            return False
        self._listener = listener
        return True

    def stop(self) -> None:
        listener = self._listener
        self._listener = None
        if listener is None:
            return
        listener.stop()
        if listener.is_alive():
            listener.join(timeout=1.0)
        with self._lock:
            self._pressed.clear()

    def _on_press(self, key: Any) -> None:
        with self._lock:
            if key in self._pressed:
                return
            self._pressed.add(key)

        if key == keyboard.Key.f7:
            self.select_requested.emit()
        elif key == keyboard.Key.f8:
            self.toggle_requested.emit()
        elif key == keyboard.Key.f9:
            self.visibility_requested.emit()

    def _on_release(self, key: Any) -> None:
        with self._lock:
            self._pressed.discard(key)