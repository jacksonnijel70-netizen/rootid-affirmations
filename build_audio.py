"""Public-safe affirmation audio builder. No LLM, inbox or private-repo inputs."""
import argparse
import asyncio
import hashlib
import json
import tempfile
import subprocess
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WEEK = (
    "I can move with purpose without rushing every decision.",
    "I can take one clear step and let that be enough for now.",
    "I don't have to do everything today to make today count.",
    "I can give myself the same patience I give other people.",
    "I can ask for help and still lead with confidence.",
    "Rest is part of showing up well, not something I have to earn.",
    "I can start again without being hard on myself.",
)
OPENERS = {
    "morning": "Good morning. Take a slow breath. Here's a thought for today.",
    "leaving": "Before you head out, take a breath and check what you need.",
    "arrival": "Welcome home. Let your shoulders drop. You can leave the day at the door.",
}
VOICE = "en-US-ChristopherNeural"


def lines(day):
    index = (day - date(2026, 1, 1)).days % len(WEEK)
    return {slot: f"{start} {WEEK[index]}" for slot, start in OPENERS.items()}


async def render_edge(text, target):
    import edge_tts
    for wait in (0, 2, 5):
        if wait:
            await asyncio.sleep(wait)
        try:
            await asyncio.wait_for(
                edge_tts.Communicate(text, VOICE, rate="-8%", volume="-10%").save(str(target)),
                timeout=25,
            )
            data = target.read_bytes()
            if len(data) < 1024 or not (data.startswith(b"ID3") or data[0] == 255 and data[1] & 224 == 224):
                raise ValueError("Not an MP3")
            return hashlib.sha256(data).hexdigest()
        except Exception:
            target.unlink(missing_ok=True)
    raise RuntimeError("Speech service did not produce a usable MP3 after three attempts")


def render_offline(text, target):
    # Fixed filter arguments; text is read from a file, not interpreted as code.
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        Path(folder, "phrase.txt").write_text(text, encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", "flite=textfile=phrase.txt:voice=slt",
             "-af", "volume=0.7", "-c:a", "libmp3lame", "-b:a", "64k", str(target)],
            cwd=folder, timeout=25, check=True,
        )
    data = target.read_bytes()
    if len(data) < 1024 or not (data.startswith(b"ID3") or data[0] == 255 and data[1] & 224 == 224):
        raise RuntimeError("Offline speech did not produce an MP3")
    return hashlib.sha256(data).hexdigest()


async def build(output, day, engine="auto"):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work)
        files = {}
        use_edge = engine != "offline"
        for slot, text in lines(day).items():
            name = slot + ".mp3"
            target = stage / name
            if use_edge:
                try:
                    digest = await render_edge(text, target)
                    used = "edge-tts"
                except (ImportError, RuntimeError):
                    if engine == "edge":
                        raise
                    print("Online speech unavailable; using offline FFmpeg/Flite.")
                    use_edge = False
            if not use_edge:
                digest = render_offline(text, target)
                used = "flite"
            files[slot] = {"file": name, "sha256": digest, "engine": used}
        (stage / "status.json").write_text(
            json.dumps({"date": day.isoformat(), "files": files}, indent=2) + "\n",
            encoding="utf-8",
        )
        (stage / "index.html").write_text(
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<title>Daily affirmations</title><h1>Daily affirmations</h1>'
            '<ul><li><a href="morning.mp3">Morning</a></li>'
            '<li><a href="leaving.mp3">Before leaving</a></li>'
            '<li><a href="arrival.mp3">Welcome home</a></li></ul></html>',
            encoding="utf-8",
        )
        (stage / ".nojekyll").touch()
        for path in stage.iterdir():
            path.replace(output / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("public"))
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--engine", choices=("auto", "edge", "offline"), default="auto")
    options = parser.parse_args()
    today = options.date or datetime.now(ZoneInfo("America/Chicago")).date()
    asyncio.run(build(options.output.resolve(), today, options.engine))
    print(f"Built 3 public affirmation MP3s for {today.isoformat()} Central time.")
