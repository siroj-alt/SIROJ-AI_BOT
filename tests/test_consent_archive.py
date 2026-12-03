import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as Obj

from consent_archive import ConsentArchive, ARCHIVE_TTL_SECONDS, extract_message


def make_message(user_id=1234, text='Old text', message_id=1, photo=None,
                 protected=False, ephemeral=False):
    return Obj(
        business_connection_id='biz1', chat=Obj(id=user_id), message_id=message_id,
        from_user=Obj(id=user_id, is_bot=False, full_name='Ali', username='ali_uz'),
        sender_business_bot=None, has_protected_content=protected,
        self_destruct_type='view-once' if ephemeral else None, ttl_seconds=None,
        text=text, caption=None,
        photo=[Obj(file_id=photo)] if photo else None,
        video=None, document=None, audio=None, voice=None, animation=None, video_note=None,
    )


class ConsentArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = ConsentArchive(str(Path(self.tmp.name) / 'store.db'))

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_is_no_consent_no_snapshot(self):
        self.assertFalse(self.db.capture(make_message()))
        self.assertIsNone(self.db.get('biz1', 1234, 1))

    def test_capture_original_and_return_it_after_delete(self):
        self.db.grant(1234)
        self.assertTrue(self.db.capture(make_message()))
        old = self.db.get('biz1', 1234, 1)
        self.assertEqual(old.text, 'Old text')
        deleted = self.db.pop_deleted('biz1', 1234, [1])
        self.assertEqual(len(deleted), 1)
        self.assertEqual(deleted[0].text, 'Old text')
        self.assertIsNone(self.db.get('biz1', 1234, 1))

    def test_photo_file_id_only_not_image_binary(self):
        self.db.grant(1234)
        self.db.capture(make_message(text='', photo='photo-id-123'))
        s = self.db.get('biz1', 1234, 1)
        self.assertEqual(s.media_kind, 'photo')
        self.assertEqual(s.media_file_id, 'photo-id-123')

    def test_revoke_removes_all_cached_messages(self):
        self.db.grant(1234)
        self.db.capture(make_message())
        self.db.revoke(1234)
        self.assertFalse(self.db.is_consented(1234))
        self.assertIsNone(self.db.get('biz1', 1234, 1))
        self.assertFalse(self.db.capture(make_message()))

    def test_protected_and_view_once_never_cached(self):
        self.db.grant(1234)
        self.assertFalse(self.db.capture(make_message(protected=True, message_id=2, photo='f')))
        self.assertFalse(self.db.capture(make_message(ephemeral=True, message_id=3, photo='f')))

    def test_message_captured_before_consent_is_not_resurrected(self):
        self.assertFalse(self.db.capture(make_message(message_id=1)))
        self.db.grant(1234)
        self.assertIsNone(self.db.get('biz1', 1234, 1))

    def test_expired_message_removed(self):
        self.db.grant(1234)
        self.db.capture(make_message())
        with self.db._db() as c:
            c.execute('UPDATE archive_messages SET expires_at=?', (time.time()-1,))
        self.assertIsNone(self.db.get('biz1', 1234, 1))

    def test_only_100_latest_retained(self):
        self.db.grant(1234)
        for i in range(1, 103):
            self.db.capture(make_message(message_id=i))
        with self.db._db() as c:
            count=c.execute('SELECT count(*) FROM archive_messages').fetchone()[0]
        self.assertEqual(count, 100)

    def test_mixed_users_only_consented_saved(self):
        self.db.grant(1234)
        self.assertFalse(self.db.capture(make_message(user_id=444, message_id=8)))
        self.db.capture(make_message(user_id=1234, message_id=8))
        self.assertEqual([r.sender_id for r in self.db.pop_deleted('biz1',1234,[8])],[1234])


if __name__ == '__main__':
    unittest.main()