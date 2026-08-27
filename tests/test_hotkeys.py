from __future__ import annotations

import unittest

from pynput import keyboard

from autoclicker.hotkeys import GlobalHotkeys


class GlobalHotkeyTests(unittest.TestCase):
    def test_shortcuts_emit_once_until_key_release(self) -> None:
        hotkeys = GlobalHotkeys()
        events: list[str] = []
        hotkeys.select_requested.connect(lambda: events.append("select"))
        hotkeys.toggle_requested.connect(lambda: events.append("toggle"))
        hotkeys.visibility_requested.connect(lambda: events.append("visibility"))

        hotkeys._on_press(keyboard.Key.f7)
        hotkeys._on_press(keyboard.Key.f7)
        hotkeys._on_release(keyboard.Key.f7)
        hotkeys._on_press(keyboard.Key.f7)
        hotkeys._on_press(keyboard.Key.f8)
        hotkeys._on_press(keyboard.Key.f9)

        self.assertEqual(
            events,
            ["select", "select", "toggle", "visibility"],
        )


if __name__ == "__main__":
    unittest.main()
