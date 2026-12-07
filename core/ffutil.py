"""Small FFmpeg / ffprobe helpers (subprocess only, nothing is loaded into memory)."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


def run(cmd: list[str], cwd: Path | None = None) -> None:
    """Run a command, raising RuntimeError with the tail of stderr on failure."""
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-12:])
        raise RuntimeError(f"command failed ({cmd[0]}): {tail}")


def _probe(path: Path) -> dict:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {proc.stderr.strip()[-300:]}")
    return json.loads(proc.stdout)


def probe_duration(path: Path) -> float:
    return float(_probe(path)["format"]["duration"])


def probe_size(path: Path) -> tuple[int, int]:
    for stream in _probe(path)["streams"]:
        if stream.get("codec_type") == "video":
            return int(stream["width"]), int(stream["height"])
    raise RuntimeError(f"no video stream in {path}")


def has_audio(path: Path) -> bool:
    return any(s.get("codec_type") == "audio" for s in _probe(path)["streams"])


def file_hash(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()
