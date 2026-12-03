import re

LANGS = ("uz", "ru", "en")

_EN_WORDS = re.compile(
    r"\b(the|is|are|you|your|what|how|can|could|please|hello|hi|hey|thanks|thank|where|when|"
    r"why|do|does|i|my|me|we|this|that|with|for|have|has|need|want|will|would|about)\b", re.I)
_UZ_WORDS = re.compile(
    r"\b(salom|assalomu|alaykum|qanday|nima|qayerda|qachon|rahmat|iltimos|men|sen|siz|bu|u|"
    r"va|yoki|bor|yo'q|yoq|kerak|mumkin|bo'ladi|ha|xo'sh|yaxshi|nega|kim)\b", re.I)


def detect_language(text: str | None) -> str:
    """Guess uz/ru/en from the message text. Unknown or empty text falls back to Uzbek."""
    value = (text or "").strip()
    if not value:
        return "uz"
    cyr = len(re.findall(r"[А-Яа-яЁё]", value))
    uz_cyr_only = len(re.findall(r"[ЎўҚқҒғҲҳ]", value))  # Uzbek Cyrillic letters
    lat = len(re.findall(r"[A-Za-z]", value))
    if cyr > lat:
        return "uz" if uz_cyr_only else "ru"
    if lat == 0:
        return "uz"
    if re.search(r"[oOgG][‘’'`ʻʼ]", value) or _UZ_WORDS.search(value):
        return "uz"
    if _EN_WORDS.search(value):
        return "en"
    return "uz"


INTRO = {
    "uz": "Assalomu alaykum! Men Sirojning AI yordamchisiman.",
    "ru": "Здравствуйте! Я AI-помощник Сироджа.",
    "en": "Hello! I'm Siroj's AI assistant.",
}
INVITE = {
    "uz": "Xabaringizni shu yerga yozib qoldiring — Siroj uni shu suhbatda ko‘ra oladi, men ham yordam bera olaman.",
    "ru": "Оставьте сообщение здесь — Сиродж увидит его в этом чате, и я тоже могу помочь.",
    "en": "Leave your message here — Siroj can see it in this chat, and I can help too.",
}
PRESETS = {
    "ish bilan bandman": {"uz": "Siroj hozir ish bilan band.", "ru": "Сиродж сейчас занят работой.",
                          "en": "Siroj is busy with work right now."},
    "bandman": {"uz": "Siroj hozir band.", "ru": "Сиродж сейчас занят.", "en": "Siroj is busy right now."},
    "darsdaman": {"uz": "Siroj hozir darsda.", "ru": "Сиродж сейчас на занятиях.",
                  "en": "Siroj is in class right now."},
}
CUSTOM_STATUS = {
    "uz": "Siroj hozirgi holati sifatida «{v}» deb yozib qoldirgan.",
    "ru": "Сиродж оставил текущий статус: «{v}».",
    "en": "Siroj left this as his current status: “{v}”.",
}

# Foydalanuvchiga ko'rinadigan texnik xabarlar.
MESSAGES = {
    "voice_too_long": {
        "uz": "Ovozli xabar 3 daqiqadan uzun. Iltimos, qisqaroq qismlarga bo'lib yuboring.",
        "ru": "Голосовое сообщение длиннее 3 минут. Пожалуйста, отправьте его короткими частями.",
        "en": "The voice message is longer than 3 minutes. Please send it in shorter parts.",
    },
    "file_too_big": {
        "uz": "Bu fayl {mb} MB limitdan katta. Iltimos, kichikroq fayl yuboring.",
        "ru": "Этот файл больше лимита {mb} МБ. Пожалуйста, отправьте файл поменьше.",
        "en": "This file is larger than the {mb} MB limit. Please send a smaller file.",
    },
    "voice_failed": {
        "uz": "Ovozli xabardagi gaplarni hozir aniq o'qiy olmadim. Iltimos, qayta yuboring yoki matn qilib yozing.",
        "ru": "Сейчас не удалось разобрать голосовое сообщение. Отправьте его ещё раз или напишите текстом.",
        "en": "I couldn't make out the voice message right now. Please resend it or type it out.",
    },
    "file_unreadable": {
        "uz": "Bu faylni o'qiy olmadim. PDF, JPG/PNG, OGG/MP3, MP4 yoki DOCX/XLSX/PPTX/TXT formatida qayta yuboring.",
        "ru": "Не удалось прочитать файл. Отправьте его в формате PDF, JPG/PNG, OGG/MP3, MP4 или DOCX/XLSX/PPTX/TXT.",
        "en": "I couldn't read this file. Please resend it as PDF, JPG/PNG, OGG/MP3, MP4 or DOCX/XLSX/PPTX/TXT.",
    },
    "edit_failed": {
        "uz": "Faylni so'ralganidek tahrirlay olmadim. Nimani o'zgartirish kerakligini aniqroq yozib, qayta yuboring.",
        "ru": "Не получилось отредактировать файл. Опишите точнее, что изменить, и отправьте ещё раз.",
        "en": "I couldn't edit the file as requested. Please describe more precisely what to change and resend it.",
    },
    "edit_unsupported": {
        "uz": "Bu faylni xavfsiz tahrirlab bo'lmaydi (diagramma, rasm, makro yoki juda katta hajm bor). Oddiyroq DOCX/XLSX yuboring.",
        "ru": "Этот файл нельзя безопасно отредактировать (есть диаграммы, рисунки, макросы или он слишком большой). Отправьте файл попроще (DOCX/XLSX).",
        "en": "I can't safely edit this file (it has charts, images, macros or is too large). Please send a simpler DOCX/XLSX.",
    },
    "edit_partial": {
        "uz": "Eslatma: {n} ta o'zgarishni bajarib bo'lmadi.",
        "ru": "Примечание: {n} изменений выполнить не удалось.",
        "en": "Note: {n} change(s) couldn't be applied.",
    },
    "edit_done": {
        "uz": "Fayl tahrirlandi.",
        "ru": "Файл отредактирован.",
        "en": "The file has been edited.",
    },
    "notify_ack": {
        "uz": "Xabaringiz Sirojga yetkaziladi.",
        "ru": "Ваше сообщение будет передано Сироджу.",
        "en": "Your message will be passed on to Siroj.",
    },
    "ai_unavailable": {
        "uz": "Sirojning AI yordamchisi hozir vaqtincha javob bera olmayapti. Xabaringiz shu chatda qoladi.",
        "ru": "AI-помощник Сироджа сейчас временно не может ответить. Ваше сообщение останется в этом чате.",
        "en": "Siroj's AI assistant can't reply right now. Your message will stay in this chat.",
    },
}


def msg(key: str, lang: str = "uz", **kw) -> str:
    return MESSAGES[key].get(lang, MESSAGES[key]["uz"]).format(**kw)


def owner_presence_sentence(text: str, lang: str = "uz") -> str:
    """Turn owner presets into third person; preserve unknown custom texts as quotes."""
    value = re.sub(r"\s+", " ", text).strip().rstrip(" .!?")
    preset = PRESETS.get(value.casefold())
    if preset:
        return preset.get(lang, preset["uz"])
    return CUSTOM_STATUS.get(lang, CUSTOM_STATUS["uz"]).format(v=value)


def compose_business_reply(model_answer: str, first_contact: bool,
                           announce_status: bool, status_text: str | None,
                           lang: str = "uz") -> tuple[str, str]:
    """Join one owner introduction and status with the model's actual answer."""
    parts = []
    if first_contact:
        parts.append(INTRO.get(lang, INTRO["uz"]))
    if announce_status and status_text:
        parts.append(owner_presence_sentence(status_text, lang))
    if first_contact or announce_status:
        parts.append(INVITE.get(lang, INVITE["uz"]))
    header = " ".join(parts)
    body = model_answer.strip()
    if header:
        opening_patterns = (
            r"^(?:Assalomu\s+alaykum|Va\s+alaykum\s+assalom|Salom|Hello|Hi|Privet|Привет|Здравствуйте)\b\W*",
            r"^Men\s+Sirojning\s+(?:AI\s+)?yordamchisiman\b\W*",
            r"^(?:I['’]m|I\s+am)\s+Siroj['’]s\s+(?:AI\s+)?assistant\b\W*",
            r"^Я\s+(?:AI[-\s]?)?помощник\s+Сироджа\b\W*",
            r"^(?:How\s+can\s+I\s+help(?:\s+you)?(?:\s+today)?)\b\W*",
            r"^Чем\s+(?:я\s+)?могу\s+(?:вам\s+)?помочь\b\W*",
            r"^(?:Sizga\s+)?qanday\s+yordam\s+bera\s+olaman\b\W*",
        )
        for _ in range(8):
            before = body
            for pattern in opening_patterns:
                body = re.sub(pattern, "", body, count=1, flags=re.IGNORECASE).lstrip()
            if body == before:
                break
        if announce_status and status_text:
            key = re.sub(r"\s+", " ", status_text).strip().rstrip(" .!?").casefold()
            repeated_status = {
                "ish bilan bandman": r"^(?:(?:Siroj\s+hozir|Hozir\s+Siroj|Siroj|Hozir)\s+)?ish\s+bilan\s+band\b\W*",
                "bandman": r"^(?:(?:Siroj\s+hozir|Hozir\s+Siroj|Siroj|Hozir)\s+)?band\b\W*",
                "darsdaman": r"^(?:(?:Siroj\s+hozir|Hozir\s+Siroj|Siroj|Hozir)\s+)?darsda(?:lar)?\b\W*",
            }.get(key)
            if repeated_status:
                body = re.sub(repeated_status, "", body, count=1, flags=re.IGNORECASE).lstrip()
        # Skip a standalone stock invitation, already included in the header.
        if re.fullmatch(
            r"(?is)Xabaringiz(?:ni)?(?:\s+bo[‘’']lsa,?)?\s+"
            r"(?:shu\s+yerga\s+)?yozib\s+qoldir(?:ishingiz\s+mumkin|ing)?[.!?\s]*",
            body,
        ):
            body = ""
    answer = (header + "\n\n" + body if header and body else header or body)[:3900]
    return answer, body