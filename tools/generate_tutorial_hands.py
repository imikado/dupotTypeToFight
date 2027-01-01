#!/usr/bin/env python3
# Génère les mains en pixel art du tutoriel (vue de dessus, doigts vers le haut) :
# src/UI/Hands/hand-left.png et hand-right.png (miroir).
# Les doigts sont espacés de 20 px : affichées en x2 dans le tutoriel, ils tombent
# pile sur des touches espacées de 40 px.
# Le pouce part du bas de la paume, près du poignet, et remonte vers la barre
# d'espace (deux phalanges en capsules). Une manchette termine le poignet.
#
# Repères utilisés par src/UI/tutorial.gd (main gauche, avant agrandissement) :
#   centres des doigts (auriculaire -> index) : x = 9.5, 29.5, 49.5, 69.5
#   bout de l'index : y = 4
#
# Usage : python3 tools/generate_tutorial_hands.py
# Dépendance : Pillow (paquet python3-pil)
import math
import os
from PIL import Image, ImageDraw, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "src", "UI", "Hands")

W, H = 100, 67
CENTERS = [9.5, 29.5, 49.5, 69.5]   # auriculaire, annulaire, majeur, index
TIPS = [5, 2, 1, 4]
RADII = [5, 6, 6, 6]                # demi-largeur des doigts

# paume : haut en arc léger, flancs qui se resserrent vers le poignet
PALM = [
    (4, 33), (9, 31), (20, 29), (40, 27), (60, 29), (75, 31),
    (76, 42), (70, 54), (61, 61), (17, 61), (13, 57), (8, 50), (4, 42), (3, 36),
]
# creux entre les doigts : (x, y, rayon)
VALLEYS = [(19.5, 28, 4.2), (39.5, 26.5, 4.2), (59.5, 27.5, 4.2)]
# pouce : base, articulation, bout (x, y, rayon)
THUMB = [(60, 55, 9), (78, 51, 6.5), (90, 45, 5.2)]
# peau entre le pouce et l'index : courbe creuse (début, contrôle, fin)
WEB = [(74.5, 33), (73.5, 46), (83, 43.5)]

CUFF_TOP = 60
CUFF = [(16, CUFF_TOP), (62, CUFF_TOP), (63, H - 1), (15, H - 1)]

OUTLINE = (60, 35, 25, 255)
SKIN = (250, 205, 160, 255)
SHADE = (222, 162, 122, 255)
NAIL = (255, 238, 225, 255)
CREASE = (214, 152, 112, 255)
CUFF_FILL = (42, 44, 102, 255)
CUFF_EDGE = (87, 99, 186, 255)


def disc(mask, cx, cy, r, value=True):
    for y in range(H):
        for x in range(W):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                mask[y][x] = value


def capsule(mask, start, end):
    # disques successifs, rayon interpolé
    steps = 60
    for i in range(steps + 1):
        t = i / steps
        disc(mask, *(a + (b - a) * t for a, b in zip(start, end)))


def polygon(mask, points):
    layer = Image.new("1", (W, H), 0)
    ImageDraw.Draw(layer).polygon(points, fill=1)
    pixels = layer.load()
    for y in range(H):
        for x in range(W):
            if pixels[x, y]:
                mask[y][x] = True


def empty():
    return [[False] * W for _ in range(H)]


mask = empty()
polygon(mask, PALM)
for x, y, r in VALLEYS:
    disc(mask, x, y, r, False)
for cx, tip, r in zip(CENTERS, TIPS, RADII):
    capsule(mask, (cx, tip + r - 0.5, r), (cx, 35, r))
(x0, y0), (x1, y1), (x2, y2) = WEB
curve = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2,
          (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2)
         for t in (i / 20 for i in range(21))]
polygon(mask, curve + [(78, 51), (60, 55), (68, 36)])
capsule(mask, THUMB[0], THUMB[1])
capsule(mask, THUMB[1], THUMB[2])

img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
px = img.load()


def inside(m, x, y):
    return 0 <= x < W and 0 <= y < H and m[y][x]


def paint(m, fill_color, edge_color):
    for y in range(H):
        for x in range(W):
            if not m[y][x]:
                continue
            edge = not all(inside(m, x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            px[x, y] = edge_color if edge else fill_color


def on_skin(x, y, color):
    if 0 <= x < W and 0 <= y < H and px[x, y] in (SKIN, SHADE):
        px[x, y] = color


paint(mask, SKIN, OUTLINE)

# ombre fine qui suit les bords droits et les bords du bas
for y in range(H):
    for x in range(W):
        if px[x, y] == SKIN and not (inside(mask, x + 3, y) and inside(mask, x, y + 3)):
            px[x, y] = SHADE

# ongles, plis des doigts et jointures
for cx, tip in zip(CENTERS, TIPS):
    left = int(cx - 2.5)
    for y in range(tip + 2, tip + 7):
        for x in range(left, left + 6):
            corner = y in (tip + 2, tip + 6) and x in (left, left + 5)
            if not corner:
                on_skin(x, y, NAIL)
    for x in range(left, left + 6):
        on_skin(x, tip + 15, CREASE)
    for x in range(left + 1, left + 5):
        on_skin(x, 34 if x in (left + 1, left + 4) else 33, CREASE)

# ongle du pouce, orienté selon la dernière phalange
(jx, jy, _), (tx, ty, _) = THUMB[1], THUMB[2]
length = math.hypot(tx - jx, ty - jy)
ux, uy = (tx - jx) / length, (ty - jy) / length
for y in range(H):
    for x in range(W):
        along = (x - tx) * ux + (y - ty) * uy
        across = -(x - tx) * uy + (y - ty) * ux
        if ((along + 0.3) / 3.6) ** 2 + ((across + 0.5) / 2.3) ** 2 <= 1:
            on_skin(x, y, NAIL)
# pli court à l'articulation, en travers du pouce
for i in range(-3, 3):
    on_skin(round(jx - i * uy), round(jy + i * ux), CREASE)
# pli à la base du pouce (éminence)
for x, y in [(62, 45), (61, 46), (60, 47), (59, 48), (59, 49), (58, 50), (58, 51), (58, 52)]:
    on_skin(x, y, CREASE)

# manchette, un peu plus large que le poignet, avec liseré clair
cuff = empty()
polygon(cuff, CUFF)
paint(cuff, CUFF_FILL, CUFF_EDGE)
for x in range(W):
    if cuff[CUFF_TOP + 1][x]:
        px[x, CUFF_TOP + 1] = CUFF_EDGE

os.makedirs(OUT_DIR, exist_ok=True)
img.save(os.path.join(OUT_DIR, "hand-left.png"))
ImageOps.mirror(img).save(os.path.join(OUT_DIR, "hand-right.png"))
print("Mains du tutoriel générées dans", OUT_DIR)
