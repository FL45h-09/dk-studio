"""Asset stage: footage picking, quality filtering and proxy creation.

Contract:
  - Normalize every source clip once into library/cache/ as 1080x1920, 30 fps (blur-fill or
    center crop for landscape sources). Renders only ever read proxies.
  - Reject clips that are too blurry, too dark or too shaky (cheap FFmpeg/OpenCV checks).
  - Phase 4: rank clips inside a category with a small CLIP model (ONNX), embeddings cached.
"""
from __future__ import annotations

from pathlib import Path


def list_clips(category: str) -> list[Path]:
    raise NotImplementedError("Phase 1")


def make_proxy(src: Path) -> Path:
    raise NotImplementedError("Phase 1")
