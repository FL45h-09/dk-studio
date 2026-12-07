"""Asset stage: footage listing, proxy creation and clip picking.

Every source clip is normalized once into cache/proxies/ as 1080x1920 @ 30 fps (no audio).
Renders only ever read proxies, so 4K sources are decoded exactly once.

Quality filter today: clips shorter than MIN_CLIP_S are skipped. Blur / shake / darkness checks
and CLIP-based ranking are planned (Phase 4).
"""
from __future__ import annotations

import hashlib
import random
from collections import Counter
from pathlib import Path

from .config import CANVAS_H, CANVAS_W, FPS, cache_dir, footage_dir
from .ffutil import probe_duration, probe_size, run

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MIN_CLIP_S = 1.0
PROXY_VERSION = "v1"


def list_clips(category: str) -> list[Path]:
    folder = footage_dir() / category
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in VIDEO_EXT)


def proxy_path(src: Path) -> Path:
    st = src.stat()
    key = hashlib.sha1(f"{src.resolve()}|{st.st_size}|{st.st_mtime_ns}|{PROXY_VERSION}".encode()).hexdigest()[:16]
    return cache_dir() / "proxies" / f"{key}.mp4"


def _video_filter(width: int, height: int) -> str:
    size = f"{CANVAS_W}:{CANVAS_H}"
    if width / height < 0.6:  # already portrait: cover + center crop
        return f"scale={size}:force_original_aspect_ratio=increase,crop={size},fps={FPS},format=yuv420p"
    # landscape / square: blurred fill behind the sharp frame (blur is done on a tiny copy: cheap)
    small = f"{CANVAS_W // 10}:{CANVAS_H // 10}"
    return (
        f"split[a][b];"
        f"[a]scale={small}:force_original_aspect_ratio=increase,crop={small},boxblur=4:2,scale={size}[bg];"
        f"[b]scale={size}:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},format=yuv420p"
    )


def make_proxy(src: Path) -> Path:
    out = proxy_path(src)
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    w, h = probe_size(src)
    tmp = out.with_suffix(".tmp.mp4")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-an",
        "-vf", _video_filter(w, h), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-g", str(FPS), "-movflags", "+faststart", str(tmp),
    ])
    tmp.replace(out)
    return out


class ClipPicker:
    """Least-used-first clip picking inside a category, deterministic for a given seed."""

    def __init__(self, seed: str | int = 0):
        self.rng = random.Random(str(seed))
        self.uses: Counter[Path] = Counter()
        self._bad: set[Path] = set()

    def next(self, category: str) -> tuple[Path, float, int]:
        """Return (proxy_path, proxy_duration_s, times_this_clip_was_used_before_incl_now)."""
        clips = [c for c in list_clips(category) if c not in self._bad]
        if not clips:
            raise ValueError(f"No usable clips in category '{category}' under {footage_dir()}")
        self.rng.shuffle(clips)
        clips.sort(key=lambda c: self.uses[c])  # stable: ties keep the shuffled order
        for src in clips:
            proxy = make_proxy(src)
            dur = probe_duration(proxy)
            if dur < MIN_CLIP_S:
                self._bad.add(src)
                continue
            self.uses[src] += 1
            return proxy, dur, self.uses[src]
        raise ValueError(f"All clips in category '{category}' are shorter than {MIN_CLIP_S}s")
