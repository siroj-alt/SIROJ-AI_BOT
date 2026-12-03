"""Telegram OGG/Opus voice -> short WAV -> Gemini speech transcription.

Only used for messages in permitted Telegram Business chats. Audio is held in RAM
while processing and never written to disk, DB or an archival folder.
"""
from __future__ import annotations

import asyncio

MAX_VOICE_SECONDS = 180
MAX_WAV_BYTES = 7 * 1024 * 1024  # 180s, 16kHz mono PCM16 ≈ 5.8MB


class VoiceProcessingError(Exception):
    """A voice note could not be decoded or transcribed reliably."""


async def opus_to_wav(ogg_data: bytes) -> bytes:
    """Decode Telegram Opus using ffmpeg, with resource and duration limits."""
    if not ogg_data.startswith(b"OggS"):
        raise VoiceProcessingError("Audio OGG formatida emas")
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-i", "pipe:0", "-t", str(MAX_VOICE_SECONDS),
            "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
            "-f", "wav", "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except (FileNotFoundError, OSError) as exc:
        raise VoiceProcessingError("Audio konvertori mavjud emas") from exc
    try:
        wav, _ = await asyncio.wait_for(process.communicate(ogg_data), timeout=25)
    except asyncio.TimeoutError as exc:
        process.kill()
        await process.communicate()
        raise VoiceProcessingError("Audio konvertori vaqt chegarasidan oshdi") from exc
    if process.returncode != 0 or not wav.startswith(b"RIFF") or b"WAVE" not in wav[:16]:
        raise VoiceProcessingError("Ovozli xabarni WAV formatiga o'tkazib bo'lmadi")
    if len(wav) <= 44 or len(wav) > MAX_WAV_BYTES:
        raise VoiceProcessingError("Ovozli xabar hajmi/uzunligi cheklovdan oshdi")
    return wav


def transcript_from_response(text: str | None) -> str:
    """Return speech content, not a generic 'I can't hear audio' hallucination."""
    result = (text or "").strip().strip('"“”')
    if not result or result.upper() == "NO_SPEECH":
        raise VoiceProcessingError("Ovozdan gap aniqlanmadi")
    refusal_phrases = (
        "ovozli xabarlarni eshita olmayman",
        "ovozli xabarni eshita olmayman",
        "ovozni eshita olmayman",
        "audio faylni tinglay olmayman",
        "i can't listen to audio",
        "i cannot listen to audio",
        "i cannot access the audio",
        "can't transcribe",
        "cannot transcribe",
        "audio was not provided",
    )
    if any(p in result.casefold() for p in refusal_phrases):
        raise VoiceProcessingError("Model ovozni o'qimadi")
    return result[:6000]


async def transcribe_voice(client, model: str, wav: bytes) -> str:
    """A dedicated audio understanding request before the usual text reply."""
    # Lazy import means ffmpeg unit tests don't require an actual API client.
    from google.genai import types

    instruction = (
        "Bu ovozli xabardagi AYTiLGAN so'zlarni aynan yozib chiq. "
        "Til o'zbekcha, ruscha, inglizcha yoki boshqacha bo'lishi mumkin. "
        "Tarjima qilma, savolga javob berma, kirish yozma, shunchaki transkripsiya. "
        "Nutq umuman bo'lmasa, faqat NO_SPEECH deb qaytar."
    )
    response = await asyncio.wait_for(
        client.aio.models.generate_content(
            model=model,
            contents=[
                types.Part.from_text(text=instruction),
                types.Part.from_bytes(data=wav, mime_type="audio/wav"),
            ],
            # "Thinking" modellar o'ylash uchun ham token sarflaydi; shu sabab zaxira katta.
            config=types.GenerateContentConfig(max_output_tokens=2500),
        ),
        timeout=60,
    )
    if not (response.text or "").strip():
        reason = "?"
        try:
            reason = str(response.candidates[0].finish_reason)
        except (AttributeError, IndexError, TypeError):
            pass
        raise VoiceProcessingError(f"Model bo'sh javob qaytardi (finish={reason})")
    return transcript_from_response(response.text)

MAX_TTS_PCM_BYTES = 24000 * 2 * 120  # 24 kHz, 16-bit mono, 2 daqiqagacha


async def synthesize_voice(client, model: str, text: str, voice: str = "Kore") -> bytes:
    """Matnni Gemini TTS orqali ovozga aylantirib, Telegram uchun OGG/Opus qaytaradi.

    Hammasi RAMda; diskka yozilmaydi.
    """
    from google.genai import types

    response = await asyncio.wait_for(
        client.aio.models.generate_content(
            model=model,
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                    )
                ),
            ),
        ),
        timeout=60,
    )
    try:
        pcm = response.candidates[0].content.parts[0].inline_data.data
    except (AttributeError, IndexError, TypeError) as exc:
        raise VoiceProcessingError("TTS javobida audio yo'q") from exc
    if not pcm or len(pcm) < 2000 or len(pcm) > MAX_TTS_PCM_BYTES:
        raise VoiceProcessingError("TTS audio hajmi noto'g'ri")
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0",
            "-c:a", "libopus", "-b:a", "32k", "-f", "ogg", "pipe:1",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except (FileNotFoundError, OSError) as exc:
        raise VoiceProcessingError("Audio konvertori mavjud emas") from exc
    try:
        ogg, _ = await asyncio.wait_for(process.communicate(pcm), timeout=25)
    except asyncio.TimeoutError as exc:
        process.kill()
        await process.communicate()
        raise VoiceProcessingError("Audio konvertori vaqt chegarasidan oshdi") from exc
    if process.returncode != 0 or not ogg.startswith(b"OggS"):
        raise VoiceProcessingError("Ovozni Opus formatiga o'tkazib bo'lmadi")
    return ogg
