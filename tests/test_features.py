import io
import time
import unittest
from datetime import datetime

from pptx import Presentation
from pptx.util import Inches

import doc_editor as de
import features as f
from storage import Store, UZ_TIMEZONE
import tempfile
import os


class MarkerTests(unittest.TestCase):
    def test_markers_are_stripped_and_returned(self):
        clean, urgent, lead = f.parse_markers(
            "Xabaringiz Sirojga yetkaziladi.\n[[MUHIM: to'lov muddati ertaga]]\n[[LEAD: Ali, 901234567, kurs]]")
        self.assertEqual(clean, "Xabaringiz Sirojga yetkaziladi.")
        self.assertEqual(urgent, "to'lov muddati ertaga")
        self.assertEqual(lead, "Ali, 901234567, kurs")

    def test_dangling_marker_removed(self):
        clean, urgent, lead = f.parse_markers("Salom [[MUHIM: yarim qol")
        self.assertEqual(clean, "Salom")
        self.assertEqual((urgent, lead), ("", ""))

    def test_plain_text_untouched(self):
        self.assertEqual(f.parse_markers("Oddiy matn [1]"), ("Oddiy matn [1]", "", ""))


class ScheduleTests(unittest.TestCase):
    def test_parse_days(self):
        self.assertEqual(f.parse_days("du-ju"), [0, 1, 2, 3, 4])
        self.assertEqual(f.parse_days("du,ch"), [0, 2])
        self.assertEqual(f.parse_days("har"), list(range(7)))
        with self.assertRaises(ValueError):
            f.parse_days("xx")

    def test_time_range_validation(self):
        self.assertEqual(f.parse_time_range("09:00-13:30"), (540, 810))
        for bad in ("13:00-09:00", "9-13", "25:00-26:00"):
            with self.assertRaises(ValueError):
                f.parse_time_range(bad)

    def test_schedule_status_active_and_inactive(self):
        rule = f.make_rule("dars", "du-ju", "09:00-13:00")
        monday_10 = datetime(2026, 12, 7, 10, 0, tzinfo=UZ_TIMEZONE).timestamp()  # dushanba
        monday_14 = datetime(2026, 12, 7, 14, 0, tzinfo=UZ_TIMEZONE).timestamp()
        sunday_10 = datetime(2026, 12, 6, 10, 0, tzinfo=UZ_TIMEZONE).timestamp()
        got = f.schedule_status([rule], monday_10)
        self.assertEqual(got[1], "Darsdaman")
        self.assertGreater(got[2], monday_10)
        self.assertEqual(got[0], f.schedule_status([rule], monday_10 + 600)[0])  # versiya barqaror
        self.assertIsNone(f.schedule_status([rule], monday_14))
        self.assertIsNone(f.schedule_status([rule], sunday_10))

    def test_load_rules_ignores_garbage(self):
        self.assertEqual(f.load_rules("not json"), [])
        self.assertEqual(f.load_rules('[{"preset":"x"}]'), [])


class MiscTests(unittest.TestCase):
    def test_urls_and_youtube(self):
        urls = f.extract_urls("Mana https://youtu.be/abc123, va https://example.com/a?b=1.")
        self.assertEqual(urls, ["https://youtu.be/abc123", "https://example.com/a?b=1"])
        self.assertTrue(f.is_youtube(urls[0]))
        self.assertFalse(f.is_youtube(urls[1]))

    def test_file_intent(self):
        self.assertTrue(f.wants_new_file("Buni Word ga o'tkaz"))
        self.assertTrue(f.wants_new_file("сделай в файле эксель"))
        self.assertFalse(f.wants_new_file("Salom, ishlar qalay?"))

    def test_knowledge_instruction_wraps_data(self):
        text = f.knowledge_instruction("Narx: 100", "Aliga ayt")
        self.assertIn("<baza>", text)
        self.assertIn("<eslatmalar>", text)
        self.assertEqual(f.knowledge_instruction("", ""), "")

    def test_digest(self):
        now = time.time()
        entries = [
            {"ts": now, "chat_id": 1, "name": "Ali", "snippet": "salom", "urgent": "", "lead": ""},
            {"ts": now, "chat_id": 1, "name": "Ali", "snippet": "to'lov qachon?", "urgent": "to'lov", "lead": ""},
            {"ts": now, "chat_id": 2, "name": "Vali", "snippet": "kurs", "urgent": "", "lead": "Vali, 90, kurs"},
        ]
        text = f.build_digest(entries, "Xulosa")
        self.assertIn("Xabarlar: 3 ta, suhbatdoshlar: 2 ta", text)
        self.assertIn("Muhim", text)
        self.assertIn("Yangi mijoz", text)
        self.assertEqual(f.build_digest([], "x"), "")


class StoreFeatureTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = Store(os.path.join(self.dir.name, "t.db"))

    def tearDown(self):
        self.dir.cleanup()

    def test_contacts_group_block(self):
        c = self.store.upsert_contact(5, "Ali", "ali")
        self.assertEqual(c["msg_count"], 1)
        self.store.upsert_contact(5, "Ali", "ali")
        self.assertEqual(self.store.get_contact(5)["msg_count"], 2)
        self.assertTrue(self.store.set_contact_group(5, "mijoz"))
        self.assertTrue(self.store.set_contact_blocked(5, True))
        c = self.store.get_contact(5)
        self.assertEqual((c["grp"], c["blocked"]), ("mijoz", True))
        self.assertFalse(self.store.set_contact_group(99, "dost"))
        self.assertEqual(len(self.store.list_contacts()), 1)

    def test_notes_capacity(self):
        self.assertTrue(self.store.append_note("kb", "Narx 100", 30))
        self.assertTrue(self.store.append_note("kb", "Manzil Toshkent", 30))
        self.assertFalse(self.store.append_note("kb", "Bu qator sig'maydi albatta", 30))
        self.assertEqual(self.store.get_setting("kb"), "Narx 100\nManzil Toshkent")

    def test_inbox_log(self):
        i = self.store.log_inbox(5, "Ali", "salom  dunyo")
        self.store.mark_inbox(i, "to'lov", "")
        rows = self.store.inbox_since(time.time() - 60)
        self.assertEqual(rows[0]["snippet"], "salom dunyo")
        self.assertEqual(rows[0]["urgent"], "to'lov")
        self.assertEqual(len(self.store.daily_reply_counts(7)), 7)


def make_pptx() -> bytes:
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[1])
    s1.shapes.title.text = "Kirish"
    s1.placeholders[1].text = "Birinchi punkt"
    s2 = prs.slides.add_slide(prs.slide_layouts[1])
    s2.shapes.title.text = "Natija"
    s2.placeholders[1].text = "Xulosa 100"
    tb = s2.shapes.add_table(2, 2, Inches(1), Inches(4), Inches(4), Inches(1)).table
    tb.cell(0, 0).text = "A"
    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


class PptxTests(unittest.TestCase):
    def test_describe_and_edit(self):
        data = make_pptx()
        text = de.describe_pptx(data)
        self.assertIn("S0 H0: Kirish", text)
        new, ok, bad, errors = de.apply_ops(data, "pptx", [
            {"op": "replace_text", "find": "100", "replace": "250"},
            {"op": "set_shape_text", "slide": 0, "shape": 0, "text": "Yangi sarlavha"},
            {"op": "add_slide", "title": "Oxirgi", "bullets": ["bir", "ikki"]},
            {"op": "set_table_cell", "slide": 1, "shape": 2, "row": 1, "col": 1, "text": "Z"},
            {"op": "delete_slide", "slide": 0},
        ])
        self.assertEqual((ok, bad), (5, 0), errors)
        prs = Presentation(io.BytesIO(new))
        self.assertEqual(len(prs.slides), 2)
        texts = [sh.text_frame.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame]
        self.assertIn("Xulosa 250", texts)
        self.assertIn("Oxirgi", texts)

    def test_cannot_delete_last_slide_and_bad_index(self):
        data = make_pptx()
        _, ok, bad, _ = de.apply_ops(data, "pptx", [
            {"op": "delete_slide", "slide": 0}, {"op": "delete_slide", "slide": 1},
            {"op": "set_shape_text", "slide": 9, "shape": 0, "text": "x"},
        ])
        self.assertEqual((ok, bad), (1, 2))

    def test_bad_zip_is_editerror(self):
        with self.assertRaises(de.EditError):
            de.apply_ops(b"not a zip", "docx", [])


class BuilderTests(unittest.TestCase):
    def test_build_docx_and_xlsx(self):
        from docx import Document
        from openpyxl import load_workbook
        data = de._build_docx({"blocks": [
            {"type": "heading", "level": 1, "text": "Ariza"},
            {"type": "paragraph", "text": "Hurmatli rahbar"},
            {"type": "bullets", "items": ["a", "b"]},
            {"type": "table", "header": True, "rows": [["Nom", "Soni"], ["Olma", "5"]]},
            {"type": "junk"},
        ]})
        doc = Document(io.BytesIO(data))
        self.assertEqual(doc.paragraphs[0].text, "Ariza")
        self.assertEqual(doc.tables[0].cell(1, 0).text, "Olma")
        data = de._build_xlsx({"sheets": [{"name": "A/B", "header": True, "rows": [["Nom", "Narx"], ["Olma", 10]]}]})
        wb = load_workbook(io.BytesIO(data))
        self.assertEqual(wb.sheetnames, ["A B"])
        self.assertTrue(wb["A B"]["A1"].font.bold)
        with self.assertRaises(de.EditError):
            de._build_docx({"blocks": []})


if __name__ == "__main__":
    unittest.main()
