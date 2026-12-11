"""Unit tests for demo_app functional behavior."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from demo_app.app import (
    find_user_by_name,
    get_record_idor,
    init_db,
    render_greeting,
    save_uploaded_file,
)


class DemoAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.db")
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_find_user_valid(self) -> None:
        row = find_user_by_name(self.db_path, "alice")
        self.assertIsNotNone(row)
        self.assertEqual(row[1], "alice")

    def test_render_greeting_contains_name(self) -> None:
        html_out = render_greeting("Alice")
        self.assertIn("Alice", html_out)

    def test_get_record_own_user(self) -> None:
        row = get_record_idor(self.db_path, record_id=1, current_user_id=1)
        self.assertIsNotNone(row)
        self.assertEqual(row[1], "alice")

    def test_save_uploaded_file_normal(self) -> None:
        out_path = save_uploaded_file(self.tmp.name, "hello.txt", b"hello")
        self.assertTrue(Path(out_path).exists())


if __name__ == "__main__":
    unittest.main()
