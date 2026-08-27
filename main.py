from __future__ import annotations

import sys

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtWidgets import QApplication

from autoclicker.clicker import ClickerEngine
from autoclicker.hotkeys import GlobalHotkeys
from autoclicker.settings import AppSettings, SettingsStore
from ui.main_window import MainWindow


class ClickerEventBridge(QObject):
    worker_error = Signal(str)


class ApplicationController(QObject):
    READY_COLOR = "#7b8794"
    SELECTED_COLOR = "#82a6b3"
    ACTIVE_COLOR = "#76ad91"
    ERROR_COLOR = "#bd7d83"

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self._app = app
        self._shutting_down = False
        self._store = SettingsStore()
        self._settings = self._store.load()
        self._bridge = ClickerEventBridge(self)
        self._clicker = ClickerEngine(
            self._settings.cps,
            error_callback=self._bridge.worker_error.emit,
        )
        self._hotkeys = GlobalHotkeys(self)
        self._window = MainWindow(
            cps=self._settings.cps,
            always_on_top=self._settings.always_on_top,
            position=self._settings.window_position,
        )

        self._connect_signals()
        self._window.set_status("Ready", self.READY_COLOR)

    def _connect_signals(self) -> None:
        self._window.select_requested.connect(self.select_target)
        self._window.toggle_requested.connect(self.toggle_clicking)
        self._window.visibility_requested.connect(self.toggle_visibility)
        self._window.exit_requested.connect(self.shutdown)
        self._window.cps_changed.connect(self.change_cps)
        self._window.position_changed.connect(self.remember_position)

        self._hotkeys.select_requested.connect(self.select_target)
        self._hotkeys.toggle_requested.connect(self.toggle_clicking)
        self._hotkeys.visibility_requested.connect(self.toggle_visibility)
        self._hotkeys.error_occurred.connect(self.handle_hotkey_error)
        self._bridge.worker_error.connect(self.handle_clicker_error)
        self._app.aboutToQuit.connect(self.shutdown)

    def start(self) -> None:
        self._window.show()
        self._hotkeys.start()

    @Slot()
    def select_target(self) -> None:
        try:
            position = self._clicker.capture_target()
        except Exception as error:
            self.handle_clicker_error(str(error) or error.__class__.__name__)
            return
        self._window.set_target_tooltip(position)
        if self._clicker.is_clicking:
            self._window.set_status("Active", self.ACTIVE_COLOR)
        else:
            self._window.set_status("Target selected", self.SELECTED_COLOR)

    @Slot()
    def toggle_clicking(self) -> None:
        state = self._clicker.toggle()
        if state is None:
            self._window.set_clicking(False)
            self._window.set_status("No target", self.ERROR_COLOR)
            return
        self._window.set_clicking(state)
        if state:
            self._window.set_status("Active", self.ACTIVE_COLOR)
        else:
            self._window.set_status("Target selected", self.SELECTED_COLOR)

    @Slot(int)
    def change_cps(self, cps: int) -> None:
        try:
            self._clicker.set_cps(cps)
        except ValueError:
            return
        self._settings.cps = cps

    @Slot()
    def toggle_visibility(self) -> None:
        self._window.toggle_panel()

    @Slot(int, int)
    def remember_position(self, x: int, y: int) -> None:
        self._settings.window_position = (x, y)

    @Slot(str)
    def handle_clicker_error(self, details: str) -> None:
        self._window.set_clicking(False)
        self._window.set_status("Input error", self.ERROR_COLOR)
        self._window.show_notification("ClickBar input error", details)

    @Slot(str)
    def handle_hotkey_error(self, details: str) -> None:
        self._window.set_status("Hotkey error", self.ERROR_COLOR)
        self._window.show_notification(
            "ClickBar hotkey error",
            f"Global shortcuts could not be started: {details}",
        )

    @Slot()
    def shutdown(self) -> None:
        if self._shutting_down:
            return
        self._shutting_down = True
        self._settings = AppSettings(
            cps=self._clicker.cps,
            window_position=self._window.current_position,
            always_on_top=self._window.always_on_top,
        )
        self._store.save(self._settings)
        self._hotkeys.stop()
        self._clicker.shutdown()
        self._window.force_close()
        self._app.quit()

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("ClickBar")
    app.setApplicationDisplayName("ClickBar")
    app.setQuitOnLastWindowClosed(False)

    controller = ApplicationController(app)
    controller.start()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())