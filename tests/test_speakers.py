import asyncio
import json
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

import build_audio
import cast_affirmation
import voice_webhook


class SpeakerTests(unittest.TestCase):
    def test_build_produces_all_three_public_assets(self):
        import hashlib
        sample = b"ID3" + b"x" * 1200
        async def fake(text, target):
            target.write_bytes(sample)
            return hashlib.sha256(sample).hexdigest()
        with tempfile.TemporaryDirectory() as tmp, patch.object(build_audio, "render_edge", fake):
            folder = Path(tmp) / "public"
            asyncio.run(build_audio.build(folder, date(2026,12,21)))
            meta = json.loads((folder/"status.json").read_text())
            self.assertEqual(set(meta["files"]), {"morning", "leaving", "arrival"})
            self.assertEqual(meta["date"], "2026-12-21")
            self.assertEqual((folder/"arrival.mp3").read_bytes(), sample)

    def test_failed_render_does_not_overwrite_last_public_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"public"
            folder.mkdir()
            (folder/"morning.mp3").write_bytes(b"last good")
            with patch.object(build_audio, "render_edge", AsyncMock(side_effect=RuntimeError("No TTS"))):
                with self.assertRaises(RuntimeError):
                    asyncio.run(build_audio.build(folder,date(2026,12,21),"edge"))
            self.assertEqual((folder/"morning.mp3").read_bytes(), b"last good")

    def test_future_bridge_requires_token_and_whitelists_intent(self):
        data = b'{"intent":"affirmation","slot":"arrival"}'
        self.assertEqual(voice_webhook.validate("wrong","correct",data)[0],401)
        self.assertEqual(voice_webhook.validate("correct","correct",data)[0],202)
        self.assertEqual(voice_webhook.validate("correct","correct",b'{"intent":"shell","slot":"arrival"}')[0],400)
        self.assertEqual(voice_webhook.validate("correct","correct",b'{"intent":"affirmation","slot":{}}')[0],400)

    def test_pages_url_cannot_be_substituted_by_manifest(self):
        import io
        today=datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
        response=io.BytesIO(json.dumps({"date":today,"files":{"morning":"https://evil.example/"}}).encode())
        with patch("cast_affirmation.build_opener") as opener:
            opener.return_value.open.return_value=response
            url,d=cast_affirmation.media_url("https://example.github.io/audio","morning")
        self.assertEqual(url,f"https://example.github.io/audio/morning.mp3?v={today}")
        self.assertEqual(d,today)

    def test_busy_cast_is_not_interrupted(self):
        from unittest.mock import Mock
        player=Mock()
        player.status.player_state="PLAYING"
        device=Mock(media_controller=player)
        browser=Mock()
        transport=types.SimpleNamespace(get_listed_chromecasts=lambda **_:([device],browser))
        with patch.dict(sys.modules,{"pychromecast":transport}), redirect_stdout(StringIO()):
            cast_affirmation.cast("Living Room", "https://example.github.io/audio/morning.mp3",[],False)
        player.play_media.assert_not_called()
        browser.stop_discovery.assert_called_once()

    def test_cast_waits_for_confirmed_playing(self):
        from unittest.mock import Mock
        url="https://example.github.io/audio/morning.mp3"
        player=Mock()
        player.status.player_state="IDLE"
        def play(*args,**kwargs):
            player.status.content_id=url
            player.status.player_state="PLAYING"
        player.play_media.side_effect=play
        device=Mock(media_controller=player)
        browser=Mock()
        transport=types.SimpleNamespace(get_listed_chromecasts=lambda **_:([device],browser))
        with patch.dict(sys.modules,{"pychromecast":transport}), redirect_stdout(StringIO()) as output:
            cast_affirmation.cast("Living Room",url,[],False)
        self.assertIn("playback started",output.getvalue())
        player.play_media.assert_called_once()
