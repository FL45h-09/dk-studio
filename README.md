# dk-studio

Local, free, AI-assisted vertical video editor. Give it a topic; it writes a beat-based
script, generates a Hinglish voice-over, picks clips from your category folders, applies
your brand (Manrope / DM Sans / Instrument Serif) and renders a 1080x1920 reel or short.

Designed for a low-spec Windows laptop (Ryzen 3 3250U, 4 GB RAM, SSD):
no Whisper, no MoviePy, no local LLM. FFmpeg does the heavy lifting, one beat at a time.

## Status

Scaffold. What works today:

- `python cli.py doctor` - checks Python, FFmpeg, fonts, brand files, footage folders
- `python cli.py validate examples/script.example.json` - validates a script against the schema
- `python cli.py voice-test "text"` - generates voice + word timings with edge-tts

Everything else (plan, assets, overlays, render, web app) is stubbed with docstrings
describing the contract. See the phased plan below.

## Setup (Windows, PowerShell)

```powershell
./scripts/setup_windows.ps1
.\.venv\Scripts\Activate.ps1
python cli.py doctor
```

Then put your files in place:

- `brands/tue/logo.svg`, `brands/tue/tue-base.css`, `brands/tue/fonts/*.ttf`
- `library/footage/<category>/*.mp4`
- `library/music/*.mp3` and an entry per track in `library/music/manifest.json`

## Pipeline

```
topic -> script.json (beats) -> voice.mp3 + words.json -> plan.json
      -> overlays/*.png -> per-beat segments -> concat + music -> out.mp4
```

Every stage writes its artifact into `jobs/<id>/`, so stages can be re-run alone.

## Phases

| Phase | Goal |
|---|---|
| 0 | Environment + benchmark: 10 s test render, timings measured |
| 1 | MVP: hand-written script JSON -> voice -> clips -> captioned reel |
| 2 | Brand beats (hero stat, serif word, logo, safe zones) + LLM script |
| 3 | Web UI (FastAPI + htmx): preview, swap clip, re-render a beat |
| 4 | CLIP clip ranking, MCP server for Antigravity, music ducking |

## Music licensing

Only tracks listed in `library/music/manifest.json` are ever used. Record source, license
and attribution for each. Check each track's terms before posting, especially client work.
