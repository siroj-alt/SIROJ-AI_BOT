"""Deployment contract tests: stops an accidental return of 30-minute pauses."""
from pathlib import Path
import ast
import unittest

MAIN = Path(__file__).resolve().parents[1] / "main.py"


class ControlsContractTests(unittest.TestCase):
    def test_incoming_business_message_has_no_old_takeover_pause(self):
        tree = ast.parse(MAIN.read_text())
        assistant = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Assistant")
        handler = next(n for n in assistant.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "business_message")
        code = ast.get_source_segment(MAIN.read_text(), handler)
        self.assertNotIn(".in_takeover(", code)
        self.assertNotIn(".set_takeover(", code)
        self.assertIn("self.store.is_enabled()", code)

    def test_owner_menu_shows_only_core_commands(self):
        src = MAIN.read_text()
        self.assertIn('.post_init(register_owner_menu)', src)
        self.assertIn('BotCommandScopeChat(chat_id=settings.owner_id)', src)
        self.assertIn('menu_button=MenuButtonCommands()', src)
        for command in ('holat', 'on', 'off', 'clear', 'status'):
            self.assertIn(f'BotCommand("{command}",', src)
        self.assertNotIn('BotCommand("resume",', src)
        self.assertNotIn('BotCommand("holatochir",', src)
        self.assertIn('callback_data="sai:memory_confirm"', src)
        self.assertIn('self.store.clear_all_history()', src)

    def test_preset_buttons_and_callback_are_active(self):
        source = MAIN.read_text()
        self.assertIn("CallbackQueryHandler(assistant.status_button", source)
        self.assertIn('"callback_query"', source)
        for key in ['"busy"', '"class"']:
            self.assertIn(key, source)
        self.assertIn('query.from_user.id != self.settings.owner_id', source)
        self.assertIn('context.user_data["sai_waiting_status"] = True', source)
        self.assertIn('self.store.set_owner_status(text, 2 * 3600)', source)


if __name__ == "__main__":
    unittest.main()