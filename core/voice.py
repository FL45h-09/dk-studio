"""Voice stage: beat text -> audio file + word timings.

Engines:
  edge   edge-tts (free, online, word boundaries). Unofficial wrapper around a Microsoft
         service, so it can change or break. Piper is the planned offline fallback.
  mock   offline stand-in (soft tone + estimated word timings) for tests and dry runs.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from .config import save_json
from .ffutil import probe_duration, run

TAIL_S = 0.25  # breathing room after each beat's voice-over

VOICES = {
    "hinglish": "en-IN-NeerjaNeural",  # placeholder: confirm in a voice test with real lines
    "en-in": "en-IN-NeerjaNeural",
    "hi-in": "hi-IN-SwaraNeural",
}
DEFAULT_VOICE = VOICES["hinglish"]


def pick_voice(script: dict) -> str:
    return script.get("voice") or VOICES.get(script.get("language", "").lower(), DEFAULT_VOICE)


async def _edge(text: str, voice: str, out_audio: Path) -> list[dict]:
    import edge_tts  # lazy: the CLI works without it

    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    words: list[dict] = []
    with open(out_audio, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 10_000_000,  # 100 ns units -> seconds
                    "end": (chunk["offset"] + chunk["duration"]) / 10_000_000,
                })
    return words


def estimate_words(text: str, total: float) -> list[dict]:
    """Spread words over `total` seconds in proportion to their length."""
    tokens = text.split()
    if not tokens:
        return []
    weights = [len(t) + 2 for t in tokens]
    scale = total / sum(weights)
    words, t = [], 0.0
    for tok, w in zip(tokens, weights):
        words.append({"text": tok, "start": round(t, 3), "end": round(t + w * scale, 3)})
        t += w * scale
    return words


def _mock(text: str, out_audio: Path) -> list[dict]:
    tokens = text.split()
    total = sum(0.12 + 0.055 * len(t) for t in tokens) + 0.2
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
         f"sine=frequency=220:duration={total:.3f}", "-af", "volume=0.05", "-ar", "48000", str(out_audio)])
    return estimate_words(text, total - 0.2)


def synthesize(text: str, out_audio: Path, voice: str = DEFAULT_VOICE, engine: str = "edge") -> list[dict]:
    """Write audio to out_audio; return word timings [{text, start, end}, ...] in seconds."""
    out_audio.parent.mkdir(parents=True, exist_ok=True)
    if engine == "mock":
        return _mock(text, out_audio.with_suffix(".wav") if out_audio.suffix != ".wav" else out_audio)
    words = asyncio.run(_edge(text, voice, out_audio))
    if not words:  # some voices return no word boundaries: fall back to an estimate
        words = estimate_words(text, probe_duration(out_audio))
    return words


def synthesize_beats(script: dict, job_dir: Path, engine: str = "edge") -> list[dict]:
    """One audio file per beat. Returns [{audio, duration, words}] and writes words.json."""
    voice = pick_voice(script)
    results = []
    for i, beat in enumerate(script["beats"]):
        ext = ".wav" if engine == "mock" else ".mp3"
        audio = job_dir / "beats" / f"beat_{i + 1:02d}{ext}"
        words = synthesize(beat["vo"], audio, voice=voice, engine=engine)
        results.append({"audio": str(audio), "duration": round(probe_duration(audio) + TAIL_S, 3), "words": words})
    save_json(job_dir / "words.json", {"voice": voice, "engine": engine, "beats": results})
    return results
