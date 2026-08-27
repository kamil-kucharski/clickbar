from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QCloseEvent,
    QIcon,
    QMouseEvent,
    QMoveEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QApplication,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QWidget,
)


class MainWindow(QMainWindow):
    select_requested = Signal()
    toggle_requested = Signal()
    visibility_requested = Signal()
    exit_requested = Signal()
    cps_changed = Signal(int)
    position_changed = Signal(int, int)

    WIDTH = 620
    HEIGHT = 54

    def __init__(
        self,
        *,
        cps: int,
        always_on_top: bool,
        position: tuple[int, int],
    ) -> None:
        super().__init__()
        self._allow_close = False
        self._drag_offset: QPoint | None = None
        self._always_on_top = always_on_top

        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setWindowTitle("ClickBar")

        self._icon = self._create_icon()
        self.setWindowIcon(self._icon)
        self._build_interface(cps)
        self._build_tray()
        self._apply_styles()
        self.move_to_saved_position(position)

    @property
    def always_on_top(self) -> bool:
        return self._always_on_top

    @property
    def current_position(self) -> tuple[int, int]:
        position = self.pos()
        return (position.x(), position.y())

    def _build_interface(self, cps: int) -> None:
        root = QWidget(self)
        root.setObjectName("root")
        outer_layout = QHBoxLayout(root)
        outer_layout.setContentsMargins(4, 4, 4, 4)

        self.panel = QWidget(root)
        self.panel.setObjectName("panel")
        panel_layout = QHBoxLayout(self.panel)
        panel_layout.setContentsMargins(12, 6, 8, 6)
        panel_layout.setSpacing(6)
        outer_layout.addWidget(self.panel)
        self.setCentralWidget(root)

        shadow = QGraphicsDropShadowEffect(self.panel)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 145))
        self.panel.setGraphicsEffect(shadow)

        status_box = QWidget(self.panel)
        status_box.setObjectName("statusBox")
        status_box.setFixedWidth(126)
        status_layout = QHBoxLayout(status_box)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(6)
        self.status_dot = QLabel("●", status_box)
        self.status_dot.setObjectName("statusDot")
        self.status_label = QLabel("Ready", status_box)
        self.status_label.setObjectName("statusLabel")
        status_layout.addWidget(self.status_dot)
        status_layout.addWidget(self.status_label, 1)
        panel_layout.addWidget(status_box)

        cps_label = QLabel("CPS", self.panel)
        cps_label.setObjectName("caption")
        panel_layout.addWidget(cps_label)

        self.decrease_button = QPushButton("−", self.panel)
        self.decrease_button.setObjectName("stepButton")
        self.decrease_button.setToolTip("Decrease clicks per second")
        self.decrease_button.setAccessibleName("Decrease CPS")
        panel_layout.addWidget(self.decrease_button)

        self.cps_input = QSpinBox(self.panel)
        self.cps_input.setObjectName("cpsInput")
        self.cps_input.setRange(1, 100)
        self.cps_input.setValue(cps)
        self.cps_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cps_input.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.cps_input.setFixedWidth(42)
        self.cps_input.setToolTip("Clicks per second (1–100)")
        panel_layout.addWidget(self.cps_input)

        self.increase_button = QPushButton("+", self.panel)
        self.increase_button.setObjectName("stepButton")
        self.increase_button.setToolTip("Increase clicks per second")
        self.increase_button.setAccessibleName("Increase CPS")
        panel_layout.addWidget(self.increase_button)

        self.select_button = QPushButton("Select  F7", self.panel)
        self.select_button.setObjectName("actionButton")
        panel_layout.addWidget(self.select_button)

        self.start_button = QPushButton("▶  Start  F8", self.panel)
        self.start_button.setObjectName("primaryButton")
        panel_layout.addWidget(self.start_button)

        self.hide_button = QPushButton("Hide  F9", self.panel)
        self.hide_button.setObjectName("actionButton")
        panel_layout.addWidget(self.hide_button)

        self.close_button = QPushButton("×", self.panel)
        self.close_button.setObjectName("closeButton")
        self.close_button.setToolTip("Exit ClickBar")
        self.close_button.setAccessibleName("Exit ClickBar")
        panel_layout.addWidget(self.close_button)

        self.decrease_button.clicked.connect(
            lambda: self.cps_input.setValue(self.cps_input.value() - 1)
        )
        self.increase_button.clicked.connect(
            lambda: self.cps_input.setValue(self.cps_input.value() + 1)
        )
        self.cps_input.valueChanged.connect(self.cps_changed.emit)
        self.select_button.clicked.connect(self.select_requested.emit)
        self.start_button.clicked.connect(self.toggle_requested.emit)
        self.hide_button.clicked.connect(self.visibility_requested.emit)
        self.close_button.clicked.connect(self.exit_requested.emit)

    def _build_tray(self) -> None:
        self.tray_icon = QSystemTrayIcon(self._icon, self)
        self.tray_icon.setToolTip("ClickBar — Ready")

        self.tray_menu = QMenu(self)
        self.tray_menu.setObjectName("trayMenu")
        self.show_action = QAction("Show", self.tray_menu)
        self.toggle_action = QAction("Start", self.tray_menu)
        self.exit_action = QAction("Exit", self.tray_menu)
        self.tray_menu.addAction(self.show_action)
        self.tray_menu.addAction(self.toggle_action)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction(self.exit_action)

        self.show_action.triggered.connect(self.show_panel)
        self.toggle_action.triggered.connect(self.toggle_requested.emit)
        self.exit_action.triggered.connect(self.exit_requested.emit)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.show()

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QWidget {
                color: #e8eaed;
                font-family: "Segoe UI Variable Text", "Segoe UI";
                font-size: 12px;
            }
            QWidget#panel {
                background-color: rgba(28, 30, 34, 246);
                border: 1px solid #41454d;
                border-radius: 12px;
            }
            QWidget#statusBox { background: transparent; }
            QLabel#statusDot { color: #7b8794; font-size: 11px; }
            QLabel#statusLabel { color: #c9cdd3; font-weight: 600; }
            QLabel#caption { color: #969ca5; font-size: 10px; font-weight: 700; }
            QPushButton, QSpinBox {
                min-height: 28px;
                max-height: 28px;
                background-color: #292c31;
                border: 1px solid #444951;
                border-radius: 7px;
            }
            QPushButton { padding: 0 9px; font-weight: 600; }
            QPushButton:hover { background-color: #34383e; border-color: #5a606a; }
            QPushButton:pressed { background-color: #22252a; }
            QPushButton#stepButton {
                min-width: 27px; max-width: 27px; padding: 0; font-size: 16px;
            }
            QSpinBox#cpsInput { padding: 0 2px; font-weight: 700; }
            QPushButton#primaryButton {
                background-color: #34463f; border-color: #527363; color: #e7f3ed;
            }
            QPushButton#primaryButton:hover { background-color: #3d5349; }
            QPushButton#closeButton {
                min-width: 28px; max-width: 28px; padding: 0;
                background: transparent; border-color: transparent;
                color: #a9afb7; font-size: 18px; font-weight: 400;
            }
            QPushButton#closeButton:hover { background-color: #563238; color: #f3dfe2; }
            QMenu#trayMenu {
                background-color: #202226; border: 1px solid #41454d; padding: 5px;
            }
            QMenu#trayMenu::item { padding: 6px 28px 6px 10px; border-radius: 4px; }
            QMenu#trayMenu::item:selected { background-color: #34383e; }
            """
        )

    @staticmethod
    def _create_icon() -> QIcon:
        resource_root = Path(
            getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])
        )
        asset_icon = QIcon(str(resource_root / "image" / "app_icon.ico"))
        if not asset_icon.isNull():
            return asset_icon

        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#33443d"))
        painter.drawRoundedRect(QRect(4, 4, 56, 56), 15, 15)
        painter.setPen(QPen(QColor("#9cc8b0"), 5, Qt.PenStyle.SolidLine))
        painter.drawEllipse(QPoint(32, 32), 12, 12)
        painter.drawLine(32, 10, 32, 19)
        painter.drawLine(32, 45, 32, 54)
        painter.drawLine(10, 32, 19, 32)
        painter.drawLine(45, 32, 54, 32)
        painter.end()
        return QIcon(pixmap)

    def move_to_saved_position(self, position: tuple[int, int]) -> None:
        desired = QRect(position[0], position[1], self.width(), self.height())
        screens = QApplication.screens()
        if any(screen.availableGeometry().intersects(desired) for screen in screens):
            self.move(*position)
            return
        primary = QApplication.primaryScreen()
        origin = primary.availableGeometry().topLeft() if primary else QPoint(0, 0)
        self.move(origin + QPoint(16, 16))

    def set_status(self, text: str, color: str) -> None:
        self.status_label.setText(text)
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 11px;")
        self.tray_icon.setToolTip(f"ClickBar — {text}")

    def set_target_tooltip(self, position: tuple[int, int]) -> None:
        self.select_button.setToolTip(f"Selected position — x: {position[0]} | y: {position[1]}")

    def set_clicking(self, clicking: bool) -> None:
        self.start_button.setText("■  Stop  F8" if clicking else "▶  Start  F8")
        self.toggle_action.setText("Stop" if clicking else "Start")

    def toggle_panel(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show_panel()

    def show_panel(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def show_notification(self, title: str, message: str) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.showMessage(
                title,
                message,
                QSystemTrayIcon.MessageIcon.Warning,
                3500,
            )

    def force_close(self) -> None:
        self._allow_close = True
        self.tray_icon.hide()
        self.close()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_panel()

    def _is_interactive_child(self, child: QWidget | None) -> bool:
        current = child
        while current is not None and current is not self:
            if isinstance(current, (QAbstractButton, QAbstractSpinBox)):
                return True
            current = current.parentWidget()
        return False

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not self._is_interactive_child(child):
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def moveEvent(self, event: QMoveEvent) -> None:
        super().moveEvent(event)
        self.position_changed.emit(self.x(), self.y())

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._allow_close:
            event.accept()
        else:
            event.ignore()
            self.exit_requested.emit()
