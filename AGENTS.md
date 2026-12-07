# AGENTS.md

Rules for AI agents (Antigravity or any other) working on or driving this repo.

## Hard constraints

- Target machine: Windows, 2 cores / 4 threads, 4 GB RAM. Keep peak RAM low.
- Free resources only. No paid APIs. Gemini free tier is allowed for script writing.
- No MoviePy, no Whisper, no local LLMs. Chromium (overlay rendering) must be closed before FFmpeg starts.
- One FFmpeg process per beat, then concat with `-c copy`. Never load whole videos into memory.

## How to make a reel (agent entry point)

1. Run `python cli.py doctor` once; fix anything marked `!!`.
2. Write a script JSON matching `schemas/script.schema.json` (see `examples/script.example.json`).
   When the user gives only a topic, write the script yourself: a `hook` beat, 2-5 `point` / `stat` /
   `word` beats, then a `cta` beat. Pick each `category` from the folder names under `library/footage/`.
   Voice-over is Roman-script Hinglish unless told otherwise. Never invent precise statistics.
3. `python cli.py validate <script.json>`
4. `python cli.py make --script <script.json> --brand tue --platform reels` (`shorts` for YouTube Shorts).
5. Output is `jobs/<id>/out.mp4`. To tweak, edit `jobs/<id>/script.json` and re-run with `--job <id>`.

Without an agent: `python cli.py make --topic "..."` writes the script with the Gemini free tier
(`GEMINI_API_KEY`).

## SFX

Roles: `whoosh` (cuts), `pop` (text reveals), `hit` (hero stat), `tick` (shot changes). They come from
`library/sfx/manifest.json`; `python cli.py sfx-bootstrap` generates placeholders. Never add a sound
without recording its source and license in the manifest.

## Conventions

- Python 3.10+, type hints, small modules under `core/`.
- Each stage reads/writes JSON in `jobs/<id>/`; stages must be re-runnable.
- Brand values come from `brands/<name>/brand.json`; never hard-code colors or font sizes.
- Add a test in `tests/` for every new schema or planning rule. `python -m pytest -q`.

## Do not

- Commit footage, music, SFX audio, renders or `jobs/` contents.
- Use a music track that is not in `library/music/manifest.json`.
- Invent brand colors: ask the user, or leave the TODO in `brand.json` (defaults apply).
