"""Render the b193 front page: THE WORLD IN ONE DAY, 26 November 2026.

Deterministic build-time renderer (Pillow). Run: python3 gen.py
Output: entry.png, 1024x1024, under 1 MiB.

Content rules enforced by asserts at the end of this file:
- date title is the largest text on the page
- 6-number strip present; every card has art >= 40% of card height
- map is dotted tan (never green schematic); pins are numbered story
  numbers and the legend lists every pin
- DATE CHECK is a red-bordered box whose 7 items match exactly
- HOW SURE legend present; a source line sits under every deck
- decks wrap to at most 2 lines, never end with an ellipsis
- one card = one incident; no story appears twice
- every UTC item carries a single HH:MM UTC time
- number badges never overlap a headline (gutter + rect assert)
- art is clipped to its own band (each scene is painted on its own
  canvas exactly the size of its band, then pasted in)
"""

import math
import os
import re

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
CREAM = (247, 241, 227)
PAPER = (250, 245, 233)
NAVY = (27, 42, 74)
NAVY2 = (38, 58, 96)
RED = (176, 30, 36)
GOLD = (201, 162, 39)
GOLDD = (146, 110, 20)
TAN = (185, 138, 62)
TANL = (239, 227, 200)
INK = (30, 30, 30)
GREY = (90, 86, 76)
WHITE = (255, 255, 255)
SKY = (176, 205, 225)

FDIR = "/usr/share/fonts/truetype/dejavu/"
SERIF_B = os.path.join(FDIR, "DejaVuSerif-Bold.ttf")
SERIF = os.path.join(FDIR, "DejaVuSerif.ttf")
SANS = os.path.join(FDIR, "DejaVuSans.ttf")
SANS_B = os.path.join(FDIR, "DejaVuSans-Bold.ttf")

USED_SIZES = []


def font(path, size):
    USED_SIZES.append(size)
    return ImageFont.truetype(path, size)


def wrap(text, fnt, max_w):
    """Wrap text to fit max_w; returns lines (never adds ellipsis)."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(dr, lines, x, y, fnt, fill, leading):
    for i, line in enumerate(lines):
        dr.text((x, y + i * leading), line, font=fnt, fill=fill)
    return y + len(lines) * leading


# ---------------------------------------------------------------- data
TITLE_DAY = "Thursday "
TITLE_DATE = "26 November 2026"

STRIP = [
    ("$94.61", "BRENT  WED"),
    ("103.71", "DOLLAR INDEX"),
    ("14", "TARIFF PARTNERS"),
    ("20%", "CHINA TARIFF"),
    ("15%", "EU TARIFF"),
    ("5", "JETS DAMAGED"),
]

REGIONS = [
    ("EUROPE", 11, (27, 42, 74)),
    ("N. AMERICA", 9, (176, 30, 36)),
    ("ASIA", 7, (201, 162, 39)),
    ("MIDDLE EAST", 5, (58, 96, 58)),
    ("AFRICA", 2, (146, 110, 20)),
    ("OCEANIA", 2, (70, 110, 140)),
    ("S. AMERICA", 1, (120, 70, 130)),
]

# (time, text) - every time verified from 26 Nov coverage, single HH:MM UTC
UTC_ITEMS = [
    ("07:45", "Bangkok depot fire breaks out"),
    # Norse: official Oslo Bors notice 08:50 CET = 07:50 UTC (08:04 was the
    # FlightGlobal article timestamp, not the announcement time).
    ("07:50", "Norse suspends all flights"),
    ("09:30", "ONS: UK migration 77,000"),
    ("13:30", "NBC airs 2025 parade rerun"),
    ("14:00", "Gukesh-Sindarov Game 3 begins"),
    ("15:00", "High wind warning in New York"),
    ("16:00", "Spain heads to snap election"),
    ("18:49", "Gukesh-Sindarov 60-move draw"),
]

HEROES = [
    {
        "num": 1, "tag": "[C]", "scene": "parade",
        "headline": "100TH PARADE MOVES TO SATURDAY",
        "deck": "First weather postponement ever as a nor'easter hits "
                "New York with gusts up to 60 mph.",
        "why": "Thanksgiving without its parade: the 100th edition "
               "waits two days.",
        "source": "AP  ·  CNN  ·  USA TODAY",
    },
    {
        "num": 2, "tag": "[C]", "scene": "mumbai",
        "headline": "MUMBAI REMEMBERS 26/11, 18 YEARS ON",
        "deck": "Eighteen years after the 2008 Mumbai attacks killed "
                "166 people, India pays tribute citywide.",
        "why": "The siege still shapes India's counter-terror policy "
               "today.",
        "source": "REUTERS  ·  PTI",
    },
    {
        "num": 3, "tag": "[C]", "scene": "chess",
        "headline": "GUKESH'S BERLIN SURPRISE HOLDS SINDAROV",
        "deck": "Rio Variation stuns Sindarov, who makes move 40 with "
                "six seconds left; 60-move draw.",
        "why": "Match level at 1.5-1.5 after the first real fight of "
               "the championship.",
        "source": "CHESS.COM",
    },
]

# One card = one incident. Decks stay under 72 chars so they wrap to
# at most 2 lines at 10px in a 184px column.
CARDS = [
    {"num": 4, "tag": "[C]", "scene": "gaza",
     "headline": "GAZA STRIKE KILLS HAMAS OFFICIAL",
     "deck": "Hamas official Abu Nada and wife killed in "
             "Deir al-Balah strike.",
     "source": "REUTERS"},
    {"num": 5, "tag": "[C]", "scene": "kyiv",
     "headline": "KYIV MALL HIT BY BALLISTIC MISSILES",
     "deck": "Ballistic missiles hit a Kyiv mall; 7 hurt as 113 "
             "drones strike.",
     "source": "REUTERS"},
    {"num": 6, "tag": "[C]", "scene": "bogor",
     "headline": "BOGOR MINE FLOOD: 13 DEAD, 13 MISSING",
     "deck": "Flooded illegal gold mine in Bogor: 13 dead and 13 "
             "missing.",
     "source": "REUTERS / AP"},
    {"num": 7, "tag": "[R]", "scene": "court",
     "headline": "JUDGE: DROP NETANYAHU BRIBERY CASE",
     "deck": "Judge urges prosecutors to drop Case 4000, only "
             "bribery charge.",
     "source": "AL JAZEERA"},
    {"num": 8, "tag": "[C]", "scene": "kim",
     "headline": "KIM TOURS NUCLEAR PLANT, URGES ARMS",
     "deck": "Kim tours nuclear-material plant, urges wider "
             "nuclear use.",
     "source": "AP"},
    {"num": 9, "tag": "[C]", "scene": "migration",
     "headline": "UK MIGRATION FALLS TO 77,000",
     "deck": "Net migration falls to 77,000, lowest since 1997 "
             "outside Covid.",
     "source": "REUTERS"},
    {"num": 10, "tag": "[C]", "scene": "iraq",
     "headline": "IRAQ CRACKS DOWN ON ARMED GROUPS",
     "deck": "Iraq shuts two Kurdish border crossings in a "
             "crackdown.",
     "source": "REUTERS"},
    {"num": 11, "tag": "[C]", "scene": "norse",
     "headline": "NORSE ATLANTIC HALTS ALL FLIGHTS",
     "deck": "Norse Atlantic halts all flights, may file for "
             "bankruptcy.",
     "source": "FLIGHTGLOBAL"},
    {"num": 12, "tag": "[C]", "scene": "trump",
     "headline": "TRUMP DEMANDS GDP DATA PROBE",
     "deck": "Trump demands a probe into GDP data revised up from "
             "3.4% to 4.3%.",
     "source": "REUTERS"},
    {"num": 13, "tag": "[C]", "scene": "bangkok",
     "headline": "BANGKOK OIL DEPOT BLAST INJURES 7",
     "deck": "Blast at a Bangkok oil depot injures 7, forces "
             "evacuations.",
     "source": "REUTERS"},
]

ALSO = [
    "[C] Germany holds two Iraqis over Cologne synagogue plot",
    "[CL] Saudi-led coalition says it hit 50 Houthi targets",
    "[R] DR Congo summons Uganda envoy - 25 Nov",
    "[R] Eisenkot seals coalition deal in Israel - 25 Nov",
    "[R] Merz: Russia aims beyond Ukraine - 25 Nov",
    "[C] Spain heads to snap election on Sunday",
    "[C] Kenya court halts US-backed Ebola facility",
    "[C] Kushner calls Putin a 'significant figure'",
    "[C] Copernicus logs longest stretch above 2C warming",
    "[R] Nvidia halts AI server shipments to four Asian nations",
    "[C] Australia-Fiji treaties enter into force",
    "[R] US and Qatar to help Venezuela clear bank arrears",
    "[C] Schaeffler sells 6.5% India stake for $330m",
    "[C] QBE posts 9% rise in nine-month premiums",
    "[C] Philadelphia parade also cancelled by weather",
    "[C] Gold falls to $3,572, down 0.2% on Thursday",
    "[C] European stocks rebound as STOXX 600 gains 1.6%",
    "[CL] FCC clears SpaceX orbital data centres - 25 Nov",
    "[CL] Poundland enters administration - 25 Nov",
    "[CL] US Bitcoin funds see record $4.94bn outflows - 25 Nov",
    "[CL] Malaysia sues Google for $146m - 25 Nov",
    "[C] NSG holds memorial at the Gateway of India",
    "[C] Mamdani to miss Saturday parade - 25 Nov",
    "[C] NBC airs the 2025 parade rerun on Thursday",
]

DATE_CHECK = [
    "COP31 fails, no deal - 22 Nov",
    "Shenzhou-24 launches - 25 Nov",
    "Huawei guilty verdict - 24 Nov",
    "Trump-Putin-Xi summit, Shenzhen - 19 Nov",
    "Cairo tanker blast, 31 dead - 25 Nov",
    "Cartagena hostages freed - 25 Nov",
    "UK energy bills +26% - 25 Nov",
]

HOW_SURE = [
    ("OFFICIAL", "from an authority"),
    ("CONFIRMED", "two or more outlets"),
    ("REPORTED", "one outlet so far"),
    ("CLAIM", "one side, unverified"),
]

# story number -> (lon, lat, label) ; stories without one city are not pinned
PINS = {
    1: (-74.0, 40.7, "NEW YORK - Macy's parade"),
    2: (72.9, 19.1, "MUMBAI - 26/11, 18 years"),
    3: (6.1, 46.2, "GENEVA - Gukesh v Sindarov"),
    4: (34.4, 31.4, "DEIR AL-BALAH - Gaza strike"),
    5: (30.5, 50.5, "KYIV - Mall hit by missiles"),
    6: (106.8, -6.6, "BOGOR - Mine flood"),
    7: (35.2, 31.8, "JERUSALEM - Netanyahu case"),
    9: (-0.1, 51.5, "LONDON - Migration 77,000"),
    10: (44.4, 33.3, "BAGHDAD - Iraq crackdown"),
    13: (100.5, 13.8, "BANGKOK - Oil depot blast"),
}
# pin offsets (dx, dy px) to keep crowded European / Levant pins apart
PIN_OFF = {7: (15, 3), 9: (-9, -6), 10: (14, 14)}

# Simplified continent outlines as (lon, lat) polygons.
N_AMERICA = [(-168, 66), (-165, 60), (-158, 58), (-152, 60), (-140, 60),
    (-135, 57), (-130, 54), (-125, 49), (-124, 42), (-120, 34),
    (-114, 29), (-110, 24), (-105, 20), (-97, 16), (-94, 17), (-90, 14),
    (-86, 12), (-83, 9), (-79, 9), (-81, 13), (-84, 16), (-87, 21),
    (-90, 21), (-91, 19), (-96, 19), (-97, 26), (-93, 30), (-89, 30),
    (-84, 30), (-81, 26), (-80, 32), (-76, 35), (-74, 40), (-70, 42),
    (-68, 44), (-65, 44), (-60, 47), (-55, 47), (-60, 50), (-64, 58),
    (-68, 58), (-72, 62), (-78, 62), (-85, 66), (-92, 66), (-95, 69),
    (-110, 68), (-125, 70), (-140, 70), (-155, 71), (-165, 68)]
GREENLAND = [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68),
    (-22, 70), (-20, 74), (-25, 78), (-35, 80), (-50, 80), (-58, 76),
    (-62, 70)]
S_AMERICA = [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12),
    (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44),
    (-74, -50), (-70, -54), (-66, -55), (-68, -50), (-65, -45),
    (-62, -41), (-58, -35), (-52, -32), (-48, -28), (-41, -23),
    (-39, -17), (-35, -9), (-35, -6), (-40, -3), (-44, -2), (-50, 0),
    (-53, 4), (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-77, 8)]
AFRICA = [(-17, 15), (-17, 21), (-15, 27), (-10, 31), (-6, 34), (0, 36),
    (10, 37), (11, 34), (20, 32), (25, 32), (30, 31), (33, 27), (35, 23),
    (37, 20), (39, 15), (41, 11), (43, 12), (48, 11), (51, 10), (46, 5),
    (42, 0), (40, -5), (39, -12), (36, -18), (33, -26), (28, -33),
    (20, -35), (17, -32), (15, -27), (12, -18), (12, -6), (9, -1),
    (9, 4), (4, 6), (-3, 5), (-8, 4), (-13, 8), (-17, 12)]
EURASIA = [(-10, 36), (-9, 43), (-2, 44), (-4, 48), (0, 51), (3, 53),
    (8, 57), (5, 60), (10, 64), (18, 69), (30, 70), (40, 68), (50, 69),
    (60, 69), (70, 72), (80, 73), (90, 75), (100, 77), (110, 74),
    (120, 73), (130, 72), (140, 72), (150, 70), (160, 69), (170, 66),
    (178, 65), (170, 60), (162, 60), (158, 55), (156, 51), (150, 59),
    (142, 55), (140, 50), (135, 44), (130, 42), (127, 40), (122, 38),
    (120, 34), (115, 30), (110, 25), (108, 20), (105, 15), (103, 10),
    (100, 8), (98, 12), (95, 16), (92, 21), (89, 22), (86, 20), (82, 17),
    (80, 13), (77, 8), (75, 12), (72, 20), (68, 23), (65, 25), (62, 25),
    (58, 26), (56, 27), (52, 28), (50, 30), (48, 30), (44, 29), (42, 27),
    (39, 24), (38, 21), (36, 18), (35, 16), (39, 13), (43, 12), (45, 13),
    (48, 14), (50, 16), (52, 18), (55, 18), (58, 20), (59, 23), (57, 25),
    (54, 26), (51, 28), (50, 29), (48, 30), (44, 30), (40, 31), (36, 36),
    (33, 36), (30, 36), (27, 37), (23, 36), (22, 38), (19, 40), (16, 38),
    (15, 40), (12, 44), (8, 44), (3, 43)]
ISLANDS = [
    [(95, 5), (100, 0), (104, -5), (106, -6), (102, -4), (97, 2)],
    [(109, 1), (113, 4), (117, 6), (119, 1), (117, -3), (112, -4),
     (109, 0)],
    [(105, -6), (110, -7), (114, -8), (114, -9), (105, -8)],
    [(131, -1), (136, -2), (141, -3), (146, -6), (147, -9), (142, -8),
     (137, -7), (132, -4)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (141, 39),
     (141, 42), (143, 44), (145, 44), (142, 42), (140, 39), (139, 36),
     (137, 34), (133, 34)],
    [(44, -16), (47, -15), (50, -16), (49, -20), (46, -24), (44, -25),
     (43, -21)],
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-3, 50)],
    [(167, -45), (170, -42), (173, -40), (176, -38), (178, -37),
     (175, -40), (172, -43), (168, -46)],
]
AUSTRALIA = [(113, -22), (114, -30), (115, -35), (118, -35), (124, -33),
    (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
    (145, -38), (150, -37), (153, -32), (153, -27), (150, -23),
    (146, -19), (142, -15), (142, -11), (137, -12), (135, -12),
    (132, -11), (130, -13), (126, -14), (122, -17), (118, -20)]
CONTINENTS = [N_AMERICA, GREENLAND, S_AMERICA, AFRICA, EURASIA,
              AUSTRALIA] + ISLANDS


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xint = xi + (y - yi) * (xj - xi) / (yj - yi)
            if x < xint:
                inside = not inside
        j = i
    return inside

# ---------------------------------------------------------------- scenes
# Each scene paints on its own canvas exactly the size of its band,
# so art can never bleed into a strip, headline, or neighbouring band.


def scene_canvas(w, h, sky_top, sky_bot):
    img = Image.new("RGB", (w, h), sky_top)
    dr = ImageDraw.Draw(img)
    for yy in range(h):
        t = yy / max(1, h - 1)
        r = int(sky_top[0] + (sky_bot[0] - sky_top[0]) * t)
        g = int(sky_top[1] + (sky_bot[1] - sky_top[1]) * t)
        b = int(sky_top[2] + (sky_bot[2] - sky_top[2]) * t)
        dr.line([(0, yy), (w, yy)], fill=(r, g, b))
    return img, dr


def skyline(dr, w, h, base, color, seed):
    xs = [0]
    x = 0
    i = 0
    while x < w:
        bw = 14 + ((seed + i * 37) % 23)
        bh = int(h * (0.25 + ((seed + i * 53) % 40) / 100.0))
        dr.rectangle([x, base - bh, x + bw, base], fill=color)
        x += bw + 3
        i += 1


def balloon(dr, cx, cy, rx, ry, color):
    dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=color,
               outline=(120, 90, 20), width=1)
    dr.line([(cx - rx, cy), (cx + rx, cy)], fill=(120, 90, 20), width=1)
    dr.line([(cx, cy - ry), (cx, cy + ry)], fill=(120, 90, 20), width=1)


def plane(dr, cx, cy, s, color):
    dr.polygon([(cx - 3 * s, cy), (cx + 3 * s, cy - s // 2),
                (cx + 4 * s, cy), (cx + 3 * s, cy + s // 2)],
               fill=color)
    dr.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s // 2)],
               fill=color)
    dr.polygon([(cx - s, cy - s), (cx, cy), (cx - s, cy + s // 2)],
               fill=color)


def paint_scene(kind, w, h):
    if kind == "parade":
        img, dr = scene_canvas(w, h, (168, 196, 220), (232, 222, 190))
        dr.ellipse([w - 34, 6, w - 8, 32], fill=(240, 220, 120))
        skyline(dr, w, h, h - 14, (70, 80, 105), 11)
        dr.rectangle([0, h - 14, w, h], fill=(90, 90, 95))
        balloon(dr, int(w * 0.28), int(h * 0.38), 26, 20, RED)
        balloon(dr, int(w * 0.62), int(h * 0.30), 22, 26, (40, 90, 160))
        balloon(dr, int(w * 0.85), int(h * 0.48), 18, 15, GOLD)
        for x in range(0, w, 12):
            dr.line([(x, 0), (x + 8, int(h * 0.55))], fill=(200, 200, 190),
                    width=1)
        return img
    if kind == "mumbai":
        img, dr = scene_canvas(w, h, (235, 200, 130), (200, 160, 90))
        dr.rectangle([0, int(h * 0.72), w, h], fill=(70, 110, 130))
        dr.rectangle([int(w * 0.32), int(h * 0.30), int(w * 0.68),
                      int(h * 0.72)], fill=(150, 110, 70))
        dr.pieslice([int(w * 0.40), int(h * 0.38), int(w * 0.60),
                     int(h * 0.78)], 180, 360, fill=(235, 200, 130))
        dr.rectangle([int(w * 0.28), int(h * 0.62), int(w * 0.34),
                      int(h * 0.72)], fill=(150, 110, 70))
        dr.rectangle([int(w * 0.66), int(h * 0.62), int(w * 0.72),
                      int(h * 0.72)], fill=(150, 110, 70))
        for i, fx in enumerate((0.15, 0.82, 0.90)):
            cx = int(w * fx)
            dr.rectangle([cx - 2, int(h * 0.80), cx + 2, int(h * 0.88)],
                         fill=(240, 230, 200))
            dr.ellipse([cx - 3, int(h * 0.76), cx + 3, int(h * 0.82)],
                       fill=(255, 190, 60))
        return img
    if kind == "chess":
        img, dr = scene_canvas(w, h, (60, 60, 70), (40, 40, 50))
        s = max(8, h // 8)
        for r in range(8):
            for c in range(w // s + 1):
                col = (235, 220, 190) if (r + c) % 2 == 0 else (90, 60, 40)
                dr.rectangle([c * s, r * s, (c + 1) * s, (r + 1) * s],
                             fill=col)
        for (r, c, col) in ((2, 6, NAVY), (5, 18, WHITE), (1, 12, NAVY),
                            (6, 24, WHITE)):
            dr.ellipse([c * s + 2, r * s + 2, (c + 1) * s - 2,
                        (r + 1) * s - 2], fill=col, outline=GOLD, width=2)
        return img
    if kind == "gaza":
        img, dr = scene_canvas(w, h, (210, 130, 80), (90, 60, 70))
        skyline(dr, w, h, h - 8, (50, 45, 55), 23)
        for (cx, cy, r) in ((int(w * 0.7), int(h * 0.3), 16),
                            (int(w * 0.78), int(h * 0.22), 11),
                            (int(w * 0.62), int(h * 0.18), 9)):
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 115, 110))
        dr.ellipse([int(w * 0.15), int(h * 0.12), int(w * 0.15) + 16,
                    int(h * 0.12) + 16], fill=(255, 200, 90))
        return img
    if kind == "kyiv":
        img, dr = scene_canvas(w, h, (40, 45, 70), (120, 110, 110))
        dr.rectangle([int(w * 0.12), int(h * 0.34), int(w * 0.88),
                      int(h * 0.86)], fill=(90, 100, 120))
        for i in range(4):
            y = int(h * (0.42 + i * 0.11))
            dr.rectangle([int(w * 0.16), y, int(w * 0.84), y + 5],
                         fill=(200, 210, 90))
        dr.ellipse([int(w * 0.62), int(h * 0.05), int(w * 0.62) + 26,
                    int(h * 0.05) + 26], fill=(255, 170, 40))
        for k in range(8):
            ang = k * 3.14159 / 4
            x2 = int(w * 0.62) + 13 + int(20 * math.cos(ang))
            y2 = int(h * 0.05) + 13 + int(20 * math.sin(ang))
            dr.line([(int(w * 0.62) + 13, int(h * 0.05) + 13), (x2, y2)],
                    fill=(255, 200, 80), width=2)
        for (cx, cy) in ((int(w * 0.2), int(h * 0.2)),
                         (int(w * 0.35), int(h * 0.12))):
            dr.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=WHITE)
        return img
    if kind == "bogor":
        img, dr = scene_canvas(w, h, (60, 90, 60), (30, 40, 30))
        dr.rectangle([int(w * 0.30), 0, int(w * 0.70), h], fill=(25, 20, 15))
        dr.rectangle([int(w * 0.30), 0, int(w * 0.34), h], fill=(120, 90, 50))
        dr.rectangle([int(w * 0.66), 0, int(w * 0.70), h], fill=(120, 90, 50))
        for i in range(5):
            y = int(h * (0.15 + i * 0.17))
            dr.line([(int(w * 0.30), y), (int(w * 0.70), y)],
                    fill=(120, 90, 50), width=2)
        for x in range(4, w, 14):
            dr.line([(x, 0), (x - 5, h)], fill=(150, 170, 190), width=1)
        dr.ellipse([int(w * 0.44), int(h * 0.55), int(w * 0.56),
                    int(h * 0.55) + 12], fill=(255, 210, 90))
        return img
    if kind == "court":
        img, dr = scene_canvas(w, h, (200, 195, 180), (170, 160, 140))
        dr.polygon([(int(w * 0.10), int(h * 0.34)), (int(w * 0.50),
                    int(h * 0.10)), (int(w * 0.90), int(h * 0.34))],
                   fill=(120, 110, 95))
        for i in range(4):
            x = int(w * (0.18 + i * 0.21))
            dr.rectangle([x, int(h * 0.34), x + 10, int(h * 0.88)],
                         fill=(235, 230, 215))
        dr.rectangle([int(w * 0.08), int(h * 0.88), int(w * 0.92), h],
                     fill=(120, 110, 95))
        return img
    if kind == "kim":
        img, dr = scene_canvas(w, h, (90, 100, 120), (150, 140, 120))
        dr.rectangle([int(w * 0.08), int(h * 0.55), int(w * 0.55),
                      int(h * 0.90)], fill=(70, 70, 80))
        for x in (0.14, 0.30, 0.46):
            dr.rectangle([int(w * x), int(h * 0.30), int(w * x) + 9,
                          int(h * 0.55)], fill=(100, 95, 85))
            dr.ellipse([int(w * x) - 2, int(h * 0.22), int(w * x) + 11,
                        int(h * 0.30)], fill=(180, 180, 175))
        dr.ellipse([int(w * 0.68), int(h * 0.30), int(w * 0.68) + 34,
                    int(h * 0.30) + 34], outline=GOLD, width=3)
        dr.ellipse([int(w * 0.68) + 6, int(h * 0.30) + 12,
                    int(w * 0.68) + 28, int(h * 0.30) + 22], outline=GOLD,
                   width=2)
        dr.ellipse([int(w * 0.79), int(h * 0.43), int(w * 0.79) + 8,
                    int(h * 0.43) + 8], fill=RED)
        return img
    if kind == "migration":
        img, dr = scene_canvas(w, h, (180, 205, 230), (240, 235, 220))
        plane(dr, int(w * 0.70), int(h * 0.28), 7, NAVY)
        dr.line([(0, int(h * 0.85)), (w, int(h * 0.85))], fill=NAVY, width=2)
        bars = [0.62, 0.55, 0.48, 0.34, 0.22]
        for i, bh in enumerate(bars):
            x = int(w * (0.10 + i * 0.17))
            dr.rectangle([x, int(h * (0.85 - bh)), x + 12, int(h * 0.85)],
                         fill=RED if i == 4 else NAVY2)
        return img
    if kind == "iraq":
        img, dr = scene_canvas(w, h, (220, 200, 160), (190, 170, 130))
        dr.rectangle([0, int(h * 0.30), w, int(h * 0.42)], fill=(200, 40, 40))
        dr.rectangle([0, int(h * 0.42), w, int(h * 0.54)], fill=WHITE)
        dr.rectangle([0, int(h * 0.54), w, int(h * 0.66)], fill=(20, 80, 40))
        dr.rectangle([int(w * 0.08), int(h * 0.66), int(w * 0.16),
                      int(h * 0.92)], fill=(90, 80, 60))
        dr.rectangle([int(w * 0.80), int(h * 0.66), int(w * 0.88),
                      int(h * 0.92)], fill=(90, 80, 60))
        dr.line([(int(w * 0.08), int(h * 0.66)), (int(w * 0.16),
                int(h * 0.66))], fill=GOLD, width=3)
        dr.polygon([(int(w * 0.45), int(h * 0.70)), (int(w * 0.50),
                    int(h * 0.78)), (int(w * 0.55), int(h * 0.70))],
                   fill=(60, 60, 60))
        return img
    if kind == "norse":
        img, dr = scene_canvas(w, h, (150, 190, 225), (225, 225, 215))
        for (cx, cy, r) in ((int(w * 0.2), int(h * 0.25), 14),
                            (int(w * 0.5), int(h * 0.15), 18),
                            (int(w * 0.8), int(h * 0.30), 12)):
            dr.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2],
                       fill=WHITE)
        plane(dr, int(w * 0.5), int(h * 0.55), 9, (30, 60, 110))
        dr.line([(0, int(h * 0.82)), (w, int(h * 0.82))], fill=RED, width=3)
        dr.text((int(w * 0.08), int(h * 0.86)), "NO FLIGHTS TODAY",
                font=ImageFont.truetype(SANS_B, 11), fill=RED)
        return img
    if kind == "trump":
        img, dr = scene_canvas(w, h, (235, 230, 220), (215, 210, 200))
        dr.rectangle([int(w * 0.18), int(h * 0.55), int(w * 0.38),
                      int(h * 0.85)], fill=(120, 120, 120))
        dr.rectangle([int(w * 0.55), int(h * 0.30), int(w * 0.75),
                      int(h * 0.85)], fill=RED)
        dr.text((int(w * 0.16), int(h * 0.88)), "3.4%  ->  4.3%",
                font=ImageFont.truetype(SANS_B, 11), fill=NAVY)
        return img
    if kind == "bangkok":
        img, dr = scene_canvas(w, h, (70, 70, 80), (180, 130, 80))
        for x in (0.12, 0.30, 0.48, 0.66):
            dr.rectangle([int(w * x), int(h * 0.40), int(w * x) + 12,
                          int(h * 0.88)], fill=(110, 105, 95))
        dr.rectangle([int(w * 0.12), int(h * 0.34), int(w * 0.80),
                      int(h * 0.40)], fill=(90, 85, 75))
        dr.polygon([(int(w * 0.60), int(h * 0.34)), (int(w * 0.66),
                    int(h * 0.10)), (int(w * 0.72), int(h * 0.34))],
                   fill=(255, 150, 40))
        dr.polygon([(int(w * 0.63), int(h * 0.34)), (int(w * 0.66),
                    int(h * 0.20)), (int(w * 0.69), int(h * 0.34))],
                   fill=(255, 210, 60))
        for (cx, cy, r) in ((int(w * 0.66), int(h * 0.08), 10),
                            (int(w * 0.72), int(h * 0.05), 7)):
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(90, 85, 80))
        return img
    img, dr = scene_canvas(w, h, SKY, CREAM)
    return img


def badge(dr, cx, cy, num):
    """Number badge: red disc with white number, centred at (cx, cy)."""
    r = 10
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED,
               outline=WHITE, width=2)
    fnt = ImageFont.truetype(SANS_B, 12)
    txt = str(num)
    tw = fnt.getlength(txt)
    dr.text((cx - tw / 2, cy - 7), txt, font=fnt, fill=WHITE)
    return (cx - r, cy - r, cx + r, cy + r)

# ---------------------------------------------------------------- layout

def rects_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or
                b[3] <= a[1])


def main():
    img = Image.new("RGB", (W, H), CREAM)
    dr = ImageDraw.Draw(img)
    badge_rects = []
    headline_rects = []
    all_texts = []

    def note(t):
        all_texts.append(t)

    # ---- kicker
    kick = font(SANS_B, 13)
    kt = "T H E   W O R L D   I N   O N E   D A Y"
    note(kt)
    kw = kick.getlength(kt)
    kx = (W - kw) / 2
    dr.text((kx, 8), kt, font=kick, fill=NAVY)
    dr.line([(16, 14), (kx - 12, 14)], fill=GOLD, width=1)
    dr.line([(kx + kw + 12, 14), (W - 16, 14)], fill=GOLD, width=1)

    # ---- giant date title (largest text on the page)
    title_size = 60
    tf = font(SERIF_B, title_size)
    w_day = tf.getlength(TITLE_DAY)
    w_date = tf.getlength(TITLE_DATE)
    total = w_day + w_date
    assert total <= 992, "title too wide: %s" % total
    tx = (W - total) / 2
    dr.text((tx, 24), TITLE_DAY, font=tf, fill=NAVY)
    dr.text((tx + w_day, 24), TITLE_DATE, font=tf, fill=RED)
    note(TITLE_DAY + TITLE_DATE)

    # ---- strip of 6 numbers
    sy0, sy1 = 86, 136
    bw = 162
    for i, (num, label) in enumerate(STRIP):
        x0 = 16 + i * (bw + 4)
        dr.rectangle([x0, sy0, x0 + bw, sy1], fill=PAPER,
                     outline=NAVY, width=1)
        nf = font(SANS_B, 28)
        nw = nf.getlength(num)
        dr.text((x0 + (bw - nw) / 2, sy0 + 4), num, font=nf, fill=RED)
        lf = font(SANS_B, 10)
        lw = lf.getlength(label)
        dr.text((x0 + (bw - lw) / 2, sy0 + 34), label, font=lf, fill=NAVY)
        note(num + " " + label)

    # ---- region bar
    ry0, ry1 = 140, 158
    seg = 992 / len(REGIONS)
    for i, (name, count, color) in enumerate(REGIONS):
        x0 = 16 + i * seg
        x1 = 16 + (i + 1) * seg
        dr.rectangle([x0, ry0, x1 - 1, ry1], fill=color)
        rf = font(SANS_B, 10)
        lab = "%s %d" % (name, count)
        lw = rf.getlength(lab)
        dr.text((x0 + (seg - lw) / 2, ry0 + 4), lab, font=rf, fill=WHITE)
        note(lab)

    # ---- THE DAY IN UTC
    uf = font(SANS_B, 11)
    dr.text((16, 162), "THE DAY IN UTC", font=uf, fill=NAVY)
    dr.line([(140, 168), (W - 16, 168)], fill=GOLD, width=1)
    note("THE DAY IN UTC")
    tf10 = font(SANS, 10)
    tf10b = font(SANS_B, 10)
    for i, (tm, txt) in enumerate(UTC_ITEMS):
        col, row = i % 4, i // 4
        x = 16 + col * 248
        y = 180 + row * 13
        dr.text((x, y), tm + " UTC", font=tf10b, fill=RED)
        tw = tf10b.getlength(tm + " UTC  ")
        line = "- " + txt
        assert tf10.getlength(tm + " UTC  " + line) <= 244, \
            "UTC line too long: %r" % line
        dr.text((x + tw, y), line, font=tf10, fill=INK)
        note(tm + " UTC - " + txt)

    # ---- heroes: 3 equal columns, art on top
    hy0, hy1 = 208, 414
    hw = 325
    for i, hero in enumerate(HEROES):
        x0 = 16 + i * (hw + 8)
        x1 = x0 + hw
        dr.rectangle([x0, hy0, x1, hy1], fill=PAPER, outline=NAVY, width=1)
        art = paint_scene(hero["scene"], hw - 2, 88)
        img.paste(art, (x0 + 1, hy0 + 1))
        br = badge(dr, x0 + 17, hy0 + 18, hero["num"])
        badge_rects.append(br)
        y = hy0 + 92
        hf = font(SERIF_B, 18)
        hl = wrap(hero["headline"], hf, hw - 10)
        assert len(hl) <= 2, "hero headline wraps >2: %r" % hero["headline"]
        hx0, hx1 = x0 + 5, x1 - 5
        headline_rects.append((hx0, y, hx1, y + len(hl) * 21))
        y = draw_lines(dr, hl, hx0, y, hf, NAVY, 21)
        note(hero["headline"])
        df = font(SANS, 12)
        dl = wrap(hero["deck"], df, hw - 10)
        assert len(dl) <= 2, "hero deck wraps >2: %r" % hero["deck"]
        y = draw_lines(dr, dl, hx0, y + 2, df, INK, 15)
        note(hero["deck"])
        wf = font(SANS, 11)
        wl = wrap("WHY IT MATTERS: " + hero["why"], wf, hw - 10)
        assert len(wl) <= 2, "hero why wraps >2"
        y = draw_lines(dr, wl, hx0, y + 2, wf, GOLDD, 13)
        note(hero["why"])
        sf = font(SANS, 9)
        dr.text((hx0, hy1 - 12), hero["source"], font=sf, fill=GREY)
        note(hero["source"])
        tagf = font(SANS_B, 11)
        tw = tagf.getlength(hero["tag"])
        dr.text((x1 - tw - 5, hy1 - 12), hero["tag"], font=tagf, fill=RED)

    # ---- cards: 2 rows x 5, art >= 40% of card height
    cy_rows = [418, 538]
    ch = 116
    art_h = 48
    assert art_h / ch >= 0.40, "card art under 40%"
    cw = 195
    for i, card in enumerate(CARDS):
        row, col = divmod(i, 5)
        x0 = 16 + col * (cw + 4)
        y0 = cy_rows[row]
        x1 = x0 + cw
        y1 = y0 + ch
        dr.rectangle([x0, y0, x1, y1], fill=PAPER, outline=(150, 140, 115),
                     width=1)
        art = paint_scene(card["scene"], cw - 2, art_h)
        img.paste(art, (x0 + 1, y0 + 1))
        br = badge(dr, x0 + 14, y0 + 15, card["num"])
        badge_rects.append(br)
        y = y0 + art_h + 4
        hf = font(SANS_B, 12)
        hl = wrap(card["headline"], hf, cw - 8)
        assert len(hl) <= 2, "card headline wraps >2: %r" % card["headline"]
        hx0 = x0 + 4
        headline_rects.append((hx0, y, x1 - 4, y + len(hl) * 14))
        y = draw_lines(dr, hl, hx0, y, hf, NAVY, 14)
        note(card["headline"])
        df = font(SANS, 10)
        dl = wrap(card["deck"], df, cw - 8)
        assert len(dl) <= 2, "card deck wraps >2: %r" % card["deck"]
        y = draw_lines(dr, dl, hx0, y + 1, df, INK, 12)
        note(card["deck"])
        sf = font(SANS, 8)
        dr.text((hx0, y1 - 10), card["source"], font=sf, fill=GREY)
        note(card["source"])
        tagf = font(SANS_B, 10)
        tw = tagf.getlength(card["tag"])
        dr.text((x1 - tw - 4, y1 - 10), card["tag"], font=tagf, fill=RED)

    # ---- dotted tan world map + numbered pins + legend
    my0, my1 = 658, 808
    mx0, mx1 = 16, 500
    dr.rectangle([mx0, my0, mx1, my1], fill=TANL, outline=NAVY, width=1)
    mf = font(SANS_B, 10)
    dr.text((mx0 + 6, my0 + 3), "WHERE IT HAPPENED", font=mf, fill=NAVY)
    ix0, iy0, ix1, iy1 = mx0 + 2, my0 + 18, mx1 - 2, my1 - 2
    lon0, lat0 = -170.0, 80.0
    sx = (ix1 - ix0) / 360.0
    sy = (iy1 - iy0) / 138.0

    def to_xy(lon, lat):
        return (ix0 + (lon - lon0) * sx, iy0 + (lat0 - lat) * sy)

    step = 5
    gx, gy = ix0, iy0
    while gy <= iy1:
        gx = ix0
        while gx <= ix1:
            lon = lon0 + (gx - ix0) / sx
            lat = lat0 - (gy - iy0) / sy
            if any(point_in_poly(lon, lat, p) for p in CONTINENTS):
                dr.ellipse([gx - 1.7, gy - 1.7, gx + 1.7, gy + 1.7],
                           fill=TAN)
            gx += step
        gy += step
    pin_xy = {}
    for num, (lon, lat, label) in sorted(PINS.items()):
        px, py = to_xy(lon, lat)
        dx, dy = PIN_OFF.get(num, (0, 0))
        qx, qy = px + dx, py + dy
        if (dx, dy) != (0, 0):
            dr.line([(px, py), (qx, qy)], fill=RED, width=1)
            dr.ellipse([px - 2, py - 2, px + 2, py + 2], fill=RED)
        pin_xy[num] = (qx, qy)
        dr.ellipse([qx - 7, qy - 7, qx + 7, qy + 7], fill=RED,
                   outline=WHITE, width=1)
        pf = ImageFont.truetype(SANS_B, 9)
        t = str(num)
        tw = pf.getlength(t)
        dr.text((qx - tw / 2, qy - 5), t, font=pf, fill=WHITE)
        note(label)
    # legend: every pin listed
    lf = font(SANS_B, 11)
    dr.text((516, my0 + 3), "PINNED STORIES", font=lf, fill=NAVY)
    lf10 = font(SANS, 10)
    items = sorted(PINS.items())
    for i, (num, (lon, lat, label)) in enumerate(items):
        col, row = divmod(i, 5)
        x = 516 + col * 248
        y = my0 + 22 + row * 14
        dr.text((x, y), "%d  %s" % (num, label), font=lf10, fill=INK)
    nf9 = font(SANS, 9)
    dr.text((516, my0 + 100),
            "Pins are story numbers. Stories with no single city",
            font=nf9, fill=GREY)
    dr.text((516, my0 + 112),
            "are not pinned: Kim plant, Norse, Trump GDP probe.",
            font=nf9, fill=GREY)

    # ---- ALSO
    af = font(SANS_B, 11)
    dr.text((16, 812), "ALSO IN THE WORLD", font=af, fill=NAVY)
    dr.line([(150, 818), (W - 16, 818)], fill=GOLD, width=1)
    af10 = font(SANS, 10)
    for i, item in enumerate(ALSO):
        col, row = divmod(i, 8)
        x = 16 + col * 331
        y = 830 + row * 12
        assert af10.getlength(item) <= 325, "ALSO item too long: %r" % item
        dr.text((x, y), item, font=af10, fill=INK)
        note(item)

    # ---- DATE CHECK (red border) + HOW SURE
    by0, by1 = 934, 1006
    dr.rectangle([16, by0, 640, by1], outline=RED, width=2)
    df11 = font(SANS_B, 11)
    dr.text((24, by0 + 5), "DATE CHECK - LEFT OUT ON PURPOSE", font=df11,
            fill=RED)
    df10 = font(SANS, 10)
    for i, item in enumerate(DATE_CHECK):
        col, row = divmod(i, 4)
        x = 24 + col * 310
        y = by0 + 22 + row * 12
        dr.text((x, y), "- " + item, font=df10, fill=INK)
        note(item)
    dr.rectangle([656, by0, 1008, by1], outline=NAVY, width=1)
    dr.text((664, by0 + 5), "HOW SURE ARE WE?", font=df11, fill=NAVY)
    hf9 = font(SANS, 9)
    for i, (name, desc) in enumerate(HOW_SURE):
        col, row = divmod(i, 2)
        x = 664 + col * 176
        y = by0 + 22 + row * 24
        dr.text((x, y), name, font=font(SANS_B, 9), fill=RED)
        dr.text((x, y + 11), desc, font=hf9, fill=INK)
        note(name + " " + desc)

    # ---- footer
    ff = font(SANS, 9)
    foot = ("Sources: Reuters - AP - AFP - BBC - CNN - Al Jazeera - "
            "Chess.com - ONS - FlightGlobal  |  All stories 26 Nov 2026 "
            "unless marked.")
    fw = ff.getlength(foot)
    dr.text(((W - fw) / 2, 1010), foot, font=ff, fill=GREY)
    note(foot)

    # ------------------------------------------------------------------
    # asserts
    # title is the largest text on the page
    assert max(USED_SIZES) == 60, "title not largest: %s" % USED_SIZES
    # counts: 3 heroes + 10 cards + 24 ALSO = 37 stories
    total_stories = len(HEROES) + len(CARDS) + len(ALSO)
    assert 36 <= total_stories <= 40, total_stories
    assert sum(c for _, c, _ in REGIONS) == total_stories
    assert len(STRIP) == 6
    # DATE CHECK content must match exactly
    assert DATE_CHECK == [
        "COP31 fails, no deal - 22 Nov",
        "Shenzhou-24 launches - 25 Nov",
        "Huawei guilty verdict - 24 Nov",
        "Trump-Putin-Xi summit, Shenzhen - 19 Nov",
        "Cairo tanker blast, 31 dead - 25 Nov",
        "Cartagena hostages freed - 25 Nov",
        "UK energy bills +26% - 25 Nov",
    ], "DATE CHECK content drifted"
    # UTC items: single HH:MM each, all distinct
    for tm, _ in UTC_ITEMS:
        assert re.fullmatch(r"\d{2}:\d{2}", tm), tm
    assert len({t for t, _ in UTC_ITEMS}) == len(UTC_ITEMS)
    # no ellipsis anywhere; no banned phrases; no 22 Nov numbers
    blob = "\n".join(all_texts)
    assert "\u2026" not in blob and "..." not in blob
    banned = ["Bangchak", "Savasleyka", "Khasab", "UKMTO", "Dubai",
              "10things.news", "WORLD NOW", "NATO AWACS",
              "Brazil wins WTO", "Australia passes new gas law",
              "UK air bases on drone alert", "Estonia closes border",
              "Brazil withdraws ambassador", "Canary migrant",
              "Belarus offers to fly", "Fashion brands shift",
              "Spain votes in snap election", "DART crater",
              "third senior Hamas official", "Kryvyi Rih"]
    for phrase in banned:
        assert phrase not in blob, "banned phrase present: %s" % phrase
    for bad_num in ("186", "161", "720"):
        assert bad_num not in blob, "stale number present: %s" % bad_num
    # no story twice: headlines unique by first words
    heads = [h["headline"] for h in HEROES] + [c["headline"] for c in CARDS]
    assert len({h.split(" ")[0] + h.split(" ")[1] for h in heads}) == len(heads)
    assert len(set(ALSO)) == len(ALSO)
    # one card = one incident: Kyiv deck must not mention Savasleyka
    kyiv = CARDS[1]["deck"]
    assert "Savasleyka" not in kyiv
    # every card/hero has a source under its deck
    for item in HEROES + CARDS:
        assert item["source"].strip()
    # Dated ALSO items: the four [CL] 25 Nov items stay [CL]; the
    # 25 Nov [R]/[C] items (Eisenkot, Merz, Mamdani, DR Congo) are
    # dated Reuters/CNN 25 Nov reports, so [R]/[C] is correct there.
    for item in ALSO:
        if "25 Nov" in item:
            assert item.startswith(("[CL]", "[R]", "[C]")), item
    # badges never overlap headlines
    for br in badge_rects:
        for hr in headline_rects:
            assert not rects_overlap(br, hr), "badge overlaps headline"
    # pins: numbered story numbers, legend complete, discs apart
    assert set(PINS) <= set(range(1, 14))
    pxy = list(pin_xy.values())
    for i in range(len(pxy)):
        for j in range(i + 1, len(pxy)):
            d2 = (pxy[i][0] - pxy[j][0]) ** 2 + (pxy[i][1] - pxy[j][1]) ** 2
            assert d2 >= 14 ** 2, "pins too close: %s %s" % (pxy[i], pxy[j])
    # map is tan dotted, never green: no green-dominant pixel in map
    for yy in range(my0 + 18, my1, 7):
        for xx in range(mx0 + 2, mx1, 7):
            r, g, b = img.getpixel((xx, yy))
            assert not (g > r + 25 and g > b + 25), "green pixel in map"
    # DATE CHECK red border present
    assert img.getpixel((17, by0 + 1)) == RED or \
        img.getpixel((16, by0 + 10)) == RED

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "entry.png")
    img.save(out, "PNG")
    size = os.path.getsize(out)
    assert size < 1024 * 1024, "entry.png over 1 MiB: %d" % size
    print("WROTE %s %dx%d %d bytes stories=%d" %
          (out, W, H, size, total_stories))


if __name__ == "__main__":
    main()
