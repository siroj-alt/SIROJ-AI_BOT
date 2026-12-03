"""Telegram ilovalarini xavfsiz klassifikatsiya qilish va Office matnini ajratish.

Bu modul Telegram xabarlaridagi fayllarni diskka saqlamaydi.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

MAX_MEDIA_BYTES = 10 * 1024 * 1024  # Northflank 256 MB RAM uchun konservativ
MAX_EXTRACTED_CHARS = 16000
MAX_ZIP_ENTRY_UNCOMPRESSED = 3 * 1024 * 1024
MAX_ZIP_TOTAL_UNCOMPRESSED = 8 * 1024 * 1024
MAX_ZIP_ENTRIES = 400

IMAGE_EXT = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".heic": "image/heic", ".heif": "image/heif"}
AUDIO_EXT = {".ogg": "audio/ogg", ".opus": "audio/ogg", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".flac": "audio/flac", ".aac": "audio/aac", ".webm": "audio/webm"}
VIDEO_EXT = {".mp4": "video/mp4", ".mov": "video/quicktime", ".mkv": "video/x-matroska", ".webm": "video/webm"}
OFFICE_EXT = {".docx": "docx", ".xlsx": "xlsx", ".pptx": "pptx"}
TEXT_EXT = {".txt", ".md", ".csv", ".json", ".xml", ".py", ".log", ".html"}


@dataclass(frozen=True)
class MediaSpec:
    kind: str  # image, audio, video, pdf, office, text
    file_id: str
    mime: str
    name: str
    size: int | None
    description: str


def classify_message(msg: Any) -> MediaSpec | None:
    """Telegram fayli bo'lsa aniqlaydi; kontakt/geolokatsiya avtomatik uzatilmaydi."""
    if msg.photo:
        photo = msg.photo[-1]
        return MediaSpec("image", photo.file_id, "image/jpeg", "photo.jpg", photo.file_size, "rasm")
    if msg.voice:
        return MediaSpec("audio", msg.voice.file_id, "audio/ogg", "voice.ogg", msg.voice.file_size, "ovozli xabar")
    if msg.audio:
        name = msg.audio.file_name or "audio.mp3"
        ext = PurePath(name.lower()).suffix
        return MediaSpec("audio", msg.audio.file_id, AUDIO_EXT.get(ext, msg.audio.mime_type or "audio/mpeg"), name, msg.audio.file_size, "audio")
    if msg.video:
        name = msg.video.file_name or "video.mp4"
        ext = PurePath(name.lower()).suffix
        return MediaSpec("video", msg.video.file_id, VIDEO_EXT.get(ext, msg.video.mime_type or "video/mp4"), name, msg.video.file_size, "video")
    if msg.video_note:
        return MediaSpec("video", msg.video_note.file_id, "video/mp4", "video_note.mp4", msg.video_note.file_size, "video xabar")
    if msg.sticker and not msg.sticker.is_animated and not msg.sticker.is_video:
        return MediaSpec("image", msg.sticker.file_id, "image/webp", "sticker.webp", msg.sticker.file_size, "stiker")
    if msg.document:
        doc = msg.document
        filename = doc.file_name or "unnamed"
        ext = PurePath(filename.lower()).suffix
        if ext == ".pdf" or (doc.mime_type == "application/pdf" and not ext):
            return MediaSpec("pdf", doc.file_id, "application/pdf", filename, doc.file_size, "PDF hujjat")
        if ext in IMAGE_EXT:
            return MediaSpec("image", doc.file_id, IMAGE_EXT[ext], filename, doc.file_size, "rasm")
        if ext in AUDIO_EXT:
            return MediaSpec("audio", doc.file_id, AUDIO_EXT[ext], filename, doc.file_size, "audio fayl")
        if ext in VIDEO_EXT:
            return MediaSpec("video", doc.file_id, VIDEO_EXT[ext], filename, doc.file_size, "video fayl")
        if ext in OFFICE_EXT:
            return MediaSpec("office", doc.file_id, OFFICE_EXT[ext], filename, doc.file_size, "Office hujjat")
        if ext in TEXT_EXT or (not ext and (doc.mime_type or "").startswith("text/")):
            return MediaSpec("text", doc.file_id, "text/plain", filename, doc.file_size, "matn fayl")
    return None


def text_from_file(data: bytes, mime: str, limit: int = MAX_EXTRACTED_CHARS) -> str:
    if mime == "text/plain":
        try:
            return data.decode("utf-8-sig")[:limit]
        except UnicodeDecodeError:
            return data.decode("cp1251", errors="replace")[:limit]
    return extract_office_text(data, mime, limit)


def extract_office_text(data: bytes, kind: str, limit: int = MAX_EXTRACTED_CHARS) -> str:
    """DOCX/XLSX/PPTX matnini oladi, Excel'da umumiy satr indekslarini yechadi.

    Bepul 256MB RAM uchun formati/rasmi murakkab Office hujjatlari to'liq render qilinmaydi.
    """
    if kind not in OFFICE_EXT.values():
        raise ValueError("Bu Office turi qo'llab-quvvatlanmaydi")
    with zipfile.ZipFile(BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValueError("Hujjat haddan tashqari ko'p qismlardan iborat")
        if sum(i.file_size for i in infos) > MAX_ZIP_TOTAL_UNCOMPRESSED:
            raise ValueError("Hujjatning ochilgan hajmi juda katta")
        entries = {x.filename: x for x in infos}

        def xml_root(name: str) -> ET.Element:
            info = entries[name]
            if info.file_size > MAX_ZIP_ENTRY_UNCOMPRESSED:
                raise ValueError("Hujjat ichidagi qism haddan tashqari katta")
            return ET.fromstring(archive.read(info))

        results: list[str] = []
        if kind == "xlsx":
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            shared: list[str] = []
            if "xl/sharedStrings.xml" in entries:
                root = xml_root("xl/sharedStrings.xml")
                for si in root.iter(ns + "si"):
                    shared.append("".join((n.text or "") for n in si.iter(ns + "t")))
            paths = sorted((n for n in entries if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)),
                           key=lambda x: int(re.search(r"sheet(\d+)", x).group(1)))
            for path in paths:
                root = xml_root(path)
                cells = []
                for cell in root.iter(ns + "c"):
                    loc = cell.attrib.get("r", "?")
                    typ = cell.attrib.get("t", "")
                    val_el = cell.find(ns + "v")
                    formula_el = cell.find(ns + "f")
                    inline_el = cell.find(ns + "is")
                    raw = val_el.text if val_el is not None and val_el.text else ""
                    if typ == "s" and raw.isdecimal():
                        idx = int(raw)
                        val = shared[idx] if idx < len(shared) else raw
                    elif typ == "inlineStr" and inline_el is not None:
                        val = "".join((n.text or "") for n in inline_el.iter(ns + "t"))
                    else:
                        val = raw
                    if formula_el is not None and formula_el.text:
                        val = "=" + formula_el.text + (f" [natija: {val}]" if val else "")
                    if val:
                        cells.append(f"{loc}: {val}")
                    if sum(len(c) for c in cells) > limit:
                        break
                if cells:
                    results.append(f"[{path}]\n" + " | ".join(cells))
                if sum(len(x) for x in results) > limit:
                    break
        else:
            if kind == "docx":
                paths = ["word/document.xml"] + sorted(n for n in entries if re.fullmatch(r"word/(header|footer)\d+\.xml", n))
            else:
                paths = sorted((n for n in entries if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                               key=lambda x: int(re.search(r"slide(\d+)", x).group(1)))
            for path in paths:
                if path not in entries:
                    continue
                root = xml_root(path)
                chunks = [node.text for node in root.iter()
                          if node.tag.rsplit("}", 1)[-1] == "t" and node.text]
                if chunks:
                    results.append(f"[{path}]\n" + " | ".join(chunks))
                if sum(len(x) for x in results) > limit:
                    break
    text = "\n\n".join(results)[:limit]
    if not text.strip():
        raise ValueError("Fayldan o'qiladigan matn topilmadi")
    return text


def verify_file_header(data: bytes, spec: MediaSpec) -> None:
    """Eng ko'p uchraydigan noto'g'ri format va zararli nom almashishlarini aniqlash."""
    if spec.kind == "pdf" and not data.startswith(b"%PDF-"):
        raise ValueError("Yuborilgan fayl PDF formatida emas")
    if spec.kind == "image":
        signatures = {
            "image/jpeg": data.startswith(b"\xff\xd8"),
            "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
        }
        if spec.mime in signatures and not signatures[spec.mime]:
            raise ValueError("Rasm formati mos emas")