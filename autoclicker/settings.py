from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class AppSettings:
    cps: int = 10
    window_position: tuple[int, int] = (16, 16)
    always_on_top: bool = True


def default_config_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "config.json"
    return Path(__file__).resolve().parents[1] / "config.json"


class SettingsStore:
    MIN_CPS = 1
    MAX_CPS = 100

    def __init__(self, path: Path | None = None) -> None:
        self.path = path if path is not None else default_config_path()

    def load(self) -> AppSettings:
        defaults = AppSettings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return defaults

        if not isinstance(raw, dict):
            return defaults

        cps = self._parse_cps(raw.get("cps"), defaults.cps)
        position = self._parse_position(
            raw.get("window_position"), defaults.window_position
        )
        always_on_top = raw.get("always_on_top", defaults.always_on_top)
        if not isinstance(always_on_top, bool):
            always_on_top = defaults.always_on_top

        return AppSettings(
            cps=cps,
            window_position=position,
            always_on_top=always_on_top,
        )

    def save(self, settings: AppSettings) -> bool:
        data = {
            "cps": self._parse_cps(settings.cps, AppSettings().cps),
            "window_position": {
                "x": int(settings.window_position[0]),
                "y": int(settings.window_position[1]),
            },
            "always_on_top": bool(settings.always_on_top),
        }
        temporary_path = self.path.with_suffix(self.path.suffix + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path.write_text(
                json.dumps(data, indent=2) + "\n",
                encoding="utf-8",
            )
            os.replace(temporary_path, self.path)
        except OSError:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
            return False
        return True

    @classmethod
    def _parse_cps(cls, value: Any, fallback: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            return fallback
        return value if cls.MIN_CPS <= value <= cls.MAX_CPS else fallback

    @staticmethod
    def _parse_position(
        value: Any, fallback: tuple[int, int]
    ) -> tuple[int, int]:
        if not isinstance(value, dict):
            return fallback
        x = value.get("x")
        y = value.get("y")
        if (
            isinstance(x, bool)
            or isinstance(y, bool)
            or not isinstance(x, int)
            or not isinstance(y, int)
        ):
            return fallback
        return (x, y)
