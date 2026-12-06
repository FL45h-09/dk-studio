"""Paths and shared helpers."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRANDS_DIR = ROOT / "brands"
FOOTAGE_DIR = ROOT / "library" / "footage"
MUSIC_DIR = ROOT / "library" / "music"
CACHE_DIR = ROOT / "library" / "cache"
JOBS_DIR = ROOT / "jobs"
SCHEMA_PATH = ROOT / "schemas" / "script.schema.json"

PLATFORMS = ("reels", "shorts")


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_brand(name: str) -> dict:
    return load_json(BRANDS_DIR / name / "brand.json")
