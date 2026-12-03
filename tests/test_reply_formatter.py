"""Regression tests for natural Uzbek introductions and owner-status announcements."""
import unittest
from reply_formatter import compose_business_reply, owner_presence_sentence


class ReplyFormatterTests(unittest.TestCase):
    def test_gemini_repeats_greeting_with_status_first_chat(self):
        reply, saved = compose_business_reply(
            "Salom! Men Sirojning AI yordamchisiman. 😊 Sizga qanday yordam bera olaman?",
            first_contact=True, announce_status=True, status_text="Darsdaman",
        )
        self.assertEqual(reply.count("Assalomu alaykum"), 1)
        self.assertEqual(reply.count("Men Sirojning AI yordamchisiman"), 1)
        self.assertEqual(reply.count("Siroj hozir darsda"), 1)
        self.assertEqual(saved, "")
        self.assertIn("Xabaringizni shu yerga yozib qoldiring", reply)

    def test_new_status_after_conversation_started(self):
        reply, saved = compose_business_reply(
            "Hozir darsdalar. Xabaringiz bo‘lsa, yozib qoldirishingiz mumkin.",
            first_contact=False, announce_status=True, status_text="Darsdaman",
        )
        self.assertNotIn("Assalomu alaykum", reply)
        self.assertEqual(reply.count("darsda"), 1)
        self.assertNotIn("Hozir darsdalar", reply)
        self.assertEqual(saved, "")

    def test_no_status_first_reply_has_one_intro(self):
        reply, saved = compose_business_reply(
            "Assalomu alaykum! Men Sirojning AI yordamchisiman. Sizga qanday yordam bera olaman?",
            True, False, None,
        )
        self.assertEqual(reply.count("Assalomu alaykum"), 1)
        self.assertEqual(reply.count("Men Sirojning AI yordamchisiman"), 1)
        self.assertEqual(saved, "")

    def test_preserves_actual_helpful_answer(self):
        reply, saved = compose_business_reply(
            "Salom! Men Sirojning AI yordamchisiman. Masalaning javobi 7.",
            True, False, None,
        )
        self.assertIn("Masalaning javobi 7", reply)
        self.assertEqual(saved, "Masalaning javobi 7.")

    def test_regular_followup_unchanged(self):
        reply, saved = compose_business_reply("Savolingizga javob: 25.", False, False, None)
        self.assertEqual(reply, saved)

    def test_preset_grammar(self):
        expected = {
            "Ish bilan bandman": "Siroj hozir ish bilan band.",
            "Darsdaman": "Siroj hozir darsda.",
        }
        for source, result in expected.items():
            with self.subTest(source=source):
                self.assertEqual(owner_presence_sentence(source), result)

    def test_custom_status_remains_quote_not_ai_instruction(self):
        reply, _ = compose_business_reply("Rahmat!", False, True, "Hozir kitob o'qiyapman")
        self.assertIn("«Hozir kitob o'qiyapman»", reply)

    def test_va_alaykum_greeting_not_double(self):
        reply, _ = compose_business_reply("Va alaykum assalom! Men Sirojning AI yordamchisiman. 😊", True, False, None)
        self.assertEqual(reply.count("Assalomu alaykum"), 1)
        self.assertNotIn("Va alaykum", reply)


    def test_language_detection(self):
        from reply_formatter import detect_language
        cases = {
            "Salom, qalaysiz?": "uz", "Bugun dars bormi?": "uz", "Мен ўзбекман": "uz",
            "Привет, где Сиродж?": "ru", "Когда он будет на связи?": "ru",
            "Hello, where is Siroj?": "en", "Can you help me please": "en",
            "": "uz", "123": "uz", "o'qituvchi": "uz",
        }
        for text, lang in cases.items():
            with self.subTest(text=text):
                self.assertEqual(detect_language(text), lang)

    def test_russian_and_english_first_contact(self):
        ru, _ = compose_business_reply("Конечно, помогу.", True, True, "Darsdaman", lang="ru")
        self.assertIn("Здравствуйте", ru)
        self.assertIn("Сиродж сейчас на занятиях.", ru)
        self.assertNotIn("Assalomu", ru)
        en, _ = compose_business_reply("Sure.", True, True, "Ish bilan bandman", lang="en")
        self.assertIn("Hello! I'm Siroj's AI assistant.", en)
        self.assertIn("Siroj is busy with work right now.", en)

    def test_english_model_greeting_not_duplicated(self):
        reply, saved = compose_business_reply(
            "Hello! I'm Siroj's AI assistant. How can I help you?", True, False, None, lang="en")
        self.assertEqual(reply.count("I'm Siroj's AI assistant"), 1)
        self.assertEqual(saved, "")

    def test_custom_status_localised(self):
        ru, _ = compose_business_reply("Ок.", False, True, "Читаю книгу", lang="ru")
        self.assertIn("«Читаю книгу»", ru)
        en, _ = compose_business_reply("Ok.", False, True, "Reading", lang="en")
        self.assertIn("“Reading”", en)

    def test_tech_messages_all_languages(self):
        from reply_formatter import MESSAGES, msg
        for key in MESSAGES:
            for lang in ("uz", "ru", "en"):
                self.assertTrue(msg(key, lang, mb=10, n=1))


if __name__ == "__main__":
    unittest.main()