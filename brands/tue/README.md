# Brand: tue

Drop these files here (they are not generated):

- `fonts/` with Manrope, DM Sans and Instrument Serif TTF files (free Google Fonts, OFL). Files are matched by name
  (e.g. `Manrope[wght].ttf`, `DMSans-Italic[opsz,wght].ttf`, `InstrumentSerif-Italic.ttf`).
- `logo.svg` (optional; placement set by `logo_placement` in `brand.json`: `cta`, `corner`, `both`, `none`)

Overlays are generated from `brand.json` (type scale, colors, safe zones), so `brand.json` is the single
source of truth. Fill the `TODO` colors; until then readable defaults are used and the run logs a note.
