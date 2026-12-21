"""Run this only on the speaker's local network. Sends no microphone data."""
import argparse
import ipaddress
import json
import sys
import time
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

BASE = "https://jacksonnijel70-netizen.github.io/rootid-affirmations"
SLOTS = ("morning", "leaving", "arrival")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def media_url(base, slot):
    url = urlsplit(base)
    if (slot not in SLOTS or url.scheme != "https" or not url.hostname
            or url.username or url.password or url.query or url.fragment):
        raise ValueError("Use the HTTPS base URL from your Pages site")
    host = url.hostname.lower()
    if not host.endswith(".github.io"):
        raise ValueError("This starter accepts public GitHub Pages URLs only")
    path = url.path.rstrip("/")
    root = urlunsplit((url.scheme, url.netloc, path, "", ""))
    opener = build_opener(NoRedirect())
    with opener.open(root + "/status.json", timeout=10) as response:
        report = json.loads(response.read(8192))
    from datetime import date, datetime
    from zoneinfo import ZoneInfo
    rendered = date.fromisoformat(report["date"])
    age = (datetime.now(ZoneInfo("America/Chicago")).date() - rendered).days
    if not 0 <= age <= 7:
        raise ValueError("Published audio is older than seven days; check the Pages job")
    # The date changes the Cast URL cache key; no URL from the manifest is trusted.
    return root + "/" + slot + ".mp3?v=" + rendered.isoformat(), rendered.isoformat()


def cast(speaker, url, known_hosts, interrupt):
    import pychromecast
    devices, browser = pychromecast.get_listed_chromecasts(
        friendly_names=[speaker], known_hosts=known_hosts or None, discovery_timeout=12,
    )
    try:
        if len(devices) != 1:
            raise RuntimeError(f"Expected one exact speaker named {speaker!r}; found {len(devices)}")
        device = devices[0]
        device.wait(timeout=12)
        player = device.media_controller
        prior = getattr(player.status, "player_state", None)
        if prior in {"PLAYING", "PAUSED", "BUFFERING"} and not interrupt:
            print("Speaker is already in use; skipped.")
            return
        player.play_media(url, "audio/mpeg", title="Daily affirmation", stream_type="BUFFERED")
        player.block_until_active(timeout=12)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            status = player.status
            if status.content_id == url and status.player_state == "PLAYING":
                print("Speaker reported affirmation playback started.")
                return
            time.sleep(0.2)
        raise RuntimeError("Cast did not confirm playback; check the public URL and speaker")
    finally:
        for device in devices:
            try:
                device.disconnect(timeout=3)
            except Exception:
                pass
        browser.stop_discovery()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("slot", choices=SLOTS)
    p.add_argument("--speaker", required=True, help="Exact speaker name from Google Home")
    p.add_argument("--base-url", default=BASE)
    p.add_argument("--host", action="append", type=ipaddress.ip_address, default=[],
                   help="Optional LAN IP; repeat for multiple known hosts")
    p.add_argument("--interrupt", action="store_true")
    p.add_argument("--dry-run", action="store_true", help="Check the public URL but don't contact the speaker")
    args = p.parse_args()
    try:
        url, day = media_url(args.base_url, args.slot)
        print(f"Audio build: {day}")
        if args.dry_run:
            with build_opener(NoRedirect()).open(Request(url, method="HEAD"), timeout=10) as res:
                if res.headers.get_content_type() not in {"audio/mpeg", "audio/mp3"}:
                    raise RuntimeError("The hosted file was not served as MP3 audio")
                print(f"HTTP {res.status} audio available; did not cast.")
        else:
            cast(args.speaker, url, [str(host) for host in args.host], args.interrupt)
    except Exception as error:
        print(f"Affirmation not played: {error}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
