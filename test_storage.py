import tempfile
import unittest
from pathlib import Path

from storage import Store, shorten


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(str(Path(self.temp.name) / "db.sqlite"))

    def tearDown(self):
        self.temp.cleanup()

    def test_enabled_switch(self):
        self.assertTrue(self.store.is_enabled())
        self.store.set_enabled(False)
        self.assertFalse(self.store.is_enabled())
        self.store.set_enabled(True)
        self.assertTrue(self.store.is_enabled())

    def test_dialog_history_is_separate(self):
        self.store.save_exchange("business", 10, "Salom", "Assalom")
        self.assertEqual(self.store.get_history("business", 10)[0]["content"], "Salom")
        self.assertEqual(self.store.get_history("business", 11), [])

    def test_takeover(self):
        self.store.set_takeover("business", 10, 120)
        self.assertTrue(self.store.in_takeover("business", 10))
        self.assertFalse(self.store.in_takeover("business", 11))

    def test_limits(self):
        self.assertTrue(self.store.reserve_reply("business", 10, per_chat_hour=1, daily=2))
        self.assertFalse(self.store.reserve_reply("business", 10, per_chat_hour=1, daily=2))
        self.assertTrue(self.store.reserve_reply("business", 11, per_chat_hour=1, daily=2))
        self.assertFalse(self.store.reserve_reply("business", 12, per_chat_hour=1, daily=2))

    def test_shorten(self):
        self.assertEqual(shorten("salom", 3), "sa…")


if __name__ == "__main__":
    unittest.main()
