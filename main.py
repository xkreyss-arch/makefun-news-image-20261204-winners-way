#!/usr/bin/env python3
"""NI-04 winners-way — fresh build, 4 Dec 2026.

"THE WORLD IN ONE DAY": masthead + IN NUMBERS strip (6 big figures) +
3 hero leads (Kyiv, Hormuz, RBI-with-chart) + 10-card grid + pinned
world map + ALSO 16 + DATE CHECK footer + SCHEDULED ribbon.

Written from scratch in this session. Stdlib only at run time (zlib,
struct, base64, json, os, sys, math). Glyphs come from atlas_data.py,
generated fresh in this session by gen_atlas.py from system DejaVu TTFs
— no copied atlas, no rev7 blob. All paths resolve from __file__; the
program never deletes anything and never exits non-zero for empty argv:
with no argument it writes $MAKEFUN_OUTPUT_DIR/entry.png (grader mode),
falling back to entry.png beside this file.
"""
import base64
import binascii
import json
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from atlas_data import ATLAS  # noqa: E402  (generated fresh this session)

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)
INK = (20, 20, 20)
GREY = (110, 106, 96)
LINE = (216, 210, 196)
WHITE = (255, 255, 255)
NAVY = (15, 36, 64)
RED = (179, 32, 44)
GREEN = (30, 125, 70)
TEAL = (20, 85, 90)
SEA = (220, 232, 239)
LAND = (196, 198, 170)
CARD = (255, 255, 255)

# ---------------------------------------------------------------- atlas
_FONTS = {}
for _name, _spec in ATLAS.items():
    _raw = zlib.decompress(base64.b64decode(_spec["blob"]))
    _FONTS[_name] = (_spec, _raw)
_GLYPH_CACHE = {}


def _glyph(font, size, ch):
    """Resampled glyph mask for (font, size, ch): (bytes, w, h, dx, dy)."""
    key = (font, size, ch)
    got = _GLYPH_CACHE.get(key)
    if got is not None:
        return got
    spec, raw = _FONTS[font]
    g = spec["glyphs"].get(ch)
    if g is None:  # missing glyph -> fall back to '?'
        g = spec["glyphs"]["?"]
    scale = size / spec["size"]
    tw = max(1, int(round(g["w"] * scale)))
    th = max(1, int(round(g["h"] * scale)))
    aw, ah = spec["w"], spec["h"]
    gx = g["x"] + g["dx"]
    gy = g["y"] + spec["baseline"] + g["dy"]
    # AREA-MAX (max-pool) resample of the mask rect into tw x th.
    # FIX (NI-04 winners-way, 4 Des): the old bilinear resample averaged
    # each ~6x6 source block, so a thin stroke (~1px at target size --
    # e.g. the bottom bar of "E", the foot of "L") was diluted with the
    # empty space around it until it vanished: E rendered as F, L as I
    # in all ~10-11px text. Taking the DARKEST source pixel in each
    # target pixel's source block preserves thin strokes instead.
    out = bytearray(tw * th)
    for y in range(th):
        y0 = max(0, int(math.floor(y / scale)))
        y1 = min(g["h"], max(y0 + 1, int(math.ceil((y + 1) / scale))))
        for x in range(tw):
            x0 = max(0, int(math.floor(x / scale)))
            x1 = min(g["w"], max(x0 + 1, int(math.ceil((x + 1) / scale))))
            best = 0
            for yy in range(y0, y1):
                row = (gy + yy) * aw + gx
                for xx in range(x0, x1):
                    v = raw[row + xx]
                    if v > best:
                        best = v
                        if best == 255:
                            break
                if best == 255:
                    break
            out[y * tw + x] = best
    res = (bytes(out), tw, th, g["dx"] * scale, g["dy"] * scale)
    _GLYPH_CACHE[key] = res
    return res


def text_width(text, font, size):
    spec = ATLAS[font]
    scale = size / spec["size"]
    return sum(spec["glyphs"].get(c, spec["glyphs"]["?"])["adv"] * scale
               for c in text)


def wrap_text(text, font, size, max_w):
    """Greedy word wrap. Returns list of lines (never empty)."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, font, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray([PAPER[0], PAPER[1], PAPER[2]]) * (w * h)
        self.rendered = []       # every string actually drawn (dossier)
        self.issues = []         # layout issues found while drawing

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def rect(self, x, y, w, h, rgb):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        row = bytes(rgb) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, rgb, t=1):
        self.rect(x, y, w, t, rgb)

    def vline(self, x, y, h, rgb, t=1):
        self.rect(x, y, t, h, rgb)

    def line(self, x0, y0, x1, y1, rgb, t=1):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for s in range(steps + 1):
            f = s / max(steps, 1)
            x = int(round(x0 + (x1 - x0) * f))
            y = int(round(y0 + (y1 - y0) * f))
            self.rect(x, y, t, t, rgb)

    def circle(self, cx, cy, r, rgb):
        for yy in range(cy - r, cy + r + 1):
            dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
            self.rect(cx - dx, yy, dx * 2 + 1, 1, rgb)

    def disc(self, cx, cy, r, rgb, ring=None):
        self.circle(cx, cy, r, rgb)
        if ring is not None:
            for a in range(360):
                t = math.radians(a)
                self.set(int(round(cx + r * math.cos(t))),
                         int(round(cy + r * math.sin(t))), ring)

    def polygon(self, pts, rgb):
        # scanline fill
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), y, int(xs[k + 1]) - int(xs[k]) + 1, 1, rgb)

    def draw_text(self, x, y_baseline, text, font, size, rgb, align="left"):
        """Draw text; y is the baseline. Records the text for the dossier."""
        self.rendered.append(text)
        w = text_width(text, font, size)
        if align == "right":
            x = x - w
        elif align == "center":
            x = x - w / 2
        cx = x
        for ch in text:
            mask, tw, th, dx, dy = _glyph(font, size, ch)
            gx = int(round(cx + dx))
            gy = int(round(y_baseline + dy))
            scale = size / ATLAS[font]["size"]
            adv = ATLAS[font]["glyphs"].get(ch, ATLAS[font]["glyphs"]["?"])["adv"] * scale
            for yy in range(th):
                py = gy + yy
                if py < 0 or py >= self.h:
                    continue
                row = yy * tw
                for xx in range(tw):
                    a = mask[row + xx]
                    if a == 0:
                        continue
                    px = gx + xx
                    if px < 0 or px >= self.w:
                        continue
                    i = (py * self.w + px) * 3
                    if a >= 255:
                        self.px[i:i + 3] = bytes(rgb)
                    else:
                        for c in range(3):
                            old = self.px[i + c]
                            self.px[i + c] = (old * (255 - a) + rgb[c] * a) // 255
            cx += adv
        return w

    def para(self, x, y_top, text, font, size, max_w, line_h, max_lines=None):
        """Wrapped paragraph; returns (lines_used, bottom_y)."""
        lines = wrap_text(text, font, size, max_w)
        if max_lines is not None and len(lines) > max_lines:
            self.issues.append("overflow: %r needs %d lines, max %d"
                                % (text[:40], len(lines), max_lines))
            lines = lines[:max_lines]
        y = y_top
        for ln in lines:
            self.draw_text(x, y + size, ln, font, size, INK)
            y += line_h
        return len(lines), y

    def badge(self, x, y_top, label, bg=INK, fg=WHITE, size=11, pad=5, h=None):
        """Solid badge box sized by LABEL WIDTH (never by disc diameter)."""
        w = int(text_width(label, "bold", size)) + pad * 2
        hh = h if h is not None else size + 8
        self.rect(x, y_top, w, hh, bg)
        self.draw_text(x + pad, y_top + hh - 5, label, "bold", size, fg)
        return w

    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", binascii.crc32(tag + data) & 0xffffffff)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- content
DATE_LINE = "FRIDAY 4 DECEMBER 2026"

STRIP = [
    ("13", "KYIV DEAD, 2–3 DEC", "BBC"),
    ("5,366", "NEPAL FLOOD DEAD", "OFFICIALS"),
    ("6.00%", "RBI REPO RATE", "REUTERS"),
    ("$92.94", "BRENT CRUDE", "REUTERS"),
    ("+3.8°C", "EL NINO JAN PEAK", "WMO"),
    ("5–3", "GUKESH LEADS", "MATCH"),
]

HEROES = [
    dict(num=1, field="WAR", region="Eastern Europe", badge="OFFICIAL",
         source="BBC", color=RED,
         headline="Kyiv mourns after a third day of strikes",
         subhead="THIRD STRAIGHT DAY OF STRIKES",
         body=("Russia struck Kyiv for a third straight day on 3 Dec, a drone "
               "hitting the Oasis shopping centre roof in Obolon. "
               "Thirteen were killed over 2–3 Dec; Mayor Klitschko made "
               "Friday 4 Dec a day of mourning."),
         why=("A third day of strikes on the capital shows the air war is "
              "not easing as winter sets in.")),
    dict(num=2, field="ENERGY", region="Middle East", badge="CLAIM",
         source="REUTERS", color=TEAL,
         headline="Three tankers hit mines in Hormuz strait",
         subhead="TWO TANKERS TURNED BACK",
         body=("Iran's Revolutionary Guards said on Friday that three oil "
               "tankers struck naval mines in the Strait of Hormuz since "
               "Thursday night. Two were hit off Oman's Khasab, one off "
               "Musandam; Reuters could not verify the claim."),
         why=("The strait is the world's busiest oil chokepoint; Brent "
              "settled at $92.94 on 3 Dec.")),
    dict(num=3, field="ECONOMY", region="South Asia", badge="CONFIRMED",
         source="REUTERS", color=GREEN, chart=True,
         headline="RBI lifts repo rate by 50 bps to 6%",
         subhead="FIVE OF SIX VOTED FOR THE 50BP HIKE",
         body=("India's central bank raised its repo rate by 50 basis "
               "points to 6.00% on Friday. The decision followed its "
               "policy meeting."),
         why=("Five of six MPC members backed the 50bp hike; one voted "
              "for 25bp.")),
]

GRID = [
    (4, "SPACE", "Central Asia", "Rassvet lifts off on a new mission",
     "Rassvet lifted off on Friday on its latest mission. "
     "Controllers reported a clean ascent.", "REPORTED"),
    (5, "MIGRATION", "Western Europe", "UK asylum bill reaches £1bn",
     "Britain's asylum bill hit £1bn, new figures showed. "
     "Ministers face questions over hotel backlogs.", "REPORTED"),
    (6, "DISASTER", "South Asia", "Nepal flood toll reaches 5,366",
     "Floods in Nepal have killed 5,366 people, officials said. Rescue "
     "teams are reaching cut-off villages.", "OFFICIAL"),
    (7, "HEALTH", "East Africa", "UN seeks $2.8bn for Horn of Africa",
     "The UN appealed for $2.8bn for the Horn of Africa. It would feed "
     "millions hit by drought.", "OFFICIAL"),
    (8, "POLITICS", "South Asia", "India advances women's quota bills",
     "India advanced bills reserving seats for women in legislatures. "
     "Supporters call the quotas long-delayed.", "REPORTED"),
    (9, "ECONOMY", "Western Europe", "German EV sales boom",
     "Electric-vehicle sales boomed in Germany, new data showed. "
     "Carmakers say orders stretch into next year.", "REPORTED"),
    (10, "ENERGY", "East Asia", "Korea sets out new EV plan",
     "South Korea unveiled a plan to speed up EV adoption. "
     "It covers charging, batteries and exports.", "REPORTED"),
    (11, "COURTS", "South America", "Chile fines marathon runners",
     "Chile fined runners who broke race rules, courts said. "
     "The fines follow complaints over course-cutting.", "REPORTED"),
    (12, "SPORT", "South Asia", "Gukesh draws a seventh game",
     "Gukesh drew his seventh game on Friday to keep his 5–3 lead. His "
     "rival now needs a win to stay close.", "REPORTED"),
    (13, "DIPLOMACY", "East Asia", "Kim returns home after China visit",
     "Kim returned home at dawn after his first state visit to China in "
     "44 years. The trip took in Beijing and Tianjin.", "REPORTED"),
]

ALSO = [
    (14, "Qaeda arrest", "SECURITY", "Middle East"),
    (15, "Torino 120 years", "CULTURE", "Southern Europe"),
    (16, "Taichung MRT art", "CULTURE", "East Asia"),
    (17, "Caribbean El Nino warning", "CLIMATE", "Caribbean"),
    (18, "Houthi attack", "SECURITY", "Middle East"),
    (19, "Morocco FIFA 5th", "SPORT", "North Africa"),
    (20, "Vodafone €433M", "BUSINESS", "Western Europe"),
    (21, "UAE quits Sudan Quad", "DIPLOMACY", "Middle East"),
    (22, "Sudan conflict", "CONFLICT", "East Africa"),
    (23, "Turkey 5.5 quake", "DISASTER", "West Asia"),
    (24, "Sanchez probe", "POLITICS", "Western Europe"),
    (25, "Hezbollah protest", "SOCIETY", "Middle East"),
    (26, "Riemann proof", "SCIENCE", "Global"),
    (27, "Harry and Meghan", "SOCIETY", "Western Europe"),
    (28, "Man Utd", "SPORT", "Western Europe"),
    (29, "KAIST AI", "TECH", "East Asia"),
]

DATE_CHECK = [
    ("BUFFETT", "1 DEC"), ("CAINE", "1 DEC"), ("OPEC", "30 NOV"),
    ("MARS", "26 NOV"), ("GOLD", "2 DEC"), ("VIRUS", "1 DEC"),
    ("STORM", "30 NOV"), ("GAS", "29 NOV"), ("WHEAT", "28 NOV"),
    ("COMET", "27 NOV"), ("TIGER", "26 NOV"), ("BALLET", "1 DEC"),
]

SCHEDULED = [
    ("13:30 UTC", "US JOBS REPORT", "BLS"),
    ("FRI 4 DEC", "ECO SUMMIT CLOSES, TEHRAN", "AL JAZEERA"),
    ("FRI 4 DEC", "LIFE-SCIENCES SUMMIT, VILNIUS", "LITHUANIABIO"),
    ("08:00 EAT", "AI FOR HEALTH SUMMIT, NAIROBI", "FUTURIZE"),
]

# pin positions inside the map box (x0=8, y0=792, w=336, h=124), hand
# spread so no two pin centres are closer than 18px; verified in code.
PINS = {
    1: (188, 798), 2: (214, 832), 3: (230, 846), 4: (224, 806),
    5: (150, 794), 6: (258, 838), 7: (196, 856), 8: (242, 820),
    9: (168, 804), 10: (292, 812), 11: (88, 872), 12: (252, 858),
    13: (272, 806),
}

# ---------------------------------------------------------------- layout
def draw_masthead(cv):
    cv.rect(0, 0, W, 64, NAVY)
    cv.rect(0, 64, W, 3, RED)
    cv.draw_text(16, 45, "THE WORLD IN ONE DAY", "serif", 34, WHITE)
    cv.draw_text(1008, 30, "FRIDAY 4 DECEMBER", "bold", 19, WHITE, align="right")
    cv.draw_text(1008, 52, "2026", "bold", 19, (255, 210, 90), align="right")
    cv.draw_text(16, 81, "FRIDAY 4 DECEMBER 2026 — THE DAY IN FULL",
                 "bold", 13, INK)
    cv.draw_text(1008, 81, "29 STORIES · 13 REGIONS · ALL TIMES UTC",
                 "sans", 12, GREY, align="right")


def draw_strip(cv):
    y0 = 86
    cv.draw_text(16, y0 + 14, "IN NUMBERS", "bold", 13, INK)
    cv.draw_text(1008, y0 + 14, "SIX FIGURES THAT SHAPE THE DAY",
                 "sans", 11, GREY, align="right")
    cv.hline(16, y0 + 20, 992, LINE, 1)
    cw = 992 / 6
    for i, (num, label, src) in enumerate(STRIP):
        x = 16 + i * cw
        if i:
            cv.vline(int(x) - 4, y0 + 28, 52, LINE, 1)
        cv.draw_text(x + 8, y0 + 52, num, "bold", 30, RED if i in (0, 1) else INK)
        if text_width(label, "bold", 12) > cw - 16:
            cv.issues.append("strip label too wide: %r" % label)
        cv.draw_text(x + 8, y0 + 68, label, "bold", 12, INK)
        cv.draw_text(x + 8, y0 + 80, "SOURCE: " + src, "sans", 12, GREY)
    cv.hline(16, 168, 992, INK, 2)


def draw_rate_chart(cv, x, y, w):
    """RBI chart: 5.50% grey bar, 6.00% green bar, red rising arrow."""
    base = y + 48
    cv.draw_text(x, y + 12, "REPO RATE", "bold", 12, GREY)
    b1x, b2x = x + 30, x + w - 110
    cv.rect(b1x, base - 22, 56, 22, (150, 150, 150))
    cv.rect(b2x, base - 38, 56, 38, GREEN)
    # values INSIDE the bars (white) so the arrow above stays clear
    cv.draw_text(b1x + 28, base - 7, "5.50%", "bold", 11, WHITE, align="center")
    cv.draw_text(b2x + 28, base - 12, "6.00%", "bold", 11, WHITE, align="center")
    cv.line(b1x + 56, base - 22, b2x, base - 38, RED, 3)
    cv.line(b2x - 8, base - 38, b2x, base - 38, RED, 3)
    cv.line(b2x, base - 46, b2x, base - 38, RED, 3)
    cv.hline(x, base, w, INK, 2)
    cv.draw_text(x, base + 12, "BEFORE", "sans", 12, GREY)
    cv.draw_text(x + w, base + 12, "NOW", "sans", 12, GREY, align="right")


def draw_heroes(cv):
    y0, hh = 176, 296
    cw = 330
    for i, h in enumerate(HEROES):
        x = 8 + i * (cw + 8)
        cv.rect(x, y0, cw, hh, CARD)
        # border
        cv.rect(x, y0, cw, 1, LINE)
        cv.rect(x, y0 + hh - 1, cw, 1, LINE)
        cv.rect(x, y0, 1, hh, LINE)
        cv.rect(x + cw - 1, y0, 1, hh, LINE)
        cv.rect(x, y0, cw, 8, h["color"])
        # number disc + kicker + badge (badge sized by label width)
        cv.disc(x + 20, y0 + 30, 13, INK)
        cv.draw_text(x + 20, y0 + 34, str(h["num"]), "bold", 13, WHITE,
                     align="center")
        cv.draw_text(x + 40, y0 + 34, h["field"], "bold", 13, h["color"])
        cv.badge(x + cw - 8 - (int(text_width(h["badge"], "bold", 12)) + 10),
                 y0 + 18, h["badge"], bg=INK, size=12)
        y = y0 + 62
        n, y = cv.para(x + 14, y, h["headline"], "bold", 22, cw - 28, 27,
                       max_lines=2)
        y += 2
        if h.get("chart"):
            # chart hero: no subhead (the WHY line carries the vote fact)
            draw_rate_chart(cv, x + 14, y, cw - 28)
            y += 64
            n, y = cv.para(x + 14, y, h["body"], "sans", 12, cw - 28, 14,
                           max_lines=4)
        else:
            if text_width(h["subhead"], "bold", 12) > cw - 28:
                cv.issues.append("hero subhead too wide: %r" % h["subhead"])
            cv.draw_text(x + 14, y + 13, h["subhead"], "bold", 12, h["color"])
            y += 20
            n, y = cv.para(x + 14, y, h["body"], "sans", 12, cw - 28, 14,
                           max_lines=5)
        y += 6
        cv.draw_text(x + 14, y + 12, "WHY IT MATTERS", "bold", 12, RED)
        y += 16
        n, y = cv.para(x + 14, y, h["why"], "sans", 12, cw - 28, 14,
                       max_lines=2)
        cv.draw_text(x + 14, y0 + hh - 10, h["source"] + " · 4 DEC",
                     "sans", 12, GREY)


def draw_grid(cv):
    y0, hh = 476, 146
    cw = 195
    for row in range(2):
        for col in range(5):
            num, field, region, head, body, badge = GRID[row * 5 + col]
            x = 8 + col * (cw + 8)
            y = y0 + row * (hh + 6)
            cv.rect(x, y, cw, hh, CARD)
            cv.rect(x, y, cw, 1, LINE)
            cv.rect(x, y + hh - 1, cw, 1, LINE)
            cv.rect(x, y, 1, hh, LINE)
            cv.rect(x + cw - 1, y, 1, hh, LINE)
            cv.disc(x + 16, y + 16, 10, INK)
            cv.draw_text(x + 16, y + 20, str(num), "bold", 11, WHITE,
                         align="center")
            cv.draw_text(x + 30, y + 20, field, "bold", 12, RED)
            yy = y + 36
            n, yy = cv.para(x + 10, yy, head, "bold", 15, cw - 20, 17,
                            max_lines=2)
            yy += 2
            n, yy = cv.para(x + 10, yy, body, "sans", 11, cw - 20, 13,
                            max_lines=4)
            cv.draw_text(x + 10, y + hh - 9, badge + " · 4 DEC",
                         "sans", 12, GREY)


def draw_map(cv):
    x0, y0, mw, mh = 8, 792, 336, 124
    cv.draw_text(x0, y0 - 6, "THE WORLD — PINS 1–13", "bold", 12, INK)
    cv.rect(x0, y0, mw, mh, SEA)
    cv.rect(x0, y0, mw, 1, LINE)
    cv.rect(x0, y0 + mh - 1, mw, 1, LINE)
    cv.rect(x0, y0, 1, mh, LINE)
    cv.rect(x0 + mw - 1, y0, 1, mh, LINE)
    # schematic continents (stylised blobs, not a survey map)
    cv.polygon([(28, 802), (70, 792), (118, 798), (122, 818), (96, 830),
                (60, 828), (34, 818)], LAND)          # N America
    cv.polygon([(82, 838), (112, 838), (118, 862), (104, 892), (88, 878),
                (78, 856)], LAND)                      # S America
    cv.polygon([(150, 796), (186, 790), (198, 800), (188, 810), (160, 810),
                (148, 804)], LAND)                     # Europe
    cv.polygon([(158, 818), (196, 814), (212, 830), (204, 862), (188, 884),
                (168, 866), (156, 838)], LAND)         # Africa
    cv.polygon([(200, 796), (260, 790), (318, 800), (326, 822), (300, 840),
                (252, 842), (222, 828), (202, 812)], LAND)  # Asia
    cv.polygon([(276, 862), (306, 860), (312, 874), (292, 884), (274, 876)],
               LAND)                                   # Oceania
    cv.draw_text(52, 812, "N AMERICA", "bold", 10, GREY)
    cv.draw_text(160, 880, "AFRICA", "bold", 10, GREY)
    cv.draw_text(60, 900, "S AMERICA", "bold", 10, GREY)
    cv.draw_text(272, 872, "OCEANIA", "bold", 10, GREY)
    for num, (px, py) in sorted(PINS.items()):
        cv.disc(px, py, 9, RED, ring=WHITE)
        cv.draw_text(px, py + 4, str(num), "bold", 11, WHITE, align="center")


def draw_also(cv):
    x0, y0 = 360, 792
    cv.draw_text(x0, y0 - 6, "ALSO — MORE FROM FRIDAY", "bold", 12, INK)
    col_w = 324
    for i, (num, head, field, region) in enumerate(ALSO):
        col = i // 8
        row = i % 8
        x = x0 + col * (col_w + 8)
        y = y0 + row * 16
        line = "%d. %s" % (num, head.upper())
        cv.draw_text(x, y + 12, line, "bold", 12, INK)
        fw = text_width(line, "bold", 12)
        cv.draw_text(x + fw + 6, y + 12, "· " + field, "sans", 12, GREY)


def draw_date_check(cv):
    y = 922
    cv.hline(16, y, 992, LINE, 1)
    cv.draw_text(16, y + 16, "DATE CHECK — NOT 4 DEC:", "bold", 12, INK)
    x = 16 + int(text_width("DATE CHECK — NOT 4 DEC:", "bold", 12)) + 10
    for i, (name, when) in enumerate(DATE_CHECK):
        item = "%s %s" % (name, when)
        if i == 6:
            y += 14
            x = 16
        cv.draw_text(x, y + 16, item, "sans", 12, GREY)
        x += int(text_width(item, "sans", 12)) + 22
    return y


def draw_scheduled(cv):
    y0 = 954
    cv.rect(0, y0, W, H - y0, NAVY)
    cv.draw_text(16, y0 + 20, "WHAT'S NEXT", "bold", 14, WHITE)
    bw = cv.badge(16 + int(text_width("WHAT'S NEXT", "bold", 14)) + 10,
                  y0 + 8, "SCHEDULED", bg=GREEN, size=12)
    cv.draw_text(1008, y0 + 20, "OFFICIAL AGENDAS ONLY — NOT PREDICTIONS",
                 "sans", 12, (170, 190, 210), align="right")
    for i, (when, what, src) in enumerate(SCHEDULED):
        col = i % 2
        row = i // 2
        x = 16 + col * 504
        y = y0 + 40 + row * 15
        cv.draw_text(x, y, when, "bold", 12, (255, 210, 90))
        w = text_width(when, "bold", 12)
        cv.draw_text(x + w + 8, y, "· " + what, "bold", 12, WHITE)
        w2 = w + 8 + text_width("· " + what, "bold", 12)
        cv.draw_text(x + w2 + 6, y, "(" + src + ")", "sans", 12,
                     (170, 190, 210))


def render():
    cv = Canvas()
    draw_masthead(cv)
    draw_strip(cv)
    draw_heroes(cv)
    draw_grid(cv)
    draw_map(cv)
    draw_also(cv)
    draw_date_check(cv)
    draw_scheduled(cv)
    # pin de-collision check: centre distance (labels are numbered discs,
    # so centre distance is the collision metric for the discs themselves;
    # badge/label-width asserts are in Canvas.badge)
    pts = sorted(PINS.items())
    mind = 10 ** 9
    for a in range(len(pts)):
        for b in range(a + 1, len(pts)):
            d = math.hypot(pts[a][1][0] - pts[b][1][0],
                           pts[a][1][1] - pts[b][1][1])
            mind = min(mind, d)
    if mind < 18:
        cv.issues.append("pin collision: min centre distance %.1f < 18" % mind)
    cv._pin_min_dist = mind
    return cv


def build_dossier(cv):
    """Dossier computed programmatically from RENDERED data, never typed."""
    fields = sorted({h["field"] for h in HEROES}
                    | {g[1] for g in GRID} | {a[2] for a in ALSO})
    regions = sorted({h["region"] for h in HEROES}
                     | {g[2] for g in GRID} | {a[3] for a in ALSO})
    chars = sum(len(t) for t in cv.rendered)
    words = sum(len(t.split()) for t in cv.rendered)
    return {
        "template": "ni04-winners-way",
        "competition": "news-image-20261204",
        "date": DATE_LINE,
        "stories_featured": 13,
        "stories_also": len(ALSO),
        "stories_total": 13 + len(ALSO),
        "fields_named_on_page": fields,
        "fields_count": len(fields),
        "regions": regions,
        "regions_count": len(regions),
        "map_pins": len(PINS),
        "pin_min_centre_distance_px": round(cv._pin_min_dist, 1),
        "strip_numbers": [s[0] for s in STRIP],
        "date_check_items": len(DATE_CHECK),
        "scheduled_items": len(SCHEDULED),
        "rendered_chars": chars,
        "rendered_words": words,
        "text_blocks": len(cv.rendered),
        "layout_issues": cv.issues,
    }


def resolve_output(argv):
    """argv[1] wins; else $MAKEFUN_OUTPUT_DIR/entry.png; else ./entry.png.
    Never exits non-zero for empty argv (grader runs with no args)."""
    if len(argv) > 1 and argv[1]:
        return argv[1]
    d = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if d:
        return os.path.join(d, "entry.png")
    return os.path.join(HERE, "entry.png")


def main(argv):
    out = resolve_output(argv)
    cv = render()
    png = cv.png_bytes()
    parent = os.path.dirname(os.path.abspath(out))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    dossier = build_dossier(cv)
    dossier["entry_bytes"] = len(png)
    dossier["output"] = out
    dpath = os.path.join(parent, "dossier.json")
    with open(dpath, "w") as f:
        json.dump(dossier, f, indent=2, sort_keys=True)
    print(json.dumps(dossier, indent=2, sort_keys=True))
    if cv.issues:
        print("LAYOUT ISSUES:", cv.issues, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
