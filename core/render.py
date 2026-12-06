"""Render stage: plan + overlays + audio -> out.mp4 (FFmpeg only).

Contract:
  - One FFmpeg process per beat (libx264 -preset veryfast, yuv420p), written to jobs/<id>/segments/.
  - Overlays composited with FFmpeg overlay filter (fade / slide-up via expressions).
  - Segments joined with the concat demuxer and -c copy; then audio mix: voice-over,
    ducked music from library/music/manifest.json, loudness normalized to about -14 LUFS.
  - Skip segments whose inputs did not change, so re-renders are cheap.
"""
from __future__ import annotations

from pathlib import Path


def render_job(job_dir: Path) -> Path:
    raise NotImplementedError("Phase 1")
