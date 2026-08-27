from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from autoclicker.settings import AppSettings, SettingsStore


class SettingsStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary_directory.name) / "config.json"
        self.store = SettingsStore(self.path)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_missing_empty_and_corrupt_files_use_defaults(self) -> None:
        self.assertEqual(self.store.load(), AppSettings())

        self.path.write_text("", encoding="utf-8")
        self.assertEqual(self.store.load(), AppSettings())

        self.path.write_text("{broken", encoding="utf-8")
        self.assertEqual(self.store.load(), AppSettings())

    def test_invalid_fields_fall_back_independently(self) -> None:
        self.path.write_text(
            json.dumps(
                {
                    "cps": 500,
                    "window_position": {"x": -1200, "y": 35},
                    "always_on_top": "yes",
                }
            ),
            encoding="utf-8",
        )
        settings = self.store.load()
        self.assertEqual(settings.cps, 10)
        self.assertEqual(settings.window_position, (-1200, 35))
        self.assertTrue(settings.always_on_top)

    def test_round_trip(self) -> None:
        expected = AppSettings(
            cps=73,
            window_position=(-850, 120),
            always_on_top=False,
        )
        self.assertTrue(self.store.save(expected))
        self.assertEqual(self.store.load(), expected)


if __name__ == "__main__":
    unittest.main()
