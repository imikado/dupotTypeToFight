#!/usr/bin/env python3
# Génère les traînées d'épée du joueur (src/Actors/Players/Player/player-slash-0N.png) :
# une planche par attaque, 5 images de 96x80 côte à côte.
#
# Usage : python3 tools/generate_slashes.py [noms...]   (écrit les images)
#         python3 tools/generate_slashes.py --check [noms...]   (vérifie sans écrire)
# Dépendance : Pillow (paquet python3-pil)
#
# Les trajets sont donnés dans les coordonnées d'une image 64x64 du joueur, dont le
# centre est celui de l'image de la traînée. Le dernier point est la tête de la
# traînée : là où finit l'épée dans la planche d'attaque.
import math
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "src", "Actors", "Players", "Player")
FRAME_SIZE = (96, 80)
# décalage d'une image 64x64 du joueur dans l'image de la traînée
OFFSET = ((FRAME_SIZE[0] - 64) // 2, (FRAME_SIZE[1] - 64) // 2)


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


# du plus clair au plus sombre : cœur, clair, bord, pointe de la queue
SHADES = [rgb(c) for c in ("#ffffff", "#cfe3ff", "#7fa8f0", "#4a63c0")]

# plus grande demi-épaisseur du croissant, en pixels
HALF_WIDTH = 4.6
# images 0 à 3 : début de ce qui reste de l'arc (0 : queue, 1 : tête) et épaisseur
STEPS = [(0.0, 1.0), (0.3, 0.78), (0.54, 0.56), (0.74, 0.38)]
# image 4 : pixels épars (position sur l'arc, écart au trajet)
SPARKS = [(0.70, -2), (0.77, 1), (0.83, -1), (0.89, 2), (0.94, 0), (0.99, -1)]


# courbe lisse (Catmull-Rom) passant par les points
def curve(points):
    ends = [points[0]] + points + [points[-1]]
    path = []
    for i in range(1, len(ends) - 2):
        p0, p1, p2, p3 = ends[i - 1:i + 3]
        for step in range(60):
            t = step / 60
            path.append(tuple(
                0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t
                       + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                       + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t * t * t)
                for a in (0, 1)))
    return path + [points[-1]]


# arc d'ellipse, angles en degrés (y vers le bas)
def ellipse(center, radius, start, end):
    angles = [math.radians(start + (end - start) * i / 240) for i in range(241)]
    return [(center[0] + radius[0] * math.cos(a), center[1] + radius[1] * math.sin(a))
            for a in angles]


PATHS = [
    # 1 : montant, du bas devant les pieds jusqu'en haut, au-dessus de la tête
    curve([(36, 62), (52, 57), (61, 44), (58, 29), (44, 22), (25, 26)]),
    # 2 : descendant, du haut devant vers le bas, derrière les pieds
    curve([(38, 22), (52, 29), (56, 43), (48, 56), (32, 62), (13, 63)]),
    # 3 : grand arc par-dessus la tête, de l'arrière vers l'avant bas
    curve([(3, 52), (8, 33), (24, 22), (43, 23), (57, 37), (63, 60)]),
    # 4 : ellipse aplatie au ras du sol, d'arrière en avant
    ellipse((36, 57), (28, 7), 275, 15),
]


# position (0 à 1) le long du trajet de chacun de ses points
def positions(path):
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    return [length / lengths[-1] for length in lengths]


def normal(path, i):
    a = path[max(i - 3, 0)]
    b = path[min(i + 3, len(path) - 1)]
    length = math.dist(a, b) or 1.0
    return (b[1] - a[1]) / length, (a[0] - b[0]) / length


# croissant : effilé vers la queue, en pointe courte à la tête ; le bord extérieur
# (convexe) est clair, le bord intérieur bleuit
def crescent(path, where, tail, scale):
    image = Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))
    # les trajets tournent tous dans le même sens, sauf l'ellipse : côté extérieur
    center = (32, 44)
    for y in range(FRAME_SIZE[1]):
        for x in range(FRAME_SIZE[0]):
            point = (x - OFFSET[0] + 0.5, y - OFFSET[1] + 0.5)
            i = min(range(len(path)), key=lambda k: math.dist(point, path[k]))
            u = where[i]
            if u < tail:
                continue
            v = (u - tail) / (1.0 - tail)
            width = HALF_WIDTH * scale * min(v ** 0.7, ((1.0 - v) / 0.16) ** 0.6, 1.0)
            distance = math.dist(point, path[i])
            if distance > width or width < 0.4:
                continue
            n = normal(path, i)
            if (path[i][0] - center[0]) * n[0] + (path[i][1] - center[1]) * n[1] < 0:
                n = (-n[0], -n[1])
            side = ((point[0] - path[i][0]) * n[0] + (point[1] - path[i][1]) * n[1]) / width
            shade = 1 if side > 0.65 else 0 if side > -0.05 else 1 if side > -0.55 else 2
            if v < 0.18:
                shade = 3
            elif v < 0.4:
                shade = min(shade + 1, 3)
            image.putpixel((x, y), SHADES[shade])
    return image


def sparks(path, where):
    image = Image.new("RGBA", FRAME_SIZE, (0, 0, 0, 0))
    for index, (u, gap) in enumerate(SPARKS):
        i = min(range(len(path)), key=lambda k: abs(where[k] - u))
        n = normal(path, i)
        x = int(path[i][0] + n[0] * gap) + OFFSET[0]
        y = int(path[i][1] + n[1] * gap) + OFFSET[1]
        image.putpixel((x, y), SHADES[1 + index % 2])
    return image


def make_sheet(path):
    where = positions(path)
    frames = [crescent(path, where, tail, scale) for tail, scale in STEPS]
    frames.append(sparks(path, where))
    sheet = Image.new("RGBA", (FRAME_SIZE[0] * len(frames), FRAME_SIZE[1]), (0, 0, 0, 0))
    for index, frame in enumerate(frames):
        sheet.paste(frame, (index * FRAME_SIZE[0], 0))
    return sheet


IMAGES = {"player-slash-%02d.png" % (i + 1): path for i, path in enumerate(PATHS)}


def current_pixels(path):
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert("RGBA")
    return image.size, image.tobytes()


def check(name, image):
    problems = []
    if set(image.getchannel("A").tobytes()) - {0, 255}:
        problems.append("alpha autre que 0 ou 255")
    if current_pixels(os.path.join(OUT_DIR, name)) != (image.size, image.tobytes()):
        problems.append("fichier absent ou différent")
    return problems


def main(args):
    checking = "--check" in args
    names = [a for a in args if a != "--check"] or list(IMAGES)
    unknown = [n for n in names if n not in IMAGES]
    if unknown:
        sys.exit("image inconnue : %s (%s)" % (", ".join(unknown), ", ".join(IMAGES)))
    failed = False
    for name in names:
        image = make_sheet(IMAGES[name])
        path = os.path.join(OUT_DIR, name)
        if checking:
            problems = check(name, image)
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
