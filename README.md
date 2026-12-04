# NI-04 winners-way — "THE WORLD IN ONE DAY"

Bounty `news-image-20261204` ($100, 50 places, closes 6 Dec 07:00 WIB).
Fresh build, 4 Dec 2026. NOT submitted, NOT bundled — staging only.

## What it is

Masthead + IN NUMBERS strip (6 big figures) + 3 hero leads (Kyiv, Hormuz,
RBI with rate chart) + 10-card grid + pinned world map + ALSO 16 +
DATE CHECK footer + SCHEDULED ribbon ("WHAT'S NEXT", official agendas only).

- 29 stories (13 featured + 16 ALSO), 19 fields, 13 regions, 13 map pins
- 3,866 rendered characters (Kimi rule A: ≥3,500)
- Every figure sourced on the same line (Kimi rule B)
- Hero 2 Hormuz is a CLAIM, not CONFIRMED: Iran's Revolutionary Guards
  said on Friday 4 Dec that three oil tankers struck naval mines in the
  Strait of Hormuz since Thursday night; Reuters could not verify it.

## Files

- `main.py` — the entry program, written from scratch in this session.
  Stdlib only at run time; glyphs from `atlas_data.py`; PNG encoded by
  hand (zlib). Output: argv[1], else `$MAKEFUN_OUTPUT_DIR/entry.png`,
  else `entry.png` beside the script. Never exits non-zero for empty argv.
- `atlas_data.py` — glyph atlas generated FRESH this session by
  `gen_atlas.py` from system DejaVu TTFs. No copied atlas, no rev7 blob.
- `gen_atlas.py` — the atlas generator (PIL, build time only).
- `entry.png` — rendered entry, 121,155 bytes, 1024×1024.
- `dossier.json` — written by `main.py` from `build_dossier()`, computed
  from rendered data (never hand-written).

## Verification (this session)

- Rendered 2× from different working directories: byte-identical
  (sha256 `a84eb9f3ec0ab0b168824b4a31a765a77af2acf0aabe370a091a09a39f181db7`).
- No-argument run with `MAKEFUN_OUTPUT_DIR` set: exit 0, identical bytes.
- Visual check at 1024 / 512 / 300 px: year "2026" correct, "KIM" correct
  (not "KIN"), 0 overlap, 0 garble; strip readable at 300 px; heroes and
  grid readable at 512 px. Layout issues: none.
- Pin minimum centre distance 20.6 px; badges sized by label width.

See `BUILD-REPORT.md` in the build directory
(`~/workspace/news-image-work/ni04-template-v2/winners-way/`) for the full
report, including the JANGAN ULANGI checklist and the Hormuz decision.
