"""No-network tests for Telegram OGG Opus decoder and transcription guard."""
import asyncio
import shutil
import subprocess
import unittest

from voice_utils import (
    MAX_VOICE_SECONDS, VoiceProcessingError,
    opus_to_wav, transcript_from_response,
)


class AudioTests(unittest.TestCase):
    def test_empty_transcript_rejected(self):
        for text in ('', ' ', 'NO_SPEECH', None, "Afsuski, ovozli xabarlarni eshita olmayman"):
            with self.subTest(text=text), self.assertRaises(VoiceProcessingError):
                transcript_from_response(text)

    def test_uzbek_transcript(self):
        self.assertEqual(transcript_from_response('Salom, Siroj qani?'), 'Salom, Siroj qani?')

    def test_bad_ogg_header_rejected(self):
        with self.assertRaises(VoiceProcessingError):
            asyncio.run(opus_to_wav(b'fake voice'))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg not installed')
    def test_real_ogg_opus_decodes_to_wav(self):
        ogg = subprocess.run([
            'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error',
            '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
            '-c:a', 'libopus', '-b:a', '24k', '-f', 'ogg', 'pipe:1'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=10).stdout
        wav = asyncio.run(opus_to_wav(ogg))
        self.assertTrue(wav.startswith(b'RIFF'))
        self.assertIn(b'WAVE', wav[:16])
        self.assertGreater(len(wav), 10000)
        self.assertLess(len(wav), 40000)

    def test_limits(self):
        self.assertEqual(MAX_VOICE_SECONDS, 180)