# dk-studio

Local, free, AI-assisted vertical video editor. Give it a topic (or a script); it writes a
beat-based script, generates a Hinglish voice-over, picks clips from your category folders,
applies your brand (Manrope / DM Sans / Instrument Serif), adds captions and sound effects,
and renders a 1080x1920 reel or short.

Built for a low-spec Windows laptop (Ryzen 3 3250U, 4 GB RAM, SSD): no Whisper, no MoviePy,
no local LLM. FFmpeg does the heavy lifting, one beat at a time.

## What works today

| Stage | Status |
|---|---|
| Script from a topic (Gemini free tier, needs `GEMINI_API_KEY`) or hand-written JSON | built, validated with a fake LLM only (no network in the build sandbox) |
| Voice-over per beat with word timings (edge-tts) | built, **not yet run against the live service** |
| Clip proxies (portrait: crop, landscape: blurred fill), least-used picking, 2-3 s shots | built and tested |
| Brand beats: headline, hero stat card, serif hero word card, eyebrow, logo | built and tested (with fallback fonts) |
| Word-by-word captions (ASS), safe zones for Reels vs Shorts | built and tested |
| SFX: whoosh on cuts, pop on text reveals, hit on hero stats, tick on shot changes | built and tested with generated placeholder sounds |
| Per-beat render, resume / skip unchanged beats, loudness normalization | built and tested |
| Web UI, music bed with ducking, CLIP clip ranking, MCP server | not built (Phases 3-4) |

Tested here with generated stand-in clips and an offline mock voice. Real render time on the
Ryzen 3 and real Hinglish voice quality still need to be checked on your laptop.

## Setup (Windows, PowerShell)

```powershell
./scripts/setup_windows.ps1        # FFmpeg via winget, venv, packages, Chromium, placeholder SFX
.\.venv\Scripts\Activate.ps1
python cli.py doctor
```

Then add your files:

- `library/footage/<category>/*.mp4` (folder name = category used in scripts)
- `brands/tue/fonts/` Manrope, DM Sans, Instrument Serif `.ttf` files (free Google Fonts)
- `brands/tue/logo.svg` (optional)
- fill the `TODO` colors in `brands/tue/brand.json` (defaults are used until then)

## Use

```powershell
python cli.py voice-test "Namaste, yeh ek test hai"                    # check the voice first
python cli.py make --script examples/script.example.json --platform reels
$env:GEMINI_API_KEY = "..."                                            # free key: aistudio.google.com
python cli.py make --topic "Small balcony garden ideas" --platform shorts --seconds 30
python cli.py make --script my.json --engine mock                      # offline dry run, no voice service
```

Output: `jobs/<id>/out.mp4`. Re-running with `--job <id>` re-renders only the beats that changed.

## Pipeline

```
topic -> script.json (beats) -> beat audio + word timings -> plan.json (shots)
      -> overlay PNGs (Chromium) + captions (ASS) -> per-beat FFmpeg segments
      -> concat -> voice + SFX mix -> loudnorm -> out.mp4
```

Every stage writes its artifact into `jobs/<id>/`.

## Sound effects

`library/sfx/manifest.json` maps roles (`whoosh`, `pop`, `hit`, `tick`) to files.
`python cli.py sfx-bootstrap` generates simple placeholder sounds with FFmpeg (own work, CC0).
For a better result, download real ones from free-license sources (Pixabay, Freesound with the
CC0 filter, Mixkit), put them in `library/sfx/`, and record `source`, `license` and `peak_s`
(seconds into the sample where the main hit lands, used to align whooshes to cuts) in the manifest.
Check each sound's license before posting, especially for client work.

## Music licensing

Only tracks listed in `library/music/manifest.json` will be used once the music bed is built.

## Phases

| Phase | Goal | State |
|---|---|---|
| 0 | Environment + benchmark | scripts ready, benchmark pending on your laptop |
| 1 | Script JSON -> voice -> clips -> captioned reel | done (mock-tested) |
| 2 | Brand beats, SFX, LLM script | done (fonts and live APIs untested) |
| 3 | Web UI (FastAPI + htmx): preview, swap clip, re-render a beat | next |
| 4 | CLIP clip ranking, music bed with ducking, MCP server for Antigravity | later |
