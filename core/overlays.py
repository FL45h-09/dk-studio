"""Overlay stage: beat text -> transparent PNGs using the brand type scale.

Preferred: headless Chromium (Playwright) rendering HTML + brands/<name>/tue-base.css, so the
brand is pixel-faithful. Run it alone and close the browser before FFmpeg starts (4 GB RAM).
Fallback: Pillow with the Raqm layout engine.
Also renders word-by-word caption frames or an ASS subtitle file.
"""
from __future__ import annotations

from pathlib import Path


def render_beat_overlay(beat: dict, brand: dict, platform: str, out_png: Path) -> Path:
    raise NotImplementedError("Phase 2")
