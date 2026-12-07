"""Overlay stage: beat text -> full-frame transparent PNGs using the brand type scale.

Headless Chromium (Playwright) renders HTML + CSS generated from brand.json, so the brand's
type scale is pixel-faithful (letter-spacing, tabular-nums, italic serif, auto-fit hero text).
One browser is opened for all beats and closed before FFmpeg starts (4 GB RAM).

Layouts by beat type:
  hook / point / cta   eyebrow + headline on a top scrim
  stat                 hero number on a brand-colored card + support line
  word                 serif hero word (accent color) on the card + optional support line
The logo (if logo.svg exists) goes on the cta beat and/or a corner, per brand.json logo_placement.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from .brand import resolve_colors
from .config import CANVAS_H, CANVAS_W, BRANDS_DIR

_FONT_NAMES = {"manrope": "Manrope", "dmsans": "DM Sans", "instrumentserif": "Instrument Serif"}
_STATIC_WEIGHTS = {"thin": 100, "extralight": 200, "light": 300, "regular": 400, "medium": 500,
                   "semibold": 600, "bold": 700, "extrabold": 800, "black": 900}


def font_face_css(fonts_dir: Path) -> str:
    """@font-face rules for font files in brands/<name>/fonts (matched by file name)."""
    if not fonts_dir.is_dir():
        return ""
    rules = []
    for path in sorted(fonts_dir.iterdir()):
        if path.suffix.lower() not in {".ttf", ".otf"}:
            continue
        norm = re.sub(r"[^a-z]", "", path.stem.lower().split("[")[0])
        family = next((name for key, name in _FONT_NAMES.items() if norm.startswith(key)), None)
        if not family:
            continue
        variable = "[" in path.stem
        italic = "italic" in path.stem.lower()
        if variable:
            weight = "100 900"
        else:
            weight = next((w for k, w in _STATIC_WEIGHTS.items() if norm.endswith(k) or norm.replace("italic", "").endswith(k)), 400)
        rules.append(
            f"@font-face{{font-family:'{family}';src:url('{path.resolve().as_uri()}');"
            f"font-weight:{weight};font-style:{'italic' if italic else 'normal'};}}"
        )
    return "\n".join(rules)


def _css(brand: dict, colors: dict, safe: dict, faces: str) -> str:
    ts = brand["type_scale"]
    f = brand["fonts"]
    width = CANVAS_W - safe["left"] - safe["right"]
    h, st, sp, ey, hw = ts["beat_headline"], ts["hero_stat"], ts["support_line"], ts["meta_eyebrow"], ts["hero_serif_word"]
    return f"""
{faces}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{CANVAS_W}px;height:{CANVAS_H}px;background:transparent;overflow:hidden}}
body{{position:relative;font-family:'{f['body']['family']}',sans-serif}}
.scrim{{position:absolute;inset:0;background:linear-gradient(to bottom,rgba(0,0,0,.62) 0%,rgba(0,0,0,.25) 30%,
  rgba(0,0,0,0) 48%,rgba(0,0,0,0) 60%,rgba(0,0,0,.6) 100%)}}
.block{{position:absolute;left:{safe['left']}px;width:{width}px}}
.top{{top:{safe['top'] + 24}px}}
.mid{{top:{safe['top'] + 150}px}}
.eyebrow{{font-family:'{f['body']['family']}';font-weight:500;font-size:{ey['size_px']}px;text-transform:uppercase;
  letter-spacing:{ey['letter_spacing_em']}em;color:{colors['on_video']};opacity:.9;margin-bottom:22px}}
.headline{{font-family:'{f['headline']['family']}';font-weight:{h['weight']};font-size:{h['size_px']}px;
  line-height:{h['line_height']};letter-spacing:{h['letter_spacing_em']}em;color:{colors['on_video']};
  text-shadow:0 2px 24px rgba(0,0,0,.35)}}
.card{{background:{colors['background']};border-radius:44px;padding:56px 56px 52px;
  box-shadow:0 24px 80px rgba(0,0,0,.35)}}
.card .eyebrow{{color:{colors['text']};opacity:.65}}
.fit{{display:inline-block;white-space:nowrap}}
.stat{{font-family:'{f['headline']['family']}';font-weight:{st['weight']};font-size:{st['size_px']}px;line-height:1;
  letter-spacing:-0.03em;font-variant-numeric:tabular-nums;color:{colors['text']}}}
.word{{font-family:'{f['serif']['family']}';font-style:italic;font-weight:400;font-size:{hw['size_px']}px;
  line-height:1.05;color:{hw.get('color', colors['accent'])}}}
.support{{font-family:'{f['body']['family']}';font-weight:500;font-size:{sp['size_px']}px;line-height:1.25;
  margin-top:26px;color:{colors['text']}}}
.top .support{{color:{colors['on_video']}}}
.logo-cta{{height:84px;margin-bottom:40px;display:block}}
.logo-corner{{position:absolute;left:{safe['left']}px;top:{max(safe['top'] - 150, 40)}px;height:56px}}
"""


def _logo_tags(brand: dict, logo_uri: str | None, beat: dict, is_cta: bool) -> tuple[str, str]:
    placement = brand.get("logo_placement", "cta")
    if not logo_uri or placement == "none":
        return "", ""
    corner = f'<img class="logo-corner" src="{logo_uri}">' if placement in ("corner", "both") else ""
    cta = f'<img class="logo-cta" src="{logo_uri}">' if is_cta and placement in ("cta", "both") else ""
    return corner, cta


def beat_html(beat: dict, brand: dict, colors: dict, safe: dict, faces: str, logo_uri: str | None) -> str:
    e = html.escape
    kind = beat["type"]
    corner, cta_logo = _logo_tags(brand, logo_uri, beat, kind == "cta")
    eyebrow = f'<div class="eyebrow">{e(beat["eyebrow"])}</div>' if beat.get("eyebrow") else ""
    support = f'<div class="support">{e(beat["support"])}</div>' if beat.get("support") else ""
    ts = brand["type_scale"]
    if kind == "stat":
        body = (f'<div class="block mid"><div class="card">{eyebrow}<div class="fit stat" data-max="{ts["hero_stat"]["max_px"]}" '
                f'data-min="{ts["hero_stat"]["min_px"]}">{e(beat["hero_stat"])}</div>{support}</div></div>')
        scrim = ""
    elif kind == "word":
        body = (f'<div class="block mid"><div class="card">{eyebrow}<div class="fit word" data-max="{ts["hero_serif_word"]["max_px"]}" '
                f'data-min="{ts["hero_serif_word"]["min_px"]}">{e(beat["hero_word"])}</div>{support}</div></div>')
        scrim = ""
    else:
        headline = beat.get("headline") or ""
        body = (f'<div class="block top">{cta_logo}{eyebrow}<div class="headline">{e(headline)}</div>'
                f'{support}</div>') if headline else f'<div class="block top">{cta_logo}{eyebrow}</div>'
        scrim = '<div class="scrim"></div>'
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{_css(brand, colors, safe, faces)}</style></head>"
            f"<body>{scrim}{corner}{body}</body></html>")


_FIT_JS = """
async () => {
  await document.fonts.ready;
  const maxW = %d;
  document.querySelectorAll('.fit').forEach(el => {
    let s = parseInt(el.dataset.max); const min = parseInt(el.dataset.min);
    el.style.fontSize = s + 'px';
    while (el.scrollWidth > maxW && s > min) { s -= 4; el.style.fontSize = s + 'px'; }
  });
  return true;
}
"""


def render_overlays(script: dict, brand_name: str, brand: dict, platform: str, out_dir: Path) -> tuple[list[Path], list[str]]:
    """Render one transparent PNG per beat. Returns (png_paths, warnings)."""
    from playwright.sync_api import sync_playwright  # lazy import

    out_dir.mkdir(parents=True, exist_ok=True)
    colors, warnings = resolve_colors(brand)
    safe = brand["safe_zones_px"][platform]
    bdir = BRANDS_DIR / brand_name
    faces = font_face_css(bdir / "fonts")
    logo = bdir / brand.get("logo", "logo.svg")
    logo_uri = logo.resolve().as_uri() if logo.exists() else None
    inner_w = CANVAS_W - safe["left"] - safe["right"] - 112  # card padding
    paths = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": CANVAS_W, "height": CANVAS_H})
            for i, beat in enumerate(script["beats"]):
                html_path = out_dir / f"beat_{i + 1:02d}.html"
                html_path.write_text(beat_html(beat, brand, colors, safe, faces, logo_uri), encoding="utf-8")
                page.goto(html_path.resolve().as_uri())
                page.evaluate(_FIT_JS % inner_w)
                png = out_dir / f"beat_{i + 1:02d}.png"
                page.screenshot(path=str(png), omit_background=True)
                paths.append(png)
        finally:
            browser.close()
    return paths, warnings
