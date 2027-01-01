#!/usr/bin/env python3
# Génère le logo titre « TYPE TO FIGHT » dans le style des autres jeux dupot
# (Save the Sheep, Beat And Match To Pass) : grosses lettres pixel art aux coins
# biseautés, ombrage en bas des traits, contour bleu nuit et ombre portée.
#
# Usage : python3 tools/generate_title.py [fichier_de_sortie]
# Dépendance : Pillow (paquet python3-pil)
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "src", "UI", "Screens", "title.png")

OUTLINE = (10, 14, 42, 255)
SHADOW = (0, 33, 56, 255)
GAP = 1  # espace entre lettres, en cases

GLYPHS = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "Y": ["#...#", "#...#", "#####", "..#..", "..#.."],
    "P": ["#####", "#...#", "#####", "#....", "#...."],
    "E": ["#####", "#....", "####.", "#....", "#####"],
    "O": ["#####", "#...#", "#...#", "#...#", "#####"],
    "F": ["#####", "#....", "####.", "#....", "#...."],
    "I": ["#", "#", "#", "#", "#"],
    "G": ["#####", "#....", "#..##", "#...#", "#####"],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#"],
}

# (mot, taille d'une case en pixels, couleur, couleur de l'ombrage bas)
WORDS = [
    ("TYPE", 6, (255, 214, 92, 255), (200, 124, 24, 255)),
    ("TO", 4, (146, 152, 250, 255), (72, 76, 180, 255)),
    ("FIGHT", 6, (255, 255, 255, 255), (150, 158, 196, 255)),
]
WORD_SPACE = 12


def word_mask(word, k):
    cols = sum(len(GLYPHS[c][0]) for c in word) + GAP * (len(word) - 1)
    w, h = cols * k, 5 * k
    mask = [[False] * w for _ in range(h)]
    x0 = 0
    for c in word:
        g = GLYPHS[c]
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "#":
                    for y in range(j * k, (j + 1) * k):
                        for x in range((x0 + i) * k, (x0 + i + 1) * k):
                            mask[y][x] = True
        x0 += len(g[0]) + GAP
    return mask, w, h


def chamfer(mask, w, h, steps):
    # biseaute les coins saillants : retire les pixels dont deux voisins
    # orthogonaux consécutifs sont vides
    for _ in range(steps):
        rm = []
        for y in range(h):
            for x in range(w):
                if not mask[y][x]:
                    continue
                def on(xx, yy):
                    return 0 <= xx < w and 0 <= yy < h and mask[yy][xx]
                u, d, l, r = on(x, y - 1), on(x, y + 1), on(x - 1, y), on(x + 1, y)
                if (not u and not l) or (not u and not r) or (not d and not l) or (not d and not r):
                    rm.append((x, y))
        for x, y in rm:
            mask[y][x] = False


def render_word(word, k, fill, shade):
    mask, w, h = word_mask(word, k)
    chamfer(mask, w, h, max(1, k // 3))
    shade_h = max(1, k // 3)
    pad = 1
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                below = all(y + s < h and mask[y + s][x] for s in range(1, shade_h + 1))
                px[x + pad, y + pad] = fill if below else shade
    # contour d'un pixel
    for y in range(h + 2 * pad):
        for x in range(w + 2 * pad):
            if px[x, y][3]:
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                xx, yy = x + dx - pad, y + dy - pad
                if 0 <= xx < w and 0 <= yy < h and mask[yy][xx]:
                    px[x, y] = OUTLINE
                    break
    return img


def with_shadow(img, offset):
    out_img = Image.new("RGBA", (img.width + offset, img.height + offset), (0, 0, 0, 0))
    sil = Image.new("RGBA", img.size, SHADOW)
    out_img.paste(sil, (offset, offset), img.getchannel("A"))
    out_img.alpha_composite(img, (0, 0))
    return out_img


words = [with_shadow(render_word(w, k, f, s), max(2, k // 2)) for w, k, f, s in WORDS]
W = sum(i.width for i in words) + WORD_SPACE * (len(words) - 1)
H = max(i.height for i in words)
title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
x = 0
for img in words:
    title.alpha_composite(img, (x, (H - img.height) // 2))
    x += img.width + WORD_SPACE
title.save(out)
print("Logo généré :", out, title.size)
