#!/usr/bin/env python3
# Génère le décor en pixel art des niveaux (src/Levels/Shared) : le ciel de
# nuit, le sol, les arbres proches, la rangée d'arbres du milieu, la forêt
# lointaine, les buissons et le premier plan.
#
# Usage : python3 tools/generate_scenery.py [noms...]   (écrit les images)
#         python3 tools/generate_scenery.py --check [noms...]   (vérifie sans écrire)
# Dépendance : Pillow (paquet python3-pil)
#
# Toutes les images se répètent horizontalement : on dessine en x modulo la
# largeur. Chaque image a son propre générateur aléatoire, à graine fixe.
import math
import os
import random
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "src", "Levels", "Shared")
MAX_COLORS = 16


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


# ciel de nuit, du haut vers l'horizon (le premier ton est celui de SkyColor)
SKY = [rgb(c) for c in ("#00324a", "#053a52", "#0b435a", "#124d62", "#1a586a")]
STAR = [rgb(c) for c in ("#5f8a9c", "#a9c6cf")]
MOON = [rgb(c) for c in ("#bdb994", "#e6e2c0")]
CLOUD = [rgb(c) for c in ("#1d5468", "#2a6377")]
# sol en grands aplats : taches, fond, touffes
GRASS = [rgb(c) for c in ("#0f4720", "#165a28", "#23702f")]
SHADE, BASE, BODY = range(3)
# arbres proches : trois tons de feuillage en aplats, puis tronc en deux tons
LEAVES = [rgb(c) for c in ("#0a3320", "#12492a", "#1d6234")]
DARK, MID, LIT = range(3)
BARK = [rgb(c) for c in ("#2a1610", "#47271a")]
# arbres du milieu : entre la forêt lointaine et les arbres proches
MID_LEAVES = [rgb(c) for c in ("#0b2f33", "#10403d", "#165047")]
MID_BARK = [rgb("#0a2428")] * 2
# forêt lointaine, dans la brume bleutée : rang proche puis rang du fond
MIST = [rgb(c) for c in ("#0b3140", "#0f3d49")]
# buissons : mêmes aplats que les arbres, en plus chaud, et baies
BUSH = [rgb(c) for c in ("#1c3a16", "#2b521f", "#3f6b2a")]
BERRY = rgb("#b5443c")
# premier plan, presque en silhouette : masse puis liseré du haut
FRONT = [rgb(c) for c in ("#050d0b", "#10221a")]


class Canvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        self.pixels = self.image.load()

    def put(self, x, y, color):
        if 0 <= y < self.height:
            self.pixels[x % self.width, y] = color


def ellipse(cx, cy, rx, ry):
    return {(x, y) for y in range(cy - ry, cy + ry + 1) for x in range(cx - rx, cx + rx + 1)
            if ((x - cx) / (rx + 0.5)) ** 2 + ((y - cy) / (ry + 0.5)) ** 2 <= 1}


def make_sky():
    rng = random.Random(1108)
    width, height = 620, 150
    canvas = Canvas(width, height)
    # bandes nettes à bord ondulé : (rangée, nombre d'ondulations, phase)
    edges = ((26, 3, 0.0), (48, 4, 2.0), (68, 3, 4.0), (86, 5, 1.0))
    for x in range(width):
        lines = [row + round(2.5 * math.sin(2 * math.pi * n * x / width + phase))
                 for row, n, phase in edges]
        for y in range(height):
            canvas.put(x, y, SKY[sum(y >= line for line in lines)])

    # étoiles : une par colonne d'une grille lâche, hauteurs brassées
    stars = []
    for i in range(27):
        x = i * width // 27 + rng.randrange(18)
        y = 4 + (i * 11 % 27) * 3 + rng.randrange(3)
        stars.append((x, y, STAR[i % 4 == 0]))
    for x, y, color in stars:
        # pas d'étoile collée à la lune
        if (x - 38) ** 2 + (y - 60) ** 2 > 16 ** 2:
            canvas.put(x, y, color)
    for x, y in ((74, 22), (262, 36), (489, 15)):
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            canvas.put(x + dx, y + dy, STAR[0])
        canvas.put(x, y, STAR[1])

    # lune : ombre en croissant en bas à droite, trois cratères
    moon = disk(38, 60, 10)
    for x, y in moon:
        canvas.put(x, y, MOON[(x + 3, y + 2) in moon])
    for x, y in disk(34, 57, 2) | disk(40, 62, 2) | disk(35, 65, 1):
        canvas.put(x, y, MOON[0])

    # nuages ronds à base plate, dessus éclairé : (x, base, rayon)
    for x, base, r in ((178, 74, 8), (330, 90, 7), (455, 66, 9), (590, 84, 7)):
        cloud = bush([(0, r // 2, r), (-r - 2, 1, r * 2 // 3), (r + 3, 2, r * 3 // 4),
                      (-2 * r - 1, 0, r // 3), (2 * r + 3, 0, r // 3)], x, base)
        for px, py in cloud:
            canvas.put(px, py, CLOUD[(px - 1, py - 3) not in cloud])
    return canvas.image


def make_grass():
    rng = random.Random(1101)
    width, height = 576, 120
    # rangée de l'écran y = 165, sous laquelle le dessin du sol commence
    start = 15
    canvas = Canvas(width, height)
    level = [[BASE] * width for _ in range(height)]

    # larges taches rondes : (x, y, demi-largeur, demi-hauteur)
    for cx, cy, rx, ry in ((118, 58, 52, 9), (300, 76, 58, 10),
                           (452, 57, 44, 8), (20, 90, 48, 9)):
        # un second lobe décalé évite l'ellipse parfaite
        for x, y in ellipse(cx, cy, rx, ry) | ellipse(cx + rx * 2 // 3, cy + ry // 2,
                                                      rx * 3 // 5, ry * 2 // 3):
            if 0 <= y + start < height:
                level[y + start][x % width] = SHADE

    # petites touffes de trois brins, surtout sous la zone des personnages
    for x, y in ((92, 12), (318, 27), (462, 9), (64, 44), (182, 47), (262, 55), (356, 42),
                 (540, 50), (30, 68), (206, 72), (396, 67), (504, 74), (150, 79), (566, 30),
                 (330, 58)):
        x += rng.randint(-3, 3)
        y += start
        for dx, tall in ((-2, 2), (0, 4), (2, 3)):
            for k in range(tall):
                # les brins de côté penchent vers l'extérieur
                level[y - k][(x + dx + (dx // 2 if k == tall - 1 else 0)) % width] = BODY
        for dx in range(-2, 3):
            level[y + 1][(x + dx) % width] = BODY

    for y in range(height):
        for x in range(width):
            canvas.put(x, y, GRASS[level[y][x]])

    # bord supérieur : une touffe tous les 8 px, de 2 ou 3 rangées
    for x in range(width):
        for y in range(3):
            canvas.pixels[x, y] = (0, 0, 0, 0)
    for x in range(0, width, 8):
        peak = rng.choice((2, 3))
        for dx, tall in enumerate((0, 1, 2, 3, 2, 1, 0, 0)):
            for k in range(min(tall, peak)):
                canvas.put(x + dx, 2 - k, GRASS[BASE])
    return canvas.image


def disk(cx, cy, r):
    return {(x, y) for y in range(cy - r, cy + r + 1) for x in range(cx - r, cx + r + 1)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r // 2}


def crown(canvas, mask, light, palette=LEAVES, shade=(3, 5), body=None):
    """Aplats : ombre en bas à droite, une seule zone claire en haut à gauche.
    body : forme qui sert au test d'ombre, à la place de mask."""
    body = mask if body is None else body
    for x, y in mask:
        if (x + shade[0], y + shade[1]) not in body:
            value = DARK
        elif (x, y) in light and (x - 2, y - 2) in mask:
            value = LIT
        else:
            value = MID
        canvas.put(x, y, palette[value])


def trunk(canvas, x, top, bottom, width, bark=BARK):
    """Tronc droit, clair à gauche."""
    for y in range(top, bottom + 1):
        for k in range(width):
            canvas.put(x - width // 2 + k, y, bark[1] if k < (width + 1) // 2 else bark[0])


def broadleaf(canvas, rng, x, base, balls, trunk_width, leaves=LEAVES, bark=BARK, lit=True):
    """balls : (décalage x, hauteur du centre au-dessus du pied, rayon)."""
    trunk(canvas, x, base - min(h for _, h, _ in balls), base, trunk_width, bark)
    mask = set()
    for dx, h, r in balls:
        ball = disk(x + dx, base - h, r)
        mask |= ball
        # quelques petites bosses pour un bord à peine irrégulier
        for _ in range(4):
            px, py = rng.choice(sorted((px, py) for px, py in ball
                                       if (px - x - dx) ** 2 + (py - base + h) ** 2
                                       > (r - 1) ** 2))
            mask |= disk(px, py, 2)
    mask = {(px, py) for px, py in mask if py >= 0}
    dx, h, r = max(balls, key=lambda ball: ball[1] + ball[2])
    light = disk(x + dx - r // 3, base - h - r // 3, r * 3 // 5) if lit else set()
    crown(canvas, mask, light, leaves)


def fir(canvas, x, base, height, width, trunk_width, leaves=LEAVES, bark=BARK, lit=True):
    """Sapin à trois étages."""
    top = base - height + 1
    bottom = base - 9
    step = (bottom - top) // 4
    trunk(canvas, x, bottom, base, trunk_width, bark)
    mask = set()
    for i in range(3):
        y0 = top + i * step
        y1 = bottom if i == 2 else y0 + 2 * step
        half = width // 2 * (i + 3) // 5
        for y in range(y0, y1 + 1):
            w = half * (y - y0) // (y1 - y0)
            mask |= {(x + dx, y) for dx in range(-w, w + 1)}
    for px, py in mask:
        value = DARK if px > x + 1 else MID
        if lit and px < x - 1 and py < top + 2 * step and (px - 2, py - 2) in mask:
            value = LIT
        canvas.put(px, py, leaves[value])


def make_trees():
    rng = random.Random(1103)
    width, height = 620, 63
    canvas = Canvas(width, height)
    base = height - 1
    large = [(0, 40, 17), (-12, 30, 11), (13, 31, 12)]
    medium = [(0, 34, 14), (9, 26, 10)]
    tall = [(0, 44, 12), (0, 30, 13)]
    round_ = [(0, 27, 13)]
    # deux ou trois arbres serrés par groupe, avec des arbres isolés entre eux
    broad = ((large, 24, 5), (round_, 77, 3), (tall, 150, 4), (medium, 222, 4),
             (round_, 318, 3), (large, 372, 5), (medium, 452, 4), (tall, 512, 4),
             (round_, 565, 3), (medium, 591, 4))
    for balls, x, trunk_width in broad:
        broadleaf(canvas, rng, x, base, balls, trunk_width)
    for x, tall_, w in ((57, 52, 30), (249, 60, 32), (427, 44, 28)):
        fir(canvas, x, base, tall_, w, 4)
    # petites herbes au pied
    x = rng.randrange(5)
    while x < width:
        for dx in range(rng.randint(2, 5)):
            canvas.put(x + dx, base, LEAVES[MID])
            if rng.random() < 0.4:
                canvas.put(x + dx, base - 1, LEAVES[MID])
        x += rng.randint(5, 13)
    return canvas.image


def make_mid_trees():
    rng = random.Random(1107)
    width, height = 640, 64
    canvas = Canvas(width, height)
    base = height - 1
    # 23 arbres ; les grands écarts font les trouées
    steps = (24, 22, 30, 21, 25, 46, 23, 20, 28, 24, 22, 44,
             21, 27, 23, 20, 48, 25, 22, 29, 21, 26, 49)
    x = 8
    for i, step in enumerate(steps):
        lit = i % 4 == 1
        if i % 3 == 2:
            fir(canvas, x, base, rng.randint(36, 50), rng.randrange(20, 27, 2), 3,
                MID_LEAVES, MID_BARK, lit)
        else:
            r = rng.randint(9, 12)
            top = rng.randint(28, 48)
            balls = [(0, top - r, r), (rng.choice((-7, 7)), max(r, top - r - 9), r - 2)]
            broadleaf(canvas, rng, x, base, balls, 3, MID_LEAVES, MID_BARK, lit)
        x += step
    # pied opaque pour joindre l'herbe
    for x in range(width):
        for y in range(height - 3, height):
            canvas.put(x, y, MID_LEAVES[DARK])
    return canvas.image


def make_far_trees():
    rng = random.Random(1104)
    width, height = 465, 64
    canvas = Canvas(width, height)
    # deux rangs de boules en aplat : le fond plus haut et plus clair
    for low, high, color, floor in ((6, 18, MIST[1], 30), (24, 32, MIST[0], 44)):
        x = rng.randrange(12)
        end = x + width - 12
        while x < end:
            r = rng.randint(12, 15)
            top = rng.randint(low, high)
            for px, py in disk(x, top + r, r):
                canvas.put(px, py, color)
            for px in range(x - r, x + r + 1):
                for py in range(top + r, height):
                    canvas.put(px, py, color)
            x += rng.randint(19, 24)
        for x in range(width):
            for y in range(floor, height):
                canvas.put(x, y, color)
    return canvas.image


def lumps(balls, x, base):
    """Boules entières ; balls : (décalage x, hauteur du centre, rayon)."""
    mask = set()
    for dx, h, r in balls:
        mask |= disk(x + dx, base - h, r)
    return mask


def bush(balls, x, base):
    """Boules posées au sol, coupées au pied."""
    return {(px, py) for px, py in lumps(balls, x, base) if py <= base}


def ragged_foot(canvas, rng, mask, base):
    """Pied d'un buisson : coins arrondis, encoches et brins d'herbe devant."""
    empty = (0, 0, 0, 0)
    # coins du bas : 2 px retirés sur la dernière rangée, 1 px au-dessus
    for y, cut in ((base, 2), (base - 1, 1)):
        row = [px for px, py in mask if py == y]
        for k in range(cut):
            canvas.put(min(row) + k, y, empty)
            canvas.put(max(row) - k, y, empty)
    foot = [px for px, py in mask if py == base]
    left, right = min(foot), max(foot)
    # encoches en forme de brins : la pointe n'a qu'un pixel de large
    x = left + rng.randint(3, 5)
    while x < right - 2:
        width = rng.randint(1, 2)
        tall = rng.randint(1, 3)
        for k in range(tall):
            for dx in range(1 if k == tall - 1 and k else width):
                canvas.put(x + dx, base - k, empty)
        gap = rng.randint(3, 7)
        # une touffe sur deux s'arrête 1 px plus haut : pas de ligne de base
        if rng.random() < 0.5:
            for px in range(x + width, min(x + gap, right - 1)):
                canvas.put(px, base, empty)
        x += gap
    # quelques brins devant, chacun dans sa part du pied
    count = rng.randint(1, 3)
    part = (right - left) // count
    for i in range(count):
        x = left + i * part + rng.randrange(part)
        tall = rng.randint(2, 3)
        for k in range(tall):
            canvas.put(x, base - k, GRASS[BODY])
        canvas.put(x + rng.choice((-1, 1)), base, GRASS[BODY])


def make_brushes():
    rng = random.Random(1105)
    width, height = 620, 18
    canvas = Canvas(width, height)
    base = height - 1
    wide = [(0, 7, 10), (-12, 3, 8), (13, 4, 9)]
    pair = [(-5, 6, 9), (7, 3, 8)]
    small = [(0, 3, 7)]
    long_ = [(-14, 2, 7), (-3, 5, 9), (9, 3, 8), (18, 1, 6)]
    low = [(-5, 1, 6), (5, 2, 7)]
    bushes = ((wide, 24), (small, 80), (pair, 131), (low, 199), (long_, 256),
              (small, 318), (wide, 372), (low, 434), (pair, 481), (long_, 547), (small, 600))
    for balls, x in bushes:
        dx, h, r = max(balls, key=lambda ball: ball[1] + ball[2])
        mask = bush(balls, x, base)
        # pas de zone claire dans les 3 rangées du bas
        light = {(px, py) for px, py in disk(x + dx - r // 3, base - h - r // 3, r * 3 // 5)
                 if py < base - 2}
        # ombre calculée sur les boules entières : pas de bande le long du sol
        crown(canvas, mask, light, BUSH, (2, 2), lumps(balls, x, base))
        ragged_foot(canvas, rng, mask, base)
    # baies sur deux buissons seulement
    for x, y in ((125, 8), (133, 11), (140, 9), (128, 13), (366, 7), (376, 10), (385, 9), (370, 12)):
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            canvas.put(x + dx, y + dy, BERRY)
    return canvas.image


def make_foreground():
    rng = random.Random(1106)
    width, height = 1240, 36
    canvas = Canvas(width, height)
    base = height - 1
    big = [(0, 10, 13), (-18, 3, 12), (19, 4, 12)]
    pair = [(-8, 7, 12), (11, 3, 11)]
    single = [(0, 5, 11)]
    mask = set()
    for balls, x in ((big, 30), (single, 190), (pair, 330), (big, 505), (single, 660),
                     (pair, 790), (big, 960), (single, 1090), (pair, 1180)):
        mask |= bush(balls, x, base)
    # quelques brins d'herbe entre les buissons
    for x in (108, 252, 418, 590, 722, 872, 1036):
        for dx, tall, lean in ((-4, 11, -1), (0, 17, 0), (4, 13, 1), (8, 8, 1)):
            h = tall + rng.randint(-2, 2)
            for k in range(h):
                px = x + dx + (lean * 2 if k > h * 2 // 3 else lean if k > h // 3 else 0)
                mask |= {(px, base - k), (px + 1, base - k)} if k < h * 2 // 3 else {(px, base - k)}
    for x, y in mask:
        # liseré sur les bords tournés vers le haut et la gauche
        canvas.put(x, y, FRONT[(x - 1, y - 3) not in mask])
    return canvas.image


# nom de fichier : (fonction, taille attendue)
IMAGES = {
    "sky.png": (make_sky, (620, 150)),
    "background.png": (make_grass, (576, 120)),
    "background-trees-up.png": (make_trees, (620, 63)),
    "background-trees-mid.png": (make_mid_trees, (640, 64)),
    "background-trees-far.png": (make_far_trees, (465, 64)),
    "background-brushes-down.png": (make_brushes, (620, 18)),
    "background-foreground.png": (make_foreground, (1240, 36)),
}


def current_pixels(path):
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert("RGBA")
    return image.size, image.tobytes()


def check(name, image, size):
    problems = []
    if image.size != size:
        problems.append("taille %dx%d au lieu de %dx%d" % (image.size + size))
    if set(image.getchannel("A").tobytes()) - {0, 255}:
        problems.append("alpha autre que 0 ou 255")
    colors = [c for _, c in image.getcolors(size[0] * size[1] * 4) if c[3]]
    if len(colors) > MAX_COLORS:
        problems.append("%d couleurs" % len(colors))
    if current_pixels(os.path.join(OUT_DIR, name)) != (image.size, image.tobytes()):
        problems.append("fichier absent ou différent")
    width, height = image.size
    data = image.load()

    def diff(a, b):
        return sum(data[a, y] != data[b, y] for y in range(height))

    seam = diff(width - 1, 0)
    inner = max(diff(x, x + 1) for x in range(width - 1))
    if seam > inner:
        problems.append("raccord : %d pixels différents, maximum interne %d" % (seam, inner))
    return problems


def main(args):
    checking = "--check" in args
    names = [a for a in args if a != "--check"] or list(IMAGES)
    unknown = [n for n in names if n not in IMAGES]
    if unknown:
        sys.exit("image inconnue : %s (%s)" % (", ".join(unknown), ", ".join(IMAGES)))
    failed = False
    for name in names:
        make, size = IMAGES[name]
        image = make()
        path = os.path.join(OUT_DIR, name)
        if checking:
            problems = check(name, image, size)
            failed = failed or bool(problems)
            print("%s : %s" % (name, " ; ".join(problems) or "ok"))
        elif current_pixels(path) == (image.size, image.tobytes()):
            print("%s : inchangé" % name)
        else:
            image.save(path)
            print("%s : écrit" % name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
