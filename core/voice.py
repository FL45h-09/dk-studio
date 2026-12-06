"""Voice stage: text -> audio file + word timings (words.json).

Primary engine: edge-tts (free, online, returns word boundaries). It is an unofficial wrapper
around a Microsoft service, so it can change or break; Piper is the planned offline fallback.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

DEFAULT_VOICE = "en-IN-NeerjaNeural"  # placeholder: pick the best Hinglish voice in the voice test


async def _synthesize(text: str, voice: str, out_audio: Path) -> list[dict]:
    import edge_tts  # imported lazily so the CLI works without it

    # edge-tts >= 7 defaults to sentence boundaries; ask for words explicitly.
    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    words: list[dict] = []
    out_audio.parent.mkdir(parents=True, exist_ok=True)
    with open(out_audio, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append(
                    {
                        "text": chunk["text"],
                        "start": chunk["offset"] / 10_000_000,  # 100 ns units -> seconds
                        "end": (chunk["offset"] + chunk["duration"]) / 10_000_000,
                    }
                )
    return words


def synthesize(text: str, out_audio: Path, voice: str = DEFAULT_VOICE) -> list[dict]:
    """Write audio to out_audio and return word timings [{text, start, end}, ...]."""
    return asyncio.run(_synthesize(text, voice, out_audio))
