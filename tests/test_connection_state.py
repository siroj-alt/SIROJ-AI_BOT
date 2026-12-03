"""Business ulanish ruxsatini baholash (eski va yangi Bot API maydonlari)."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

SRC = (Path(__file__).resolve().parents[1] / "main.py").read_text()
_fn = next(n for n in ast.parse(SRC).body if isinstance(n, ast.FunctionDef) and n.name == "connection_reply_state")
_ns: dict = {}
exec(compile(ast.Module([_fn], []), "main.py", "exec"), _ns)
state = _ns["connection_reply_state"]


class ConnectionStateTests(unittest.TestCase):
    def test_new_rights_allow(self):
        self.assertTrue(state(NS(user=NS(id=5), is_enabled=True, rights=NS(can_reply=True)), 5)[0])

    def test_new_rights_deny(self):
        self.assertFalse(state(NS(user=NS(id=5), is_enabled=True, rights=NS(can_reply=False)), 5)[0])

    def test_old_field(self):
        self.assertTrue(state(NS(user=NS(id=5), is_enabled=True, can_reply=True), 5)[0])
        self.assertFalse(state(NS(user=NS(id=5), is_enabled=True, can_reply=False), 5)[0])

    def test_unknown_rights_tries_to_reply(self):
        self.assertTrue(state(NS(user=NS(id=5), is_enabled=True), 5)[0])

    def test_wrong_owner_or_disabled(self):
        self.assertFalse(state(NS(user=NS(id=6), is_enabled=True, rights=NS(can_reply=True)), 5)[0])
        self.assertFalse(state(NS(user=NS(id=5), is_enabled=False, rights=NS(can_reply=True)), 5)[0])


if __name__ == "__main__":
    unittest.main()
