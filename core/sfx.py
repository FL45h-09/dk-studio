"""Sound effects for transitions and micro-interactions.

Roles (library/sfx/manifest.json maps each role to a file):
  whoosh  every beat cut (its peak is aligned to the cut)
  pop     text reveal on headline / word / cta beats
  hit     hero stat reveal
  tick    soft tick on shot changes inside a beat

`python cli.py sfx-bootstrap` synthesizes simple placeholder sounds with FFmpeg (own work, CC0).
For better results download real ones from free-license sources (Pixabay, Freesound CC0 filter,
Mixkit), drop them in library/sfx/ and record source + license in manifest.json.
"""
from __future__ import annotations

from pathlib import Path

from .config import load_json, save_json, sfx_dir
from .ffutil import probe_duration, run

ROLES = ("whoosh", "pop", "hit", "tick")
REVEAL_AT_S = 0.15  # overlay fade-in starts here (keep in sync with render.py)

# role -> (ffmpeg aevalsrc expression, duration s, peak offset s)
_SYNTH = {
    "whoosh": ("anoisesrc=d=0.7:c=pink:a=0.6,highpass=f=250,lowpass=f=7000,"
               "afade=t=in:d=0.35,afade=t=out:st=0.35:d=0.35", 0.7, 0.35),
    "pop": ("aevalsrc='sin(2*PI*(500+900*exp(-t*45))*t)*exp(-t*38)':d=0.18", 0.18, 0.0),
    "hit": ("aevalsrc='sin(2*PI*(45+110*exp(-t*8))*t)*exp(-t*7)+0.25*sin(2*PI*900*t)*exp(-t*60)':d=0.6", 0.6, 0.0),
    "tick": ("aevalsrc='sin(2*PI*1900*t)*exp(-t*140)':d=0.06", 0.06, 0.0),
}
# mix level of each role relative to the voice-over (linear gain)
GAIN = {"whoosh": 0.35, "pop": 0.5, "hit": 0.6, "tick": 0.25}


def bootstrap(overwrite: bool = False) -> list[str]:
    """Generate placeholder SFX + manifest. Returns the roles written."""
    folder = sfx_dir()
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / "manifest.json"
    manifest = load_json(manifest_path) if manifest_path.exists() else {"sounds": {}}
    written = []
    for role, (src, _dur, peak) in _SYNTH.items():
        out = folder / f"{role}.wav"
        if role in manifest["sounds"] and out.exists() and not overwrite:
            continue
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", src,
             "-af", "volume=0.9,alimiter=limit=0.9", "-ar", "48000", "-ac", "2", str(out)])
        manifest["sounds"][role] = {"file": out.name, "peak_s": peak, "source": "generated with FFmpeg",
                                    "license": "CC0 (generated for this project)"}
        written.append(role)
    save_json(manifest_path, manifest)
    return written


def load_sounds() -> dict[str, dict]:
    """Roles that have a usable file: {role: {path, peak_s, duration}}."""
    manifest_path = sfx_dir() / "manifest.json"
    if not manifest_path.exists():
        return {}
    sounds = {}
    for role, meta in load_json(manifest_path).get("sounds", {}).items():
        path = sfx_dir() / meta["file"]
        if role in ROLES and path.exists():
            sounds[role] = {"path": path, "peak_s": float(meta.get("peak_s", 0.0)), "duration": probe_duration(path)}
    return sounds


def build_cues(plan: dict) -> list[dict]:
    """Cue list [{role, at}] on the global timeline (seconds; `at` is when the sample starts)."""
    cues = []
    for beat in plan["beats"]:
        start = beat["start"]
        if beat["index"] > 0:
            cues.append({"role": "whoosh", "peak_at": start})
        cues.append({"role": "hit" if beat["type"] == "stat" else "pop", "at": start + REVEAL_AT_S})
        t = start
        for shot in beat["shots"][:-1]:
            t += shot["duration"]
            cues.append({"role": "tick", "at": t})
    return cues


def mix_filter(cues: list[dict], sounds: dict[str, dict], voice_label: str = "0:a",
               sfx_first_input: int = 1) -> tuple[str, list[Path]]:
    """Build the audio filter graph mixing voice-over with SFX.

    Returns (filter_complex, extra_input_paths). The graph outputs [mix]. Cues whose role has no
    sound are skipped. Each role's file is one input, split once per cue.
    """
    by_role: dict[str, list[float]] = {}
    for cue in cues:
        snd = sounds.get(cue["role"])
        if not snd:
            continue
        at = cue["at"] if "at" in cue else cue["peak_at"] - snd["peak_s"]
        by_role.setdefault(cue["role"], []).append(max(at, 0.0))
    inputs: list[Path] = []
    parts = [f"[{voice_label}]aresample=48000,aformat=channel_layouts=stereo[vo]"]
    labels = ["[vo]"]
    for role, times in by_role.items():
        idx = sfx_first_input + len(inputs)
        inputs.append(sounds[role]["path"])
        split = "".join(f"[{role}_s{k}]" for k in range(len(times)))
        parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={GAIN[role]},"
                     f"asplit={len(times)}{split}" if len(times) > 1 else
                     f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={GAIN[role]}[{role}_s0]")
        for k, at in enumerate(times):
            ms = int(round(at * 1000))
            parts.append(f"[{role}_s{k}]adelay={ms}|{ms}[{role}_d{k}]")
            labels.append(f"[{role}_d{k}]")
    parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first:dropout_transition=0[mix]")
    return ";".join(parts), inputs
