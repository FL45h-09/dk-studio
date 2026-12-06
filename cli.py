"""reel-studio command line.

  python cli.py doctor
  python cli.py validate examples/script.example.json
  python cli.py voice-test "Namaste, yeh ek test hai" [--voice en-IN-NeerjaNeural]
  python cli.py make --script script.json --brand tue --platform reels
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from core import config
from core.script import missing_categories, validate_script


def cmd_doctor(_: argparse.Namespace) -> int:
    ok = True

    def check(label: str, passed: bool, hint: str = "") -> None:
        nonlocal ok
        print(f"[{'ok' if passed else '!!'}] {label}" + ("" if passed or not hint else f"  -> {hint}"))
        ok = ok and passed

    check("Python >= 3.10", sys.version_info >= (3, 10), f"found {sys.version.split()[0]}")
    ffmpeg = shutil.which("ffmpeg")
    check("ffmpeg on PATH", ffmpeg is not None, "run scripts/setup_windows.ps1")
    if ffmpeg:
        out = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        check("libx264 encoder", "libx264" in out)
        print(f"     h264_amf (AMD hardware encoder) listed: {'h264_amf' in out}")
    for mod in ("edge_tts", "jsonschema"):
        try:
            __import__(mod)
            check(f"python module {mod}", True)
        except ImportError:
            check(f"python module {mod}", False, "pip install -r requirements.txt")

    brand_dir = config.BRANDS_DIR / "tue"
    for name in ("brand.json", "logo.svg", "tue-base.css"):
        check(f"brands/tue/{name}", (brand_dir / name).exists(), "add this file")
    fonts = list((brand_dir / "fonts").glob("*.[to]tf")) if (brand_dir / "fonts").exists() else []
    check("brand fonts (.ttf/.otf)", len(fonts) > 0, "add Manrope, DM Sans, Instrument Serif")

    cats = [p for p in config.FOOTAGE_DIR.iterdir() if p.is_dir()] if config.FOOTAGE_DIR.exists() else []
    check("footage category folders", len(cats) > 0, "create library/footage/<category>/ and add clips")
    for c in sorted(cats):
        n = len([f for f in c.iterdir() if f.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"}])
        print(f"     {c.name}: {n} clips")
    return 0 if ok else 1


def cmd_validate(args: argparse.Namespace) -> int:
    script = config.load_json(Path(args.script))
    problems = validate_script(script)
    if problems:
        print("Invalid script:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("Script is valid.")
    missing = missing_categories(script)
    if missing:
        print(f"Warning: no footage folder for categories: {', '.join(missing)}")
    return 0


def cmd_voice_test(args: argparse.Namespace) -> int:
    from core.voice import DEFAULT_VOICE, synthesize

    out = config.JOBS_DIR / "voice-test" / "voice.mp3"
    words = synthesize(args.text, out, voice=args.voice or DEFAULT_VOICE)
    config.save_json(out.with_name("words.json"), {"words": words})
    print(f"Wrote {out} and words.json ({len(words)} words).")
    return 0


def cmd_make(args: argparse.Namespace) -> int:
    script = config.load_json(Path(args.script))
    problems = validate_script(script)
    if problems:
        print("Invalid script:", *problems, sep="\n  - ")
        return 1
    job_dir = config.JOBS_DIR / uuid.uuid4().hex[:8]
    config.save_json(job_dir / "script.json", script)
    config.save_json(job_dir / "job.json", {"brand": args.brand, "platform": args.platform})
    print(f"Job created at {job_dir}.")
    print("Pipeline stages (plan, assets, overlays, render) are not implemented yet: see README phases.")
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(prog="reel")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor").set_defaults(func=cmd_doctor)

    p = sub.add_parser("validate")
    p.add_argument("script")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("voice-test")
    p.add_argument("text")
    p.add_argument("--voice")
    p.set_defaults(func=cmd_voice_test)

    p = sub.add_parser("make")
    p.add_argument("--script", required=True)
    p.add_argument("--brand", default="tue")
    p.add_argument("--platform", choices=config.PLATFORMS, default="reels")
    p.set_defaults(func=cmd_make)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
