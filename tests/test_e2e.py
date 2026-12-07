"""End-to-end render with generated stand-in clips and the offline mock voice.

Skipped automatically when ffmpeg or Playwright's Chromium is not available.
"""
import shutil
import subprocess

import pytest

from core.config import ROOT, load_json
from core.ffutil import has_audio, probe_duration, probe_size

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg")


def _chromium_ok() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            from pathlib import Path
            return Path(pw.chromium.executable_path).exists()
    except Exception:
        return False


@pytest.mark.skipif(not _chromium_ok(), reason="needs playwright chromium")
def test_full_pipeline_with_mock_voice(tmp_path, monkeypatch):
    for var, sub in (("REEL_FOOTAGE_DIR", "footage"), ("REEL_SFX_DIR", "sfx"),
                     ("REEL_CACHE_DIR", "cache"), ("REEL_JOBS_DIR", "jobs")):
        monkeypatch.setenv(var, str(tmp_path / sub))

    def clip(path, size, secs):
        path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"testsrc2=size={size}:rate=30:duration={secs}", "-pix_fmt", "yuv420p", str(path)], check=True)

    clip(tmp_path / "footage/garden/g.mp4", "1080x1920", 6)
    clip(tmp_path / "footage/interiors/i.mp4", "1920x1080", 6)  # landscape -> blurred fill
    clip(tmp_path / "footage/architecture/a.mp4", "1080x1920", 6)

    from core.pipeline import run_job
    from core.sfx import bootstrap

    assert set(bootstrap()) == {"whoosh", "pop", "hit", "tick"}
    script = load_json(ROOT / "examples" / "script.example.json")
    logs = []
    out = run_job(script, platform="shorts", engine="mock", job_id="e2e", log=logs.append)

    assert probe_size(out) == (1080, 1920)
    assert has_audio(out)
    job = tmp_path / "jobs" / "e2e"
    plan = load_json(job / "plan.json")
    assert probe_duration(out) == pytest.approx(plan["total_duration"], abs=0.6)
    assert any("sfx cues" in line and "11" in line for line in logs)

    # second run on the same job re-renders nothing
    logs.clear()
    run_job(script, platform="shorts", engine="mock", job_id="e2e", log=logs.append)
    assert sum("unchanged, skipped" in line for line in logs) == len(script["beats"])
