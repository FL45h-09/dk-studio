"""Pipeline: script -> out.mp4. Each stage writes its artifact into jobs/<id>/ (re-runnable)."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Callable

from . import brand as brand_mod
from .assets import ClipPicker
from .captions import build_ass
from .config import jobs_dir, load_json, save_json
from .overlays import render_overlays
from .plan import build_plan
from .render import render_job
from .script import missing_categories, unusable_categories, validate_script
from .voice import synthesize_beats


def run_job(script: dict, brand_name: str = "tue", platform: str = "reels", engine: str = "edge",
            job_id: str | None = None, log: Callable[[str], None] = print) -> Path:
    problems = validate_script(script)
    if problems:
        raise ValueError("Invalid script:\n  - " + "\n  - ".join(problems))
    missing = missing_categories(script)
    if missing:
        raise ValueError(f"No footage folder for categories: {', '.join(missing)}")
    empty = unusable_categories(script)
    if empty:
        raise ValueError(f"No video clips in categories: {', '.join(empty)}")

    job_id = job_id or uuid.uuid4().hex[:8]
    job_dir = jobs_dir() / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    brand = brand_mod.load(brand_name)
    save_json(job_dir / "script.json", script)
    save_json(job_dir / "job.json", {"brand": brand_name, "platform": platform, "engine": engine})
    log(f"job {job_id}: {len(script['beats'])} beats, platform={platform}, voice engine={engine}")

    log("voice-over...")
    voices = synthesize_beats(script, job_dir, engine=engine)
    durations = [v["duration"] for v in voices]

    log("planning shots (building clip proxies on first use)...")
    plan = build_plan(script, durations, ClipPicker(seed=job_id))
    save_json(job_dir / "plan.json", plan)

    log("brand overlays...")
    _, warnings = render_overlays(script, brand_name, brand, platform, job_dir / "overlays")
    for w in dict.fromkeys(warnings):
        log(f"  note: {w}")

    log("captions...")
    colors, _ = brand_mod.resolve_colors(brand)
    safe = brand["safe_zones_px"][platform]
    cap_dir = job_dir / "captions"
    cap_dir.mkdir(exist_ok=True)
    for i, v in enumerate(voices):
        (cap_dir / f"beat_{i + 1:02d}.ass").write_text(
            build_ass(v["words"], colors, safe, font=brand["fonts"]["headline"]["family"]), encoding="utf-8")

    log("rendering...")
    out = render_job(job_dir, log=log)
    log(f"done: {out}")
    return out
