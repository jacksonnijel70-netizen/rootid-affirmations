# Rootid speaker affirmations

**Recommended:** generate generic speech in Actions, publish only that audio on public GitHub Pages, and let an awake device on your home network tell your Nest speaker to play it. No private team repo, Telegram account, or inbox is connected. No paid server, subscription, root access to your speaker, or port forwarding.

## 1. Cloud MP3 publishing with GitHub Pages

This is a standalone companion workflow, not a change to any private workflow. Use a *separate* public repo for the generic content:

1. Create a GitHub repo named **rootid-affirmations** under your account and choose **Public**. Put this kit at the root, including the hidden `.github` directory. Do not publish folders from any private repository.
2. Go to **Settings → Pages → Build and deployment → Source → GitHub Actions**. No API secrets are required. Open **Actions → Publish public affirmation audio → Run workflow** once.
3. Open the deployment's **github-pages** environment link and manually play `morning.mp3`. With the repo and owner names above, the site will normally be `https://jacksonnijel70-netizen.github.io/rootid-affirmations/`. Use the actual deployment URL from GitHub, not an assumed URL if the owner or project name changes.
4. The public workflow starts daily at **5:47 a.m. Houston time** to leave room before the 6:30 playback. It produces `morning.mp3`, `leaving.mp3`, `arrival.mp3`, and `status.json` with the rendered date. It rotates through seven prewritten phrases, spoken in a stock voice. No messages, account data, home location, or AI output is published.

[GitHub Pages is available on public repos under GitHub Free](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages). Standard Actions runners on a public repo do not require paid minutes. Check applicable Pages limits for unusual traffic. Scheduled jobs can start late, and GitHub can disable inactive public-repo schedules; do not treat it as an alarm clock. [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

[edge-tts](https://pypi.org/project/edge-tts/) is a third-party client for Microsoft's online speech service, not a paid SLA or a guaranteed free upstream API. Only send approved generic text. If it fails, the builder automatically falls back to local FFmpeg/Flite (a simpler, more robotic voice). If both engines fail, Pages keeps the last published site. Run `python build_audio.py --engine offline` on a computer with FFmpeg built with Flite to generate without any external speech call. Check Actions and the build date in `status.json`; the standalone cast client refuses MP3s older than seven days. For offline synthesis instead, use Piper in Home Assistant; skip public hosting on that path. [Piper in automations](https://www.home-assistant.io/voice_control/using_tts_in_automation/).

## 2. Google Home app: optional static version without a bridge

**Google Home Routines do not document a supported action to fetch and play an arbitrary MP3 URL.** A linked music service or a custom Assistant command is not a dependable URL player. The exact steps below are for a *fixed spoken broadcast*, not the rotating file; use §4 for rotating audio. Don't enable the static and rotating versions on the same speaker at the same time.

1. Open **Google Home → Automations** (or **Routines**, depending on the app layout) → **Add/+ → Personal**.
2. Add a starter:
   - **Morning:** **At a specific time** → **6:30 a.m.** → every day. Choose your speaker in **Device for audio** and save the starter.
   - **Before leaving:** **When I say to Google Assistant** → **Before I leave**. Say it while you're still home. An Away automation fires after people leave, not beforehand.
   - **Coming home:** For a no-location option, add the voice phrase **I'm home**. For automatic arrival, create a **Household** automation with the **Home / Someone comes home** presence starter and enable presence sensing. It reacts to the household's first arrival, not necessarily yours. If your app does not offer the broadcast/custom action for that presence automation, use the voice starter or the per-person HA blueprint.
3. Under **Add action**, choose **Communicate and announce → Broadcast** if offered. Use **Try adding your own** (if offered) with the Assistant's targeted command, substituting the speaker's actual name: **Broadcast to Living Room, one clear step today is enough to build momentum.** Test that command on the speaker before scheduling it. Google documents targeted broadcasts in English; device limits and Do Not Disturb may apply.
4. **Save**, then run the routine manually or say its voice phrase. Set the speaker to a comfortable volume first.

[Google routine setup](https://support.google.com/assistant/answer/7672035?co=GENIE.Platform%3DiOS) · [Home/Away presence](https://support.google.com/googlehome/answer/10071816) · [Room and device broadcasts](https://support.google.com/googlehome/answer/7531913?co=GENIE.Platform%3DiOS).

## 3. IFTTT: optional voice trigger, not dynamic Google speech

The old **Say a phrase with a text ingredient** is not available as a current Google Assistant V2 action. Today's **Activate a scene** is a trigger in the opposite direction. IFTTT advertises Webhooks as a paid-plan feature; skip that product for this no-cost build. A webhook cannot make Assistant speak incoming arbitrary text through that legacy feature.

For a fixed optional IFTTT experiment, choose **Create → If This → Google Assistant V2 → Activate a scene**, name it **Affirmation**, then choose a supported **Then That** action (for example an IFTTT phone notification). In Google Home, link IFTTT via **Settings → Works with Google**. Test **Hey Google, activate Affirmation**. If desired, make a voice Routine with the scene under **Add action → Adjust home devices/Add scenes**. That still does not cast an MP3. Don't forward private text through IFTTT or open your LAN to it.

[IFTTT scene setup](https://help.ifttt.com/hc/en-us/articles/12203345427227-How-to-Trigger-Google-Assistant-Service-Applets-Without-Saying-Activate) · [IFTTT plans](https://ifttt.com/plans).

## 4. Rotating MP3 playback on your local network

### Start with a PC or an old laptop

The PC must be awake and on the same home LAN as the Google Nest speaker. Confirm the exact speaker name in Google Home. Install Python 3.12 and run these from the extracted folder using PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cast.txt
$speaker = Read-Host "Exact speaker name shown in Google Home"
.\.venv\Scripts\python.exe cast_affirmation.py morning --speaker "$speaker" --dry-run
.\.venv\Scripts\python.exe cast_affirmation.py morning --speaker "$speaker"
```

Linux/Raspberry Pi:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-cast.txt
read -rp 'Exact speaker name: ' speaker
.venv/bin/python cast_affirmation.py morning --speaker "$speaker"
```

Add `--base-url` if Pages gave you a different GitHub Pages base URL. Use `leaving` or `arrival` instead of `morning` to test the other clips. When discovery fails, check guest Wi-Fi/client isolation or use the speaker's actual LAN IP with `--host`. Do not expose the Cast service over the internet. The script waits for a Cast **PLAYING** status, and skips observed active playback unless you explicitly pass `--interrupt`. It distinguishes a URL check from actual speaker playback. [PyChromecast upstream](https://github.com/home-assistant-libs/pychromecast).

Use Windows **Task Scheduler → Create Basic Task → Daily → 6:30 AM → Start a program**, choose the venv's Python executable, pass the full path to `cast_affirmation.py` plus `morning --speaker "EXACT SPEAKER NAME"`, and set **Start in** to the extracted project directory. Use your known actual paths and keep the PC awake. On Linux, use a user cron entry at `30 6 * * *` with those same absolute paths, on a host set to America/Chicago. If you choose HA below, don't also run a PC morning timer.

### All three moments with Home Assistant (recommended long term)

Home Assistant's [Google Cast integration](https://www.home-assistant.io/integrations/cast) sends the media URL directly to the selected LAN speaker. It must be able to fetch the URL itself.

1. Install/enable **Google Cast** in Home Assistant. Set the home timezone to **America/Chicago**. Add an owner-approved phone tracker through the Companion app and associate it with a **Person** for arrival, or leave arrival disabled by not setting up this automation.
2. Go to **Settings → Devices & services → Helpers → Create helper → Button** and name it **Before leaving**.
3. Save `home_assistant_affirmation.yaml` to `config/blueprints/automation/rootid/affirmation.yaml`. Reload automations or restart as your HA installation requires. In **Settings → Automations & scenes → Blueprints**, create an automation from **Daily affirmations to a Cast speaker**.
4. Select your Cast speaker, your Person and the new **Before leaving** helper; confirm the deployed Pages URL and save. It runs at 6:30, when the helper is pressed, or when the selected person has been home for one minute after returning. Put the helper on your HA dashboard for a quick tap as you head out.
5. First press the helper to verify audio, then test arrival. For a personal voice trigger later, bind a local Assist sentence such as **Before I leave** to press the helper. A voice phrase cannot be inferred from leaving a zone early enough to play before departure.

## 5. Future two-way voice

```text
iPhone Assist button / dedicated LAN mic / Onju satellite
                        |
                     wake or tap
                        v
             Whisper (local speech → text)
                        v
        Home Assistant Assist (deterministic intents first)
              |                             |
        affirmation slot            Ollama on a local PC
              |                       conversation only
      Cast prebuilt public MP3               |
              |                      Piper (local TTS)
        existing Nest speaker        phone or local voice satellite
```

Use the iPhone's Assist button first to prove the microphone loop without buying or modifying anything. The Pi can run orchestration; I would benchmark Whisper and Ollama on the more powerful PC first. Do not expose locks, purchases, payments, private data, email or filing actions to the voice agent. Keep wake-word processing local if supported, avoid storing transcripts, and obtain household consent before using always-on microphones. [Home Assistant local voice guide](https://www.home-assistant.io/voice_control/voice_remote_local_assistant) · [Ollama integration](https://www.home-assistant.io/integrations/ollama).

A stock Nest speaker is the **output**, not an open microphone for this system. [Onju](https://github.com/justLV/onju-voice) replaces the board in a **Nest Mini (2nd gen)** and is an optional hardware project, not a free software setting. I couldn't verify an officially supported Spoofoogle interoperability path, so it's not a dependency. Start with app-based voice, then decide whether a satellite is worth adding.

**Webhook stub:** `voice_webhook.py` is working validation-only code. Run it on the bridge host with `VOICE_BRIDGE_TOKEN` set privately to a 24+ character random token. It binds only to loopback on port 8775, accepts authenticated `POST /home-assistant-webhook` with `{"intent":"affirmation","slot":"morning"}`, and never executes commands, accepts arbitrary text or URLs, saves speech, or casts. Slots are morning/leaving/arrival. Test on the same machine. Later, put an approved Home Assistant action between this intent and the actual cast. Do not make the stub or Ollama internet-facing.
