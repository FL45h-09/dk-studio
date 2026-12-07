"""Render stage: plan + overlays + captions + audio -> out.mp4 (FFmpeg only).

  1. One FFmpeg process per beat (libx264 veryfast): shots concatenated, overlay PNG faded and
     slid in, ASS captions burned in, voice-over as audio. Skipped when its inputs are unchanged.
  2. Segments joined with the concat demuxer and `-c copy`.
  3. Final audio pass (video stream copied): voice-over + SFX mix, then loudnorm to about -14 LUFS.

FFmpeg runs with cwd = job dir and relative names inside filters, which avoids the Windows
drive-letter / colon escaping problems of the subtitles filter.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Callable

from .config import BRANDS_DIR, FPS, load_json
from .ffutil import file_hash, run
from . import sfx as sfx_mod

REVEAL_AT_S = sfx_mod.REVEAL_AT_S
REVEAL_FADE_S = 0.35
SLIDE_PX = 40
SLIDE_S = 0.5


def _segment_cmd(beat: dict, n: int, overlay: str, ass: str, audio: str, out: str) -> list[str]:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for shot in beat["shots"]:
        cmd += ["-ss", f"{shot['start']}", "-t", f"{shot['duration']}", "-i", shot["clip"]]
    k = len(beat["shots"])
    d = beat["duration"]
    cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d}", "-i", overlay, "-i", audio]
    concat_in = "".join(f"[{i}:v]" for i in range(k))
    graph = (
        f"{concat_in}concat=n={k}:v=1:a=0[base];"
        f"[{k}:v]format=rgba,fade=t=in:st={REVEAL_AT_S}:d={REVEAL_FADE_S}:alpha=1[ov];"
        f"[base][ov]overlay=x=0:y='if(lt(t,{SLIDE_S}),{SLIDE_PX}*(1-t/{SLIDE_S}),0)':format=auto[v1];"
        f"[v1]ass={ass}:fontsdir=fonts[v];"
        f"[{k + 1}:a]aresample=48000,apad=whole_dur={d}[a]"
    )
    cmd += ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", f"{d}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", out]
    return cmd


def render_job(job_dir: Path, log: Callable[[str], None] = print) -> Path:
    plan = load_json(job_dir / "plan.json")
    words = load_json(job_dir / "words.json")["beats"]
    job = load_json(job_dir / "job.json")

    # fonts for libass: copied into the job so the filter can use a short relative path
    fonts_src = BRANDS_DIR / job["brand"] / "fonts"
    fonts_dst = job_dir / "fonts"
    fonts_dst.mkdir(exist_ok=True)
    if fonts_src.is_dir():
        for f in fonts_src.iterdir():
            if f.suffix.lower() in {".ttf", ".otf"} and not (fonts_dst / f.name).exists():
                shutil.copy2(f, fonts_dst / f.name)

    seg_dir = job_dir / "segments"
    seg_dir.mkdir(exist_ok=True)
    segments = []
    for beat in plan["beats"]:
        n = beat["index"] + 1
        overlay, ass = f"overlays/beat_{n:02d}.png", f"captions/beat_{n:02d}.ass"
        audio = Path(words[beat["index"]]["audio"])
        audio_rel = str(audio.relative_to(job_dir)).replace("\\", "/")
        out = f"segments/seg_{n:02d}.mp4"
        cmd = _segment_cmd(beat, n, overlay, ass, audio_rel, out)
        sig = hashlib.sha1(" ".join(cmd).encode() + b"".join(
            file_hash(job_dir / p).encode() for p in (overlay, ass, audio_rel))).hexdigest()
        sig_file = job_dir / f"segments/seg_{n:02d}.sig"
        if (job_dir / out).exists() and sig_file.exists() and sig_file.read_text() == sig:
            log(f"beat {n}/{len(plan['beats'])}: unchanged, skipped")
        else:
            log(f"beat {n}/{len(plan['beats'])}: rendering ({beat['duration']:.1f}s, {len(beat['shots'])} shots)")
            run(cmd, cwd=job_dir)
            sig_file.write_text(sig)
        segments.append(out)

    (job_dir / "segments" / "list.txt").write_text("".join(f"file 'seg_{i + 1:02d}.mp4'\n" for i in range(len(segments))))
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", "segments/list.txt", "-c", "copy", "joined.mp4"], cwd=job_dir)

    # final audio pass: voice + sfx, loudness normalization; video stream is copied
    sounds = sfx_mod.load_sounds()
    cues = sfx_mod.build_cues(plan)
    mix, extra = sfx_mod.mix_filter(cues, sounds)
    log(f"mixing audio: {sum(1 for c in cues if c['role'] in sounds)} sfx cues"
        + ("" if sounds else " (no SFX found: run `python cli.py sfx-bootstrap`)"))
    final_cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", "joined.mp4"]
    for p in extra:
        final_cmd += ["-i", str(p)]
    final_cmd += ["-filter_complex", mix + ";[mix]loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
                  "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                  "-ar", "48000", "-movflags", "+faststart", "out.mp4"]
    run(final_cmd, cwd=job_dir)
    return job_dir / "out.mp4"
