#!/usr/bin/env python3
"""gen_atlas.py — build atlas_data.py FRESH from system DejaVu TTFs.

Written in this session for the NI-04 winners-way entry. Uses PIL only at
BUILD time (not at run time: main.py is stdlib-only). Renders the glyphs we
need at 64px into one packed raw-mask atlas per font, zlib-compresses the
masks and stores them base64 in atlas_data.py next to this file.

Fonts (system): DejaVuSans (regular), DejaVuSans-Bold (bold),
DejaVuSerif-Bold (serif bold, masthead). Nothing is copied from any
earlier entry: no rev7 blob, no v1/v5 atlas_data.py.
"""
import base64
import os
import zlib

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 64          # render size; main.py rescales masks to any size
CELL = 72          # cell pitch in the packed atlas
BASELINE = 56      # baseline offset inside a cell

CHARSET = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    " .,;:!?()[]'\"-–—/\\&%$#@*+=<>_|~^`"
    "€£°×•·→↑…½"
)

FONTS = {
    "sans": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
}


def build_one(path):
    font = ImageFont.truetype(path, SIZE)
    chars = sorted(set(CHARSET))
    cols = 12
    rows = (len(chars) + cols - 1) // cols
    atlas = Image.new("L", (cols * CELL, rows * CELL), 0)
    draw = ImageDraw.Draw(atlas)
    glyphs = {}
    for i, ch in enumerate(chars):
        cx, cy = (i % cols) * CELL, (i // cols) * CELL
        # bbox relative to a left-baseline anchor, so dy is the offset
        # of the glyph's tight box from the baseline (negative = above).
        x0, y0, x1, y1 = draw.textbbox((0, 0), ch, font=font, anchor="ls")
        adv = font.getlength(ch)
        # draw into its cell with the baseline at cy + BASELINE
        draw.text((cx, cy + BASELINE), ch, font=font, fill=255, anchor="ls")
        glyphs[ch] = {
            "x": cx, "y": cy,
            "w": x1 - x0, "h": y1 - y0,
            "dx": x0, "dy": y0,          # tight-box offset from baseline origin
            "adv": adv,
        }
    raw = atlas.tobytes()
    blob = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    return {
        "w": atlas.width, "h": atlas.height, "size": SIZE,
        "cell": CELL, "baseline": BASELINE,
        "blob": blob, "glyphs": glyphs,
    }


def main():
    out = {}
    for name, path in FONTS.items():
        assert os.path.exists(path), "missing font: %s" % path
        out[name] = build_one(path)
        print(name, "atlas", out[name]["w"], "x", out[name]["h"],
              "chars", len(out[name]["glyphs"]),
              "blob_b64", len(out[name]["blob"]))
    target = os.path.join(HERE, "atlas_data.py")
    with open(target, "w") as f:
        f.write('"""atlas_data.py — glyph atlas generated FRESH in this session\n')
        f.write('by gen_atlas.py from system DejaVu TTFs (PIL, build time only).\n')
        f.write('main.py decodes it with stdlib zlib/base64 only. No rev7 blob,\n')
        f.write('no copied atlas data from any earlier entry.\n"""\n\n')
        f.write("ATLAS = ")
        f.write(repr(out))
        f.write("\n")
    print("wrote", target, os.path.getsize(target), "bytes")


if __name__ == "__main__":
    main()
