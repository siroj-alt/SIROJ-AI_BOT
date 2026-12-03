"""Contract checks for consent-aware private change notifications."""
import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MAIN=(ROOT/'main.py').read_text(encoding='utf-8')
ARCHIVE=(ROOT/'consent_archive.py').read_text(encoding='utf-8')

class ChangeNoticeTests(unittest.TestCase):
    def test_syntax(self):
        ast.parse(MAIN)
        ast.parse(ARCHIVE)

    def test_business_updates_subscribed(self):
        self.assertIn('"edited_business_message"', MAIN)
        self.assertIn('"deleted_business_messages"', MAIN)
        self.assertIn('BusinessMessagesDeletedHandler(assistant.deleted_business_messages)', MAIN)
        self.assertIn('filters.UpdateType.EDITED_BUSINESS_MESSAGE', MAIN)

    def test_private_owner_dm_with_profile(self):
        self.assertIn('chat_id=self.settings.owner_id,', MAIN)
        self.assertIn('InlineKeyboardButton("Profilni ochish", url=url)', MAIN)
        self.assertIn('f"https://t.me/{username}"', MAIN)

    def test_content_sharing_requires_sender_consent(self):
        self.assertIn('consented = self.archive.is_consented(msg.from_user.id)', MAIN)
        self.assertIn('if old and consented:', MAIN)
        self.assertIn("Rozilik bilan oldindan saqlanmagan xabar: matn ko'rsatilmaydi", MAIN)
        self.assertIn('self.archive.pop_deleted(', MAIN)
        self.assertIn('if not self.archive.is_consented(old.sender_id):', MAIN)
        self.assertIn('def consent_confirm(', MAIN)
        self.assertIn('def consent_revoke(', MAIN)
        self.assertIn("BEGIN IMMEDIATE", ARCHIVE)

    def test_old_ai_history_cleared_after_edits_and_deletions(self):
        self.assertIn('self.store.clear_chat(msg.chat.id)', MAIN)
        self.assertIn('self.store.clear_chat(event.chat.id)', MAIN)

if __name__ == '__main__':
    unittest.main()