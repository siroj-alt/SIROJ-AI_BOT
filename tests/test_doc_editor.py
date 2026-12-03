import asyncio
import io
import unittest
import zipfile

from docx import Document
from openpyxl import Workbook, load_workbook

try:  # sandbox/CI'da google-genai bo'lmasa, faqat kerakli qismini soxta qilamiz
    import google.genai  # noqa: F401
except ImportError:
    import sys
    import types as _t
    google = sys.modules.setdefault("google", _t.ModuleType("google"))
    genai = _t.ModuleType("google.genai")
    fake_types = _t.ModuleType("google.genai.types")
    for _name in ("Content", "Part", "GenerateContentConfig"):
        setattr(fake_types, _name, type(_name, (), {
            "__init__": lambda self, *a, **k: None,
            "from_text": classmethod(lambda cls, **k: cls()),
        }))
    genai.types = fake_types
    google.genai = genai
    sys.modules["google.genai"] = genai
    sys.modules["google.genai.types"] = fake_types

import doc_editor as de


def make_docx() -> bytes:
    doc = Document()
    doc.add_paragraph("Salom Ali")
    p = doc.add_paragraph()
    p.add_run("Narx: ").bold = True
    p.add_run("100 so'm")
    doc.add_paragraph("O'chiriladigan qator")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Nom"
    table.cell(0, 1).text = "Soni"
    table.cell(1, 0).text = "Olma"
    table.cell(1, 1).text = "5"
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def make_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Varaq1"
    ws["A1"] = "Nom"
    ws["B1"] = "Narx"
    ws["A2"] = "Olma"
    ws["B2"] = 10
    ws["A3"] = "Nok"
    ws["B3"] = 20
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


class DocxTests(unittest.TestCase):
    def test_describe_lists_paragraphs_and_tables(self):
        text = de.describe_docx(make_docx())
        self.assertIn("P0: Salom Ali", text)
        self.assertIn("T0 R1: C0=Olma | C1=5", text)

    def test_replace_keeps_run_formatting_and_hits_tables(self):
        new, ok, bad, _ = de.apply_ops(make_docx(), "docx", [
            {"op": "replace_text", "find": "100", "replace": "250"},
            {"op": "replace_text", "find": "Olma", "replace": "Anor"},
        ])
        self.assertEqual((ok, bad), (2, 0))
        doc = Document(io.BytesIO(new))
        self.assertEqual(doc.paragraphs[1].text, "Narx: 250 so'm")
        self.assertTrue(doc.paragraphs[1].runs[0].bold)
        self.assertEqual(doc.tables[0].cell(1, 0).text, "Anor")

    def test_structure_ops(self):
        new, ok, bad, _ = de.apply_ops(make_docx(), "docx", [
            {"op": "delete_paragraph", "index": 2},
            {"op": "insert_paragraph_after", "index": 0, "text": "Yangi"},
            {"op": "append_paragraph", "text": "Oxirgi"},
            {"op": "set_table_cell", "table": 0, "row": 1, "col": 1, "text": "9"},
            {"op": "add_table_row", "table": 0, "values": ["Uzum", "3"]},
            {"op": "format_paragraph", "index": 0, "bold": True, "align": "center"},
        ])
        self.assertEqual((ok, bad), (6, 0))
        doc = Document(io.BytesIO(new))
        texts = [p.text for p in doc.paragraphs]
        self.assertEqual(texts[:2], ["Salom Ali", "Yangi"])
        self.assertNotIn("O'chiriladigan qator", texts)
        self.assertEqual(texts[-1], "Oxirgi")
        self.assertEqual(doc.tables[0].cell(1, 1).text, "9")
        self.assertEqual(doc.tables[0].rows[2].cells[0].text, "Uzum")

    def test_bad_ops_counted_not_fatal(self):
        new, ok, bad, errors = de.apply_ops(make_docx(), "docx", [
            {"op": "replace_text", "find": "yo'q matn", "replace": "x"},
            {"op": "set_paragraph", "index": 99, "text": "x"},
            {"op": "nonsense"},
            {"op": "set_paragraph", "index": 0, "text": "OK"},
        ])
        self.assertEqual((ok, bad), (1, 3))
        self.assertEqual(len(errors), 3)
        self.assertEqual(Document(io.BytesIO(new)).paragraphs[0].text, "OK")


class XlsxTests(unittest.TestCase):
    def test_describe(self):
        text = de.describe_xlsx(make_xlsx())
        self.assertIn("Varaq1", text)
        self.assertIn("B2=10", text)

    def test_cell_and_row_ops(self):
        new, ok, bad, _ = de.apply_ops(make_xlsx(), "xlsx", [
            {"op": "set_cell", "sheet": "Varaq1", "cell": "B2", "value": 15},
            {"op": "set_cell", "sheet": "Varaq1", "cell": "B4", "value": "=SUM(B2:B3)"},
            {"op": "append_row", "sheet": "Varaq1", "values": ["Uzum", 7]},
            {"op": "format_range", "sheet": "Varaq1", "range": "A1:B1", "bold": True, "fill_color": "FFFF00"},
            {"op": "add_sheet", "name": "Yangi"},
            {"op": "delete_rows", "sheet": "Varaq1", "index": 3, "count": 1},
        ])
        self.assertEqual((ok, bad), (6, 0))
        wb = load_workbook(io.BytesIO(new))
        ws = wb["Varaq1"]
        self.assertEqual(ws["B2"].value, 15)
        self.assertTrue(ws["A1"].font.bold)
        self.assertIn("Yangi", wb.sheetnames)

    def test_invalid_inputs_are_rejected(self):
        _, ok, bad, _ = de.apply_ops(make_xlsx(), "xlsx", [
            {"op": "set_cell", "sheet": "Yo'q", "cell": "A1", "value": 1},
            {"op": "set_cell", "sheet": "Varaq1", "cell": "ZZZZ9999999", "value": 1},
            {"op": "clear_range", "sheet": "Varaq1", "range": "A1:ZZ99999"},
            {"op": "format_range", "sheet": "Varaq1", "range": "A1", "fill_color": "not-a-color"},
            {"op": "delete_sheet", "sheet": "Varaq1"},
        ])
        self.assertEqual((ok, bad), (0, 5))

    def test_charts_are_refused(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(make_xlsx())) as src, zipfile.ZipFile(buf, "w") as dst:
            for item in src.infolist():
                dst.writestr(item, src.read(item))
            dst.writestr("xl/charts/chart1.xml", "<c/>")
        with self.assertRaises(de.EditError):
            de.apply_ops(buf.getvalue(), "xlsx", [{"op": "set_cell", "sheet": "Varaq1", "cell": "A1", "value": 1}])


class PlanTests(unittest.TestCase):
    def test_parse_plan_handles_fences_and_noise(self):
        self.assertEqual(de.parse_plan('```json\n{"ops":[],"reply":"x"}\n```')["reply"], "x")
        self.assertEqual(de.parse_plan('Mana: {"ops":[],"reply":"y"} tamom')["reply"], "y")
        with self.assertRaises(de.EditError):
            de.parse_plan("hech narsa")

    def test_too_many_ops_and_kind(self):
        with self.assertRaises(de.EditError):
            de.apply_ops(make_docx(), "docx", [{"op": "append_paragraph", "text": "x"}] * (de.MAX_OPS + 1))
        with self.assertRaises(de.EditError):
            de.apply_ops(b"", "odt", [])

    def test_output_filename_is_clean(self):
        self.assertEqual(de.output_filename("hisobot (1).docx", "docx"), "hisobot 1_edited.docx")
        self.assertEqual(de.output_filename("a/b&c#.xlsx", "xlsx"), "bc_edited.xlsx")


class FakeModels:
    def __init__(self, text):
        self.texts = list(text) if isinstance(text, (list, tuple)) else [text]
        self.calls = 0

    async def generate_content(self, **kwargs):
        class R:
            pass
        r = R()
        r.text = self.texts[min(self.calls, len(self.texts) - 1)]
        self.calls += 1
        return r


class FakeAI:
    def __init__(self, text):
        class Aio:
            pass
        self.aio = Aio()
        self.aio.models = FakeModels(text)


class EditDocumentTests(unittest.TestCase):
    def run_edit(self, reply_json, data, kind):
        return asyncio.run(de.edit_document(FakeAI(reply_json), "m", data, kind, "hujjat.docx", "narxni 250 qil", "uz"))

    def test_edit_returns_file(self):
        res = self.run_edit('{"ops":[{"op":"replace_text","find":"100","replace":"250"}],"reply":"Narx 250 qilindi."}',
                            make_docx(), "docx")
        self.assertEqual(res.reply, "Narx 250 qilindi.")
        self.assertEqual(res.filename, "hujjat_edited.docx")
        self.assertIn("250", Document(io.BytesIO(res.data)).paragraphs[1].text)

    def test_question_returns_text_only(self):
        res = self.run_edit('{"ops":[],"reply":"Hujjatda 3 qator bor."}', make_docx(), "docx")
        self.assertIsNone(res.data)
        self.assertEqual(res.reply, "Hujjatda 3 qator bor.")

    def test_model_gets_one_retry_after_failed_ops(self):
        bad = '{"ops":[{"op":"replace_text","find":"yo\'q","replace":"x"}],"reply":"ok"}'
        good = '{"ops":[{"op":"replace_text","find":"100","replace":"250"}],"reply":"Tuzatildi."}'
        ai = FakeAI([bad, good])
        res = asyncio.run(de.edit_document(ai, "m", make_docx(), "docx", "h.docx", "narx", "uz"))
        self.assertEqual(ai.aio.models.calls, 2)
        self.assertEqual(res.reply, "Tuzatildi.")

    def test_unrelated_message_is_flagged(self):
        res = self.run_edit('{"unrelated":true,"ops":[],"reply":""}', make_docx(), "docx")
        self.assertTrue(res.unrelated)
        self.assertIsNone(res.data)

    def test_all_failed_raises(self):
        with self.assertRaises(de.EditError):
            self.run_edit('{"ops":[{"op":"replace_text","find":"yo\'q","replace":"x"}],"reply":"ok"}', make_docx(), "docx")


if __name__ == "__main__":
    unittest.main()


class NormalizeTests(unittest.TestCase):
    def test_alias_keys_and_names_work(self):
        new, ok, bad, _ = de.apply_ops(make_docx(), "docx", [
            {"type": "replace", "old": "100", "new": "300"},
            {"action": "edit_paragraph", "paragraph_index": 0, "content": "Yangi salom"},
        ])
        self.assertEqual((ok, bad), (2, 0))
        doc = Document(io.BytesIO(new))
        self.assertEqual(doc.paragraphs[0].text, "Yangi salom")
        self.assertIn("300", doc.paragraphs[1].text)

    def test_xlsx_defaults_to_active_sheet_and_ignores_case(self):
        new, ok, bad, _ = de.apply_ops(make_xlsx(), "xlsx", [
            {"op": "set_cell", "cell": "B2", "value": 99},
            {"op": "set_cell", "sheet": "varaq1", "cell_ref": "B3", "value": 77},
        ])
        self.assertEqual((ok, bad), (2, 0))
        ws = load_workbook(io.BytesIO(new))["Varaq1"]
        self.assertEqual((ws["B2"].value, ws["B3"].value), (99, 77))
