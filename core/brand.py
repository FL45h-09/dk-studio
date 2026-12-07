"""Brand resolution: brand.json -> concrete values (TODO placeholders replaced by safe defaults)."""
from __future__ import annotations

from pathlib import Path

from .config import BRANDS_DIR, load_brand

DEFAULT_COLORS = {"background": "#F8FAFC", "text": "#0B1220", "on_video": "#FFFFFF"}


def _is_hex(v: object) -> bool:
    return isinstance(v, str) and len(v) == 7 and v.startswith("#") and all(c in "0123456789abcdefABCDEF" for c in v[1:])


def resolve_colors(brand: dict) -> tuple[dict, list[str]]:
    """Return (colors, warnings). Non-hex values (the TODO placeholders) fall back to defaults."""
    raw = brand.get("colors", {})
    warnings: list[str] = []
    colors = {"accent": raw.get("accent", "#1D4ED8")}
    for key, default in DEFAULT_COLORS.items():
        if _is_hex(raw.get(key)):
            colors[key] = raw[key]
        else:
            colors[key] = default
            warnings.append(f"brand color '{key}' not set, using default {default}")
    if _is_hex(raw.get("caption_highlight")):
        colors["caption_highlight"] = raw["caption_highlight"]
    else:
        # the raw accent is too dark to read over footage: use a light tint of it
        colors["caption_highlight"] = tint(colors["accent"], 0.6)
        warnings.append(f"brand color 'caption_highlight' not set, using a light tint of accent: {colors['caption_highlight']}")
    return colors, warnings


def tint(hex_color: str, amount: float) -> str:
    """Mix a #RRGGBB color toward white by `amount` (0 = unchanged, 1 = white)."""
    h = hex_color.lstrip("#")
    mixed = [round(int(h[i:i + 2], 16) + (255 - int(h[i:i + 2], 16)) * amount) for i in (0, 2, 4)]
    return "#" + "".join(f"{c:02X}" for c in mixed)


def brand_dir(name: str) -> Path:
    return BRANDS_DIR / name


def load(name: str) -> dict:
    return load_brand(name)
