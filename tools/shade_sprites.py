#!/usr/bin/env python3
# Donne du volume aux personnages : lit les planches d'origine de tools/sprites et
# écrit les planches ombrées dans src/Actors (même nom, même taille, même alpha).
# Les planches d'origine ne sont jamais modifiées : le script peut être relancé.
#
# Usage : python3 tools/shade_sprites.py [noms...]   (écrit les images)
#         python3 tools/shade_sprites.py --check [noms...]   (vérifie sans écrire)
# Dépendance : Pillow (paquet python3-pil)
#
# La lumière est celle de la lune, en haut à gauche de l'écran. Les ennemis sont
# retournés en jeu (flip_h) : dans leurs planches, elle vient d'en haut à droite.
import math
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_DIR = os.path.join(ROOT, "tools", "sprites")
ACTORS_DIR = os.path.join(ROOT, "src", "Actors")
FRAME = 64


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


# Une matière : sa couleur d'origine, l'unique ton d'ombre posé dessus, et le rayon
# du bombé en pixels. Tout le reste du dessin (traits, yeux, armes) reste intact.
def material(base, shadow, radius):
    return {"base": rgb(base), "shadow": rgb(shadow), "radius": radius}


WOLF = material("858585", "6c6c70", 5.0)
ANT = material("639bff", "4f79e0", 4.5)
BEETLE = material("7f00be", "66009c", 5.0)
SPIDER = material("8c7a00", "6e5f00", 11.0)

# en dessous de cet éclairage, le pixel est à l'ombre
SHADOW_LEVEL = 0.15
# une tache d'ombre plus petite est retirée : peu de taches, mais franches
SHADOW_MIN_SIZE = 5

# planche : (dossier, matière, côté de la lumière : -1 à gauche, 1 à droite)
GROUPS = {
    "player": ("Players/Player", WOLF, -1,
               "attacking-01 attacking-02 attacking-03 attacking-04 damaged gameover idle walking"),
    "ant": ("Enemies/Ant", ANT, 1, "attacking01 damaged died idle walking"),
    "beetle": ("Enemies/Beetle", BEETLE, 1, "attacking01 damaged died idle walking"),
    "spider": ("Enemies/Spider", SPIDER, 1, "attacking01 damaged died idle walking"),
}
IMAGES = {"%s-%s.png" % (actor, move): (folder, mat, side)
          for actor, (folder, mat, side, moves) in GROUPS.items()
          for move in moves.split()}

AROUND = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
CROSS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
# sourcils du loup : ils situent la tête
BROWS = {rgb("000000"), rgb("010107")}


# zones d'un seul tenant
def components(pixels):
    left = set(pixels)
    while left:
        todo = [left.pop()]
        part = set(todo)
        while todo:
            x, y = todo.pop()
            for dx, dy in AROUND:
                p = (x + dx, y + dy)
                if p in left:
                    left.remove(p)
                    part.add(p)
                    todo.append(p)
        yield part


# tête du loup (boule du crâne et museau), repérée par ses sourcils
def find_head(pixels):
    brows = max(components(p for p, c in pixels.items() if c in BROWS), key=len, default=set())
    if len(brows) < 8:
        return set()
    top = min(y for _, y in brows)
    middle = (min(x for x, _ in brows) + max(x for x, _ in brows)) // 2
    return {(x, y) for x, y in pixels
            if abs(x - middle) <= 11 and (y <= top + 6 or (y <= top + 9 and x >= middle - 2))}


# bouche les détails pris dans une matière (bandoulière, œil, patte en travers)
def fill(mask, opaque):
    mask = set(mask)
    for _ in range(2):
        mask |= {(x, y) for x, y in opaque - mask
                 if sum((x + dx, y + dy) in mask for dx, dy in AROUND) >= 5}
    return mask


# relief bombé d'une zone : distance au bord, arrondie puis lissée
def relief(mask, radius):
    if not mask:
        return {}
    border = {(x + dx, y + dy) for x, y in mask for dx, dy in CROSS} - mask
    height = {}
    for x, y in mask:
        d = min(math.hypot(x - a, y - b) for a, b in border) - 0.5
        d = min(d, radius)
        height[(x, y)] = math.sqrt(d * (2 * radius - d))
    for _ in range(2):
        height = {(x, y): (2 * h + sum(height.get((x + dx, y + dy), 0.0) for dx, dy in CROSS)) / 6
                  for (x, y), h in height.items()}
    return height


def is_shaded(height, p, side, low, high):
    x, y = p
    gx = (height.get((x + 1, y), 0.0) - height.get((x - 1, y), 0.0)) / 2
    gy = (height.get((x, y + 1), 0.0) - height.get((x, y - 1), 0.0)) / 2
    length = math.sqrt(gx * gx + gy * gy + 1.0)
    light = (side * 0.55, -0.65, 0.52)
    value = (-gx * light[0] - gy * light[1] + light[2]) / length
    # le dos et le dessus sont plus clairs que le ventre
    value += 0.22 * (0.5 - (y - low) / max(high - low, 1))
    return value < SHADOW_LEVEL


# lisse le bord de l'ombre, puis retire les petites taches
def clean(shaded, colored):
    for _ in range(2):
        shaded = {(x, y) for x, y in colored
                  if sum((x + dx, y + dy) in shaded for dx, dy in AROUND) + 2 * ((x, y) in shaded) >= 4
                  and ((x, y) in shaded or sum((x + dx, y + dy) in shaded for dx, dy in CROSS) >= 3)}
    return {p for part in components(shaded) if len(part) >= SHADOW_MIN_SIZE for p in part}


def shade_frame(frame, mat, side):
    data = frame.load()
    pixels = {(x, y): data[x, y][:3]
              for y in range(FRAME) for x in range(FRAME) if data[x, y][3] == 255}
    colored = {p for p, c in pixels.items() if c == mat["base"]}
    head = find_head(pixels) if mat is WOLF else set()
    solid = fill(colored, set(pixels))
    result = frame.copy()
    # la tête et le reste du corps sont deux volumes
    for zone in (solid & head, solid - head):
        if not zone:
            continue
        height = relief(zone, mat["radius"])
        low = min(y for _, y in zone)
        high = max(y for _, y in zone)
        shaded = {p for p in zone & colored if is_shaded(height, p, side, low, high)}
        for p in clean(shaded, zone & colored):
            result.putpixel(p, mat["shadow"] + (255,))
    return result


def make_sheet(name):
    _, mat, side = IMAGES[name]
    source = Image.open(os.path.join(SOURCE_DIR, name)).convert("RGBA")
    sheet = source.copy()
    for x in range(0, source.width, FRAME):
        sheet.paste(shade_frame(source.crop((x, 0, x + FRAME, FRAME)), mat, side), (x, 0))
    return sheet


def out_path(name):
    return os.path.join(ACTORS_DIR, IMAGES[name][0], name)


def current_pixels(path):
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert("RGBA")
    return image.size, image.tobytes()


def check(name, image):
    problems = []
    source = Image.open(os.path.join(SOURCE_DIR, name)).convert("RGBA")
    current = current_pixels(out_path(name))
    if current != (image.size, image.tobytes()):
        problems.append("fichier absent ou différent")
    if current and current[0] != source.size:
        problems.append("taille différente de la source")
    elif current and current[1][3::4] != source.getchannel("A").tobytes():
        problems.append("alpha différent de la source")
    return problems


def main(args):
    checking = "--check" in args
    names = [a for a in args if a != "--check"] or list(IMAGES)
    unknown = [n for n in names if n not in IMAGES]
    if unknown:
        sys.exit("image inconnue : %s (%s)" % (", ".join(unknown), ", ".join(IMAGES)))
    failed = False
    for name in names:
        image = make_sheet(name)
        if checking:
            problems = check(name, image)
            failed = failed or bool(problems)
            print("%s : %s" % (name, " ; ".join(problems) or "ok"))
        elif current_pixels(out_path(name)) == (image.size, image.tobytes()):
            print("%s : inchangé" % name)
        else:
            image.save(out_path(name))
            print("%s : écrit" % name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
