# AGENTS.md

Rules for AI agents (Antigravity or any other) working on or driving this repo.

## Hard constraints

- Target machine: Windows, 2 cores / 4 threads, 4 GB RAM. Keep peak RAM low.
- Free resources only. No paid APIs. Gemini free tier is allowed for script writing.
- No MoviePy, no Whisper, no local LLMs, no headless Chromium running at the same time as FFmpeg.
- Render one beat per FFmpeg process, then concat with `-c copy`.
- Never load whole videos into memory. Always stream through FFmpeg.

## How to make a reel (agent entry point)

1. Write a script JSON that matches `schemas/script.schema.json` (see `examples/script.example.json`).
2. Run `python cli.py validate <script.json>`.
3. Run `python cli.py make --script <script.json> --brand tue --platform reels`
   (`--platform shorts` for YouTube Shorts).
4. Output lands in `jobs/<id>/out.mp4`.

When the user gives only a topic, you (the agent) write the script JSON yourself: a hook beat,
2-5 content beats (use `stat` or `word` beats where they fit), then a `cta` beat. Pick `category`
from the folder names under `library/footage/`.

## Conventions

- Python 3.10+, type hints, small modules under `core/`.
- Each stage reads/writes JSON in `jobs/<id>/`; stages must be re-runnable.
- Brand values come from `brands/<name>/brand.json`; never hard-code colors or font sizes.
- Add a test in `tests/` for every new schema or planning rule.

## Do not

- Commit footage, music, renders or `jobs/` contents.
- Use a music track that is not in `library/music/manifest.json`.
- Invent brand colors: ask the user, or leave the TODO in `brand.json`.
