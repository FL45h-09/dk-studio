"""Script stage: topic -> beats JSON, and validation of any script JSON.

generate_script() uses the Gemini API free tier (GEMINI_API_KEY from https://aistudio.google.com).
Antigravity (or any agent) can skip it and write the JSON itself: see AGENTS.md.
Model is configurable with GEMINI_MODEL; free-tier model names and limits change, so check
Google's current docs if a call is rejected.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

from jsonschema import Draft202012Validator

from .assets import list_clips
from .config import SCHEMA_PATH, footage_dir, load_json

DEFAULT_MODEL = "gemini-2.5-flash"
WORDS_PER_SECOND = 2.4  # conversational Hinglish voice-over pace


def validate_script(script: dict) -> list[str]:
    """Return a list of human-readable problems (empty list means valid)."""
    validator = Draft202012Validator(load_json(SCHEMA_PATH))
    problems = []
    for err in sorted(validator.iter_errors(script), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(root)"
        problems.append(f"{where}: {err.message}")
    return problems


def available_categories(root: Path | None = None) -> list[str]:
    root = root or footage_dir()
    return sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []


def missing_categories(script: dict, root: Path | None = None) -> list[str]:
    """Categories used by beats that have no folder under the footage dir."""
    used = {b["category"] for b in script.get("beats", []) if "category" in b}
    return sorted(used - set(available_categories(root)))


def unusable_categories(script: dict) -> list[str]:
    """Categories that exist as folders but contain no video clips."""
    used = {b["category"] for b in script.get("beats", []) if "category" in b}
    return sorted(c for c in used if not list_clips(c))


def build_prompt(topic: str, language: str, seconds: int, categories: list[str]) -> str:
    words = int(seconds * WORDS_PER_SECOND)
    schema = json.dumps(load_json(SCHEMA_PATH), indent=1)
    return f"""You write short vertical-video scripts (Instagram Reels / YouTube Shorts) for an Indian
real-estate and home brand (architecture, interiors, home gardening, property).

Topic: {topic}
Language: {language}. For "hinglish" write natural conversational Hinglish in Roman script
(Hindi words in English letters, mixed with English), the way a friendly Indian creator talks.
Target length: about {seconds} seconds of voice-over, about {words} spoken words in total.

Structure: one "hook" beat first (a scroll-stopping first line), then 2-5 content beats ("point",
and use "stat" or "word" beats where they genuinely fit), then one "cta" beat last.
Rules:
- "vo" is exactly what the voice says: short sentences, no emojis, no hashtags, no stage directions.
- "category" MUST be one of: {', '.join(categories)}. Pick the folder that best matches the beat visually.
- hook / point / cta beats: give a "headline" of at most 7 words. Optional short "eyebrow" (2-3 words).
- stat beats: "hero_stat" is a short number like "42%" or "10+" or "Rs 2 Cr" (only use a real, well-known
  or clearly generic figure; never invent a precise statistic). Add a "support" line under 8 words.
- word beats: "hero_word" is ONE evocative word shown in large serif type.
- Output ONLY a JSON object matching this JSON Schema, with "topic" and "language" filled in:
{schema}
"""


def _gemini(prompt: str) -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set (create a free key at https://aistudio.google.com)")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8}}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"Gemini API error {err.code}: {err.read().decode(errors='replace')[:300]}") from err
    return data["candidates"][0]["content"]["parts"][0]["text"]


def generate_script(topic: str, language: str = "hinglish", seconds: int = 30,
                    categories: list[str] | None = None, llm: Callable[[str], str] | None = None,
                    max_attempts: int = 3) -> dict:
    """Topic -> validated script dict. `llm` can be injected (tests, other providers)."""
    categories = categories or available_categories()
    if not categories:
        raise RuntimeError(f"No footage categories found under {footage_dir()}")
    llm = llm or _gemini
    prompt = build_prompt(topic, language, seconds, categories)
    problems: list[str] = []
    for _ in range(max_attempts):
        text = llm(prompt if not problems else prompt + "\n\nYour previous answer was invalid:\n- "
                   + "\n- ".join(problems) + "\nReturn a corrected JSON object only.")
        try:
            script = json.loads(text)
        except json.JSONDecodeError as err:
            problems = [f"not valid JSON: {err}"]
            continue
        script.setdefault("topic", topic)
        script.setdefault("language", language)
        problems = validate_script(script)
        bad = sorted({b.get("category") for b in script.get("beats", [])} - set(categories))
        if bad:
            problems.append(f"unknown categories {bad}; allowed: {categories}")
        if not problems:
            return script
    raise RuntimeError("Could not get a valid script after retries:\n  - " + "\n  - ".join(problems))
