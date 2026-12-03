import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from storage import Store, UZ_TIMEZONE, shorten, uzbekistan_day_start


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

    def test_resume_all_takeovers(self):
        self.store.set_takeover("business", 10, 120)
        self.store.set_takeover("business", 11, 120)
        self.assertEqual(self.store.resume_takeovers(), 2)
        self.assertFalse(self.store.in_takeover("business", 10))
        self.assertFalse(self.store.in_takeover("business", 11))
        self.assertEqual(self.store.resume_takeovers(), 0)

    def test_resume_only_specific_chat(self):
        self.store.set_takeover("business", 10, 120)
        self.store.set_takeover("business", 11, 120)
        self.store.set_takeover("other_connection", 10, 120)
        self.assertEqual(self.store.resume_takeovers(10), 2)
        self.assertFalse(self.store.in_takeover("business", 10))
        self.assertFalse(self.store.in_takeover("other_connection", 10))
        self.assertTrue(self.store.in_takeover("business", 11))

    def test_owner_status_expires_and_clears(self):
        self.assertIsNone(self.store.get_owner_status())
        self.store.set_owner_status("Ish bilan bandman", 3600)
        status = self.store.get_owner_status()
        self.assertEqual(status[1], "Ish bilan bandman")
        self.assertFalse(self.store.status_announced("business", 10, status[0]))
        self.store.mark_status_announced("business", 10, status[0])
        self.assertTrue(self.store.status_announced("business", 10, status[0]))
        self.assertFalse(self.store.status_announced("business", 11, status[0]))
        self.store.clear_owner_status()
        self.assertIsNone(self.store.get_owner_status())

    def test_status_changed_reannounces(self):
        self.store.set_owner_status("Bandman", 600)
        first = self.store.get_owner_status()[0]
        self.store.mark_status_announced("business", 10, first)
        self.store.set_owner_status("Darsdaman", 3600)
        new = self.store.get_owner_status()
        self.assertNotEqual(first, new[0])
        self.assertEqual(new[1], "Darsdaman")
        self.assertFalse(self.store.status_announced("business", 10, new[0]))

    def test_status_invalid_duration_or_length(self):
        with self.assertRaises(ValueError):
            self.store.set_owner_status("Hozir bandman", 60)
        with self.assertRaises(ValueError):
            self.store.set_owner_status("x" * 161, 600)

    def test_status_expires_without_relying_on_timer(self):
        self.store.set_owner_status("Bandman", 600)
        with self.store._db() as db:
            db.execute("UPDATE owner_status SET expires_at=0 WHERE id=1")
        self.assertIsNone(self.store.get_owner_status())

    def test_limits(self):
        self.assertTrue(self.store.reserve_reply("business", 10, per_chat_hour=1, daily=2))
        self.assertFalse(self.store.reserve_reply("business", 10, per_chat_hour=1, daily=2))
        self.assertTrue(self.store.reserve_reply("business", 11, per_chat_hour=1, daily=2))
        self.assertFalse(self.store.reserve_reply("business", 12, per_chat_hour=1, daily=2))

    def test_daily_count_is_calendar_day_in_tashkent(self):
        yesterday = datetime(2026, 11, 28, 23, 55, tzinfo=UZ_TIMEZONE).timestamp()
        today = datetime(2026, 11, 29, 1, 5, tzinfo=UZ_TIMEZONE).timestamp()
        later = datetime(2026, 11, 29, 1, 15, tzinfo=UZ_TIMEZONE).timestamp()
        with patch("storage.time.time", return_value=yesterday):
            for chat_id in range(8):
                self.assertTrue(self.store.reserve_reply("business", chat_id, 20, 250))
            self.assertEqual(self.store.today_count(), 8)

        with patch("storage.time.time", return_value=today):
            for chat_id in range(4):
                self.assertTrue(self.store.reserve_reply("business", chat_id, 20, 250))
            self.assertEqual(self.store.today_count(), 4)

        # 10 daqiqada kechagi so'rovlar 24 soatlik oynadan chiqsa ham
        # bugungi hisob kamaymaydi.
        with patch("storage.time.time", return_value=later):
            self.assertEqual(self.store.today_count(), 4)
            self.assertTrue(self.store.reserve_reply("business", 10, 20, 250))
            self.assertEqual(self.store.today_count(), 5)

    def test_daily_limit_resets_at_tashkent_midnight(self):
        before = datetime(2026, 11, 28, 23, 59, tzinfo=UZ_TIMEZONE).timestamp()
        after = datetime(2026, 11, 29, 0, 1, tzinfo=UZ_TIMEZONE).timestamp()
        self.assertEqual(uzbekistan_day_start(before),
                         datetime(2026, 11, 28, tzinfo=UZ_TIMEZONE).timestamp())
        with patch("storage.time.time", return_value=before):
            self.assertTrue(self.store.reserve_reply("business", 10, 20, 1))
            self.assertFalse(self.store.reserve_reply("business", 11, 20, 1))
        with patch("storage.time.time", return_value=after):
            self.assertEqual(self.store.today_count(), 0)
            self.assertTrue(self.store.reserve_reply("business", 12, 20, 1))
            self.assertEqual(self.store.today_count(), 1)

    def test_counter_survives_store_reopen_with_same_database(self):
        self.assertTrue(self.store.reserve_reply("business", 10, 20, 250))
        reopened = Store(self.store.db_path)
        self.assertEqual(reopened.today_count(), 1)

    def test_clear_all_history_removes_dialogs_but_preserves_status(self):
        self.store.save_exchange("business", 10, "salom", "javob")
        self.store.save_exchange("business", 11, "hey", "hi")
        self.store.set_owner_status("Bandman", 3600)
        self.assertEqual(self.store.clear_all_history(), 2)
        self.assertEqual(self.store.get_history("business", 10), [])
        self.assertEqual(self.store.get_history("business", 11), [])
        self.assertIsNotNone(self.store.get_owner_status())
        self.assertEqual(self.store.clear_all_history(), 0)

    def test_shorten(self):
        self.assertEqual(shorten("salom", 3), "sa…")


if __name__ == "__main__":
    unittest.main()
