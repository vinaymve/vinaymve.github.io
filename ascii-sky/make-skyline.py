"""Paint a city skyline for ascii-sky (instead of its cloud painting).

Writes skyline.txt (one glyph per cell, its density), skyline-light.webp and
skyline-dark.webp (one colour per cell, per theme) and city-near/far.webp (the
drifting cloud layers, kept to the sky above the towers).

    python3 ascii-sky/make-skyline.py        (needs Pillow)
"""

import random
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
COLS, ROWS = 400, 71
CELL_W, CELL_H = 6, 9.75
GROUND = 21            # the waterline row; towers stand on it, water lies below.
                       # Rows above the towers are open sky that the header (name, toggle) sits in.
WATER_END = 36         # reflections fade out by here
CENTRE = COLS // 2     # the page shows the middle of the band first
RAMP = ".:+*ox%#@"

rnd = random.Random(7)

# What each cell is: kind decides glyph and colour in both themes.
kind = [["sky"] * COLS for _ in range(ROWS)]
shade = [[0.0] * COLS for _ in range(ROWS)]   # 0..1 variation within a kind
lit = [[False] * COLS for _ in range(ROWS)]


def put(c, r, k, s=0.0, on=False):
    if 0 <= r < ROWS:
        c %= COLS
        kind[r][c], shade[r][c], lit[r][c] = k, s, on


# ---- far skyline: low, hazy blocks behind -------------------------------
c = 0
while c < COLS:
    w = rnd.randint(6, 16)
    h = rnd.randint(3, 7)
    for x in range(c, c + w):
        for r in range(GROUND - h, GROUND):
            put(x, r, "far", rnd.random() * 0.3)
    c += w + rnd.randint(-2, 1)

# ---- near skyline: towers, taller towards the middle ---------------------
def tower(left, w, h, style):
    top = GROUND - h
    tone = rnd.random()
    for x in range(left, left + w):
        edge = x in (left, left + w - 1)
        for r in range(top, GROUND):
            window = (not edge) and (x - left) % 2 == 1 and (r - top) % 2 == 1 and r < GROUND - 1
            if window:
                put(x, r, "window", tone, rnd.random() < 0.38)
            else:
                put(x, r, "wall", tone)
    if style == "setback" and w >= 7:
        for x in range(left + 2, left + w - 2):
            for r in range(top - 2, top):
                put(x, r, "wall", tone)
        top -= 2
    if style == "spire":
        mid = left + w // 2
        for r in range(top - 3, top):
            put(mid, r, "spire", tone)
    if style == "antenna":
        mid = left + w // 2
        for r in range(top - 2, top):
            put(mid, r, "spire", tone)
        put(mid, top - 3, "beacon", 0, True)


c = 0
while c < COLS:
    w = rnd.randint(5, 11)
    near_mid = 1 - min(1, abs(c + w / 2 - CENTRE) / (COLS / 2))
    tall = 4 + int(near_mid * 6) + rnd.randint(0, 3)
    style = rnd.choice(["flat", "flat", "setback", "antenna", "spire"])
    if rnd.random() < 0.82:
        tower(c, w, min(tall, 11), style)
    c += w + rnd.randint(1, 3)

# a few landmarks close to the middle, where every screen sees them
tower(CENTRE - 9, 7, 11, "spire")
tower(CENTRE + 3, 9, 10, "setback")
tower(CENTRE + 40, 6, 9, "antenna")
tower(CENTRE - 52, 8, 9, "antenna")

# ---- sun by day, moon by night: one disc ---------------------------------
# A big disc so it reads as round in text. By night only a crescent is lit and
# the rest of the disc is the moon's faint dark side; by day it is a whole sun.
# Towers under it are cut down so nothing overlaps it.
radius, sun_r = 3.0, 8.5
span = int(radius * CELL_H / CELL_W) + 2
sun_c = CENTRE + 22    # close enough to the middle that phones show it whole
shadow_dx = 2.2          # the dark disc's offset (in rows) that leaves a crescent

for x in range(sun_c - span - 5, sun_c + span + 6):
    for r in range(0, int(sun_r + radius) + 2):
        put(x, r, "sky")

for r in range(ROWS):
    for x in range(COLS):
        dx, dy = (x - sun_c) * CELL_W / CELL_H, r - sun_r
        d = (dx * dx + dy * dy) ** 0.5
        if d <= radius + 0.35:
            lit_part = ((dx + shadow_dx) ** 2 + dy * dy) ** 0.5 > radius * 0.95
            put(x, r, "disc", min(1, d / radius), lit_part)
        elif d <= radius + 1.6:
            put(x, r, "halo", (d - radius) / 1.6)

# ---- water: a broken, wavering reflection ---------------------------------
for r in range(GROUND, WATER_END):
    depth = (r - GROUND) / (WATER_END - GROUND)
    src = GROUND - 1 - (r - GROUND)
    for x in range(COLS):
        if r == GROUND:
            put(x, r, "shore")
            continue
        sway = int(round(rnd.gauss(0, 0.6 + depth * 1.5)))
        k = kind[src][(x + sway) % COLS] if src >= 0 else "sky"
        keep = rnd.random() > 0.25 + depth * 0.6
        if k in ("wall", "window", "spire", "far") and keep:
            put(x, r, "ripple", depth, lit[src][(x + sway) % COLS] and k == "window")
        elif k == "disc" and keep:
            put(x, r, "glint", depth)
        else:
            put(x, r, "water", depth)

for r in range(WATER_END, ROWS):
    for x in range(COLS):
        put(x, r, "blank")

# ---- glyphs ---------------------------------------------------------------
GLYPH = {
    "sky": lambda s, r: "." if rnd.random() < 0.85 else ":",
    "far": lambda s, r: "+" if s < 0.15 else "*",
    "wall": lambda s, r: "%" if s < 0.5 else "#",
    "window": lambda s, r: "o",
    "spire": lambda s, r: ":",
    "beacon": lambda s, r: "*",
    "disc": lambda s, r: "@" if s < 0.7 else ("%" if s < 0.95 else "o"),
    "halo": lambda s, r: ":" if s < 0.5 else ".",
    "shore": lambda s, r: "x",
    "ripple": lambda s, r: "+" if rnd.random() < 0.6 else ":",
    "glint": lambda s, r: "o",
    "water": lambda s, r: "." if rnd.random() < 0.9 else ":",
    "blank": lambda s, r: ".",
}


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def h(x):
    return tuple(int(x[i:i + 2], 16) for i in (1, 3, 5))


LIGHT = {
    "sky": lambda s, r, on: mix(h("#bcd3ec"), h("#e7eef6"), r / GROUND),
    "far": lambda s, r, on: mix(h("#c3cedb"), h("#b5c2d2"), s),
    "wall": lambda s, r, on: mix(h("#9aabc0"), h("#8799b0"), s),
    "window": lambda s, r, on: mix(h("#c9d6e4"), h("#bccbdc"), s),
    "spire": lambda s, r, on: h("#8fa1b8"),
    "beacon": lambda s, r, on: h("#e08a7a"),
    "disc": lambda s, r, on: mix(h("#f2b25c"), h("#f5c98a"), s),
    "halo": lambda s, r, on: mix(h("#f6d9ae"), h("#dfe8f2"), s),
    "shore": lambda s, r, on: h("#b7c4d4"),
    "ripple": lambda s, r, on: mix(h("#bccadb"), h("#e6edf5"), s),
    "glint": lambda s, r, on: mix(h("#f3d3a0"), h("#f8ead2"), s),
    "water": lambda s, r, on: mix(h("#c8d8ea"), h("#f2f6fa"), s),
    "blank": lambda s, r, on: h("#ffffff"),
}

DARK = {
    "sky": lambda s, r, on: mix(h("#26304f"), h("#3a3456"), r / GROUND),
    "far": lambda s, r, on: mix(h("#2c3350"), h("#343b5a"), s),
    "wall": lambda s, r, on: mix(h("#3c4766"), h("#4a5576"), s),
    "window": lambda s, r, on: mix(h("#ffc865"), h("#ffe2a0"), s) if on else h("#2a3150"),
    "spire": lambda s, r, on: h("#56618a"),
    "beacon": lambda s, r, on: h("#ff6b5e"),
    "disc": lambda s, r, on: mix(h("#fbf5e2"), h("#e9e1c8"), s) if on else h("#262c48"),
    "halo": lambda s, r, on: mix(h("#4c5272"), h("#2a3150"), s),
    "shore": lambda s, r, on: h("#3a4364"),
    "ripple": lambda s, r, on: mix(h("#e8b45c"), h("#6a5a3c"), s) if on else mix(h("#323a5a"), h("#20253a"), s),
    "glint": lambda s, r, on: mix(h("#d8d4c6"), h("#4a4a50"), s),
    "water": lambda s, r, on: mix(h("#222a44"), h("#181a22"), s),
    "blank": lambda s, r, on: h("#161616"),
}

text = []
light = Image.new("RGBA", (COLS, ROWS))
dark = Image.new("RGBA", (COLS, ROWS))
for r in range(ROWS):
    line = []
    for x in range(COLS):
        k, s, on = kind[r][x], shade[r][x], lit[r][x]
        g = GLYPH[k](s, r)
        assert g in RAMP
        line.append(g)
        light.putpixel((x, r), LIGHT[k](s, r, on) + (255,))
        dark.putpixel((x, r), DARK[k](s, r, on) + (255,))
    text.append("".join(line))

(HERE / "skyline.txt").write_text("\n".join(text) + "\n")
light.save(HERE / "skyline-light.webp", lossless=True)
dark.save(HERE / "skyline-dark.webp", lossless=True)

# ---- clouds: reuse ascii-sky's layers, but only above the rooftops ---------
# Layers are at half scale (1 px = 2 sky px); G is cover, R is shade.
for name in ("near", "far"):
    layer = Image.open(HERE / f"clouds-{name}.webp").convert("RGBA")
    px = layer.load()
    full, gone = 70 / 2, 120 / 2    # sky px: clouds fade out between 70 and 120
    for y in range(layer.height):
        keep = 1 if y <= full else max(0, 1 - (y - full) / (gone - full))
        for x in range(layer.width):
            rr, gg, bb, aa = px[x, y]
            px[x, y] = (rr, round(gg * keep), bb, aa)
    layer.save(HERE / f"city-{name}.webp", lossless=True)

print("\n".join(text[:GROUND + 6]))
