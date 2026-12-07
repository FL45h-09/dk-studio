"""Captions: word timings -> ASS subtitle text (word-by-word highlight, chunks of up to 3 words).

ASS is rendered by FFmpeg's libass, so no browser is involved. libass picks fonts from the
`fontsdir` we pass (brands/<name>/fonts copied into the job); if a font is missing it falls back
to a default face, which still renders.
"""
from __future__ import annotations

from .config import CANVAS_H, CANVAS_W

MAX_WORDS = 3
END_PUNCT = (".", "!", "?", ",", ";", ":", "।")


def ass_color(hex_color: str, alpha: int = 0) -> str:
    """'#RRGGBB' -> ASS '&HAABBGGRR'."""
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def ass_time(seconds: float) -> str:
    cs = int(round(max(seconds, 0) * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, c = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def _esc(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def chunk_words(words: list[dict]) -> list[list[dict]]:
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= MAX_WORDS or w["text"].endswith(END_PUNCT):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def build_ass(words: list[dict], colors: dict, safe: dict, font: str = "Manrope", size: int = 68) -> str:
    base = ass_color(colors["on_video"])
    hi = ass_color(colors["caption_highlight"])
    margin_v = safe["bottom"] - 40
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {CANVAS_W}\nPlayResY: {CANVAS_H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,{font},{size},{base},{base},&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,2,2,"
        f"{safe['left']},{safe['right']},{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = []
    for chunk in chunk_words(words):
        for i, active in enumerate(chunk):
            start = active["start"]
            end = chunk[i + 1]["start"] if i + 1 < len(chunk) else active["end"] + 0.08
            parts = []
            for j, w in enumerate(chunk):
                text = _esc(w["text"])
                parts.append(f"{{\\c{hi}&}}{text}{{\\c{base}&}}" if j == i else text)
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Cap,,0,0,0,,{' '.join(parts)}")
    return header + "\n".join(lines) + "\n"
