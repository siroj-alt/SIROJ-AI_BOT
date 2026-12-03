"""Static contracts: voice transcription must happen before replying."""
from pathlib import Path
import ast
import unittest

ROOT = Path(__file__).resolve().parents[1]


class VoiceIntegrationTests(unittest.TestCase):
    def test_voice_utils_compiles(self):
        ast.parse((ROOT / "voice_utils.py").read_text())

    def test_no_secret_values_in_source(self):
        source = (ROOT / "voice_utils.py").read_text()
        self.assertNotIn("BOT_TOKEN=", source)
        self.assertNotIn("GEMINI_API_KEY=", source)

    def test_transcription_is_dedicated_call(self):
        source = (ROOT / "voice_utils.py").read_text()
        self.assertIn('mime_type="audio/wav"', source)
        self.assertIn("AYTiLGAN", source)
        self.assertIn("client.aio.models.generate_content(", source)


if __name__ == '__main__':
    unittest.main()