"""Paths and shared helpers.

Library folders can be redirected with environment variables (used by tests and by anyone who
keeps footage on another drive): REEL_FOOTAGE_DIR, REEL_MUSIC_DIR, REEL_SFX_DIR,
REEL_CACHE_DIR, REEL_JOBS_DIR.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRANDS_DIR = ROOT / "brands"
SCHEMA_PATH = ROOT / "schemas" / "script.schema.json"

PLATFORMS = ("reels", "shorts")
CANVAS_W, CANVAS_H, FPS = 1080, 1920, 30


def _dir(var: str, default: Path) -> Path:
    value = os.environ.get(var)
    return Path(value) if value else default


def footage_dir() -> Path:
    return _dir("REEL_FOOTAGE_DIR", ROOT / "library" / "footage")


def music_dir() -> Path:
    return _dir("REEL_MUSIC_DIR", ROOT / "library" / "music")


def sfx_dir() -> Path:
    return _dir("REEL_SFX_DIR", ROOT / "library" / "sfx")


def cache_dir() -> Path:
    return _dir("REEL_CACHE_DIR", ROOT / "library" / "cache")


def jobs_dir() -> Path:
    return _dir("REEL_JOBS_DIR", ROOT / "jobs")


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_brand(name: str) -> dict:
    return load_json(BRANDS_DIR / name / "brand.json")
