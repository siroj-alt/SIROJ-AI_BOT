import io
import unittest
import zipfile
from types import SimpleNamespace
from media_utils import (classify_message, extract_office_text,
                         text_from_file, verify_file_header, MAX_MEDIA_BYTES)


def dummy(**data):
    base = dict(photo=None, voice=None, audio=None, video=None, video_note=None, sticker=None, document=None)
    base.update(data)
    return SimpleNamespace(**base)


def zipped(**files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            z.writestr(name, value)
    return b.getvalue()


class MediaTests(unittest.TestCase):
    def test_photo(self):
        m = dummy(photo=[SimpleNamespace(file_id='a', file_size=130),
                              SimpleNamespace(file_id='b', file_size=200)])
        media = classify_message(m)
        self.assertEqual((media.kind, media.file_id, media.mime), ('image', 'b', 'image/jpeg'))

    def test_voice(self):
        spec = classify_message(dummy(voice=SimpleNamespace(file_id='abc', file_size=100)))
        self.assertEqual((spec.kind, spec.mime), ('audio', 'audio/ogg'))

    def test_pdf(self):
        spec = classify_message(dummy(document=SimpleNamespace(file_id='p', file_name='q.pdf', file_size=2, mime_type='application/pdf')))
        self.assertEqual(spec.kind, 'pdf')
        with self.assertRaises(ValueError):
            verify_file_header(b'not a pdf', spec)
        verify_file_header(b'%PDF-1.4', spec)

    def test_no_contact(self):
        self.assertIsNone(classify_message(dummy()))

    def test_audio_document(self):
        d = SimpleNamespace(file_id='x', file_name='voice.opus', mime_type='audio/opus', file_size=2)
        self.assertEqual(classify_message(dummy(document=d)).mime, 'audio/ogg')

    def test_docx_text(self):
        xml = '<w:document xmlns:w="x"><w:body><w:p><w:t>Salom</w:t></w:p></w:body></w:document>'
        data = zipped(**{'word/document.xml': xml})
        self.assertIn('Salom', extract_office_text(data, 'docx'))

    def test_xlsx_shared_strings(self):
        ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        strings = f'<sst xmlns="{ns}"><si><t>Nomi</t></si><si><t>Ali</t></si></sst>'
        sheet = f'<worksheet xmlns="{ns}"><sheetData><row><c r="A1" t="s"><v>0</v></c><c r="A2" t="s"><v>1</v></c><c r="B2"><v>7</v></c></row></sheetData></worksheet>'
        data = zipped(**{'xl/sharedStrings.xml': strings, 'xl/worksheets/sheet1.xml': sheet})
        text = extract_office_text(data, 'xlsx')
        self.assertIn('A1: Nomi', text)
        self.assertIn('A2: Ali', text)
        self.assertIn('B2: 7', text)

    def test_pptx(self):
        xml = '<p:sld xmlns:p="urn:x" xmlns:a="urn:y"><a:t>Bir slayd</a:t></p:sld>'
        self.assertIn('Bir slayd', extract_office_text(zipped(**{'ppt/slides/slide1.xml': xml}), 'pptx'))

    def test_zip_bomb_metadata(self):
        data = zipped(**{'word/document.xml': 'a' * (9 * 1024 * 1024)})
        with self.assertRaises(ValueError):
            extract_office_text(data, 'docx')

    def test_text_file(self):
        self.assertEqual(text_from_file('Oʻzbekcha'.encode('utf-8'), 'text/plain'), 'Oʻzbekcha')

    def test_media_max(self):
        self.assertEqual(MAX_MEDIA_BYTES, 10485760)

if __name__ == '__main__':
    unittest.main()