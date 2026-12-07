"""reel-studio command line.

  python cli.py doctor
  python cli.py validate examples/script.example.json
  python cli.py sfx-bootstrap                      # generate placeholder SFX
  python cli.py voice-test "Namaste, yeh ek test hai" [--voice en-IN-NeerjaNeural]
  python cli.py generate "Small balcony garden ideas" --seconds 30 --out script.json
  python cli.py make --script script.json --brand tue --platform reels
  python cli.py make --topic "Small balcony garden ideas" --platform shorts
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from core import config
from core.script import (available_categories, generate_script, missing_categories, unusable_categories,
                         validate_script)


def cmd_doctor(_: argparse.Namespace) -> int:
    ok = True

    def check(label: str, passed: bool, hint: str = "", required: bool = True) -> None:
        nonlocal ok
        mark = "ok" if passed else ("!!" if required else "--")
        print(f"[{mark}] {label}" + ("" if passed or not hint else f"  -> {hint}"))
        ok = ok and (passed or not required)

    check("Python >= 3.10", sys.version_info >= (3, 10), f"found {sys.version.split()[0]}")
    ffmpeg = shutil.which("ffmpeg")
    check("ffmpeg on PATH", ffmpeg is not None, "run scripts/setup_windows.ps1")
    check("ffprobe on PATH", shutil.which("ffprobe") is not None, "installed together with ffmpeg")
    if ffmpeg:
        enc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        flt = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        check("libx264 encoder", "libx264" in enc)
        check("libass (ass filter) for captions", " ass " in flt, "use a full FFmpeg build (gyan.dev)")
        check("loudnorm filter", "loudnorm" in flt)
        print(f"     h264_amf (AMD hardware encoder) listed: {'h264_amf' in enc}")
    for mod in ("edge_tts", "jsonschema", "playwright"):
        try:
            __import__(mod)
            check(f"python module {mod}", True)
        except ImportError:
            check(f"python module {mod}", False, "pip install -r requirements.txt")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            pw.chromium.executable_path  # noqa: B018 (raises if browsers are not installed)
            check("playwright chromium", Path(pw.chromium.executable_path).exists(),
                  "python -m playwright install chromium")
    except Exception:
        check("playwright chromium", False, "python -m playwright install chromium")

    brand_dir = config.BRANDS_DIR / "tue"
    check("brands/tue/brand.json", (brand_dir / "brand.json").exists())
    check("brands/tue/logo.svg", (brand_dir / "logo.svg").exists(), "optional: logo is skipped if missing", required=False)
    fonts = list((brand_dir / "fonts").glob("*.[to]tf")) if (brand_dir / "fonts").exists() else []
    check("brand fonts (.ttf/.otf)", len(fonts) > 0, "add Manrope, DM Sans, Instrument Serif (fallback fonts are used)", required=False)

    from core.sfx import ROLES, load_sounds
    sounds = load_sounds()
    check("sfx (" + ", ".join(sorted(sounds)) + ")" if sounds else "sfx library", all(r in sounds for r in ROLES),
          "python cli.py sfx-bootstrap, or add real free-license sounds + manifest", required=False)

    cats = available_categories()
    check("footage category folders", len(cats) > 0, f"create {config.footage_dir()}/<category>/ and add clips")
    from core.assets import list_clips
    for c in cats:
        print(f"     {c}: {len(list_clips(c))} clips")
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


def cmd_sfx_bootstrap(args: argparse.Namespace) -> int:
    from core.sfx import bootstrap
    written = bootstrap(overwrite=args.overwrite)
    print(f"Generated: {', '.join(written)}" if written else "SFX already present (use --overwrite to regenerate).")
    print(f"Folder: {config.sfx_dir()}  (replace with real free-license sounds any time; edit manifest.json)")
    return 0


def cmd_voice_test(args: argparse.Namespace) -> int:
    from core.voice import DEFAULT_VOICE, synthesize

    out = config.jobs_dir() / "voice-test" / "voice.mp3"
    words = synthesize(args.text, out, voice=args.voice or DEFAULT_VOICE, engine=args.engine)
    config.save_json(out.with_name("words.json"), {"words": words})
    print(f"Wrote {out} and words.json ({len(words)} words).")
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    script = generate_script(args.topic, language=args.language, seconds=args.seconds)
    text = json.dumps(script, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)
    return 0


def cmd_make(args: argparse.Namespace) -> int:
    from core.pipeline import run_job

    if bool(args.script) == bool(args.topic):
        print("Give exactly one of --script or --topic.")
        return 1
    if args.script:
        script = config.load_json(Path(args.script))
    else:
        script = generate_script(args.topic, language=args.language, seconds=args.seconds)
    try:
        out = run_job(script, brand_name=args.brand, platform=args.platform, engine=args.engine, job_id=args.job)
    except (ValueError, RuntimeError) as err:
        print(f"Error: {err}")
        return 1
    print(f"\nReel ready: {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="reel")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor").set_defaults(func=cmd_doctor)

    p = sub.add_parser("validate")
    p.add_argument("script")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("sfx-bootstrap")
    p.add_argument("--overwrite", action="store_true")
    p.set_defaults(func=cmd_sfx_bootstrap)

    p = sub.add_parser("voice-test")
    p.add_argument("text")
    p.add_argument("--voice")
    p.add_argument("--engine", choices=("edge", "mock"), default="edge")
    p.set_defaults(func=cmd_voice_test)

    p = sub.add_parser("generate")
    p.add_argument("topic")
    p.add_argument("--language", default="hinglish")
    p.add_argument("--seconds", type=int, default=30)
    p.add_argument("--out")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("make")
    p.add_argument("--script")
    p.add_argument("--topic")
    p.add_argument("--language", default="hinglish")
    p.add_argument("--seconds", type=int, default=30)
    p.add_argument("--brand", default="tue")
    p.add_argument("--platform", choices=config.PLATFORMS, default="reels")
    p.add_argument("--engine", choices=("edge", "mock"), default="edge")
    p.add_argument("--job", help="reuse a job id to resume / re-render only changed beats")
    p.set_defaults(func=cmd_make)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
