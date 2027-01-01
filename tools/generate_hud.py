#!/usr/bin/env python3
# Génère l'habillage en pixel art du HUD (src/UI/Controls/Shared) : le bloc de vie
# (panneau, portrait, tête, cœur), le cadre des jauges, leur remplissage et le panneau.
#
# Usage : python3 tools/generate_hud.py [noms...]   (écrit les images)
#         python3 tools/generate_hud.py --check [noms...]   (vérifie sans écrire)
# Dépendance : Pillow (paquet python3-pil)
#
# La tête du portrait est recadrée dans la première image de player-idle.png.
# Les cadres sont étirés dans le jeu en 9 morceaux (marges de 3 px pour les jauges, 4 px
# pour le bloc de vie, 6 px pour le panneau).
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "src", "UI", "Controls", "Shared")
MAX_COLORS = 16
PLAYER_SHEET = os.path.join(ROOT, "src", "Actors", "Players", "Player", "player-idle.png")
# tête du joueur dans la première image de la planche
HEAD_BOX = (22, 33, 42, 53)


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


# mêmes bleus que les boutons du menu : contour, liseré, intérieur
OUTLINE = rgb("#0a0e2a")
EDGE = rgb("#5763ba")
INSIDE = rgb("#10162f")
# liseré sombre du bas des panneaux
SHADE = rgb("#2a3266")
# mêmes tons que button.png, pour le bloc de vie et les jauges
BUTTON_OUTLINE = rgb("#00000f")
BUTTON_BODY = rgb("#2a2c66")
BUTTON_EDGE = rgb("#3f429d")
BUTTON_GLINT = rgb("#5c61d5")
BUTTON_BOTTOM = rgb("#050a2c")
# creux des jauges : rangée d'ombre sous le bord haut
HOLLOW_SHADOW = rgb("#050a2c")
# remplissage en gris, teinté dans le jeu : rangées du haut vers le bas
FILL = [rgb(c) for c in ("#ffffff", "#ececec") + ("#cccccc",) * 6 + ("#a0a0a0", "#808080")]

HEART_COLORS = {"#": BUTTON_OUTLINE, "r": rgb("#d9263f"), "l": rgb("#ff9a9a"), "d": rgb("#8e1030")}
HEART = (
    ".##...##.",
    "#rr#.#rr#",
    "#rlrrrrr#",
    "#rrrrrrr#",
    ".#rrrrd#.",
    "..#rrd#..",
    "...#d#...",
    "....#....",
)


# cadre à coins biseautés : cut pixels retirés à chaque coin
def frame(width, height, cut):
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for y in range(height):
        for x in range(width):
            dx = min(x, width - 1 - x)
            dy = min(y, height - 1 - y)
            # profondeur depuis le bord, biseau compris
            depth = min(dx, dy, dx + dy - cut)
            if depth >= 0:
                image.putpixel((x, y), (OUTLINE, EDGE, INSIDE)[min(depth, 2)])
    return image


# relief d'un bouton : contour, liseré clair en haut, sombre en bas, éclat aux coins
def button_frame(width, height, body):
    image = frame(width, height, 2)
    for y in range(height):
        for x in range(width):
            color = image.getpixel((x, y))
            if color == OUTLINE:
                image.putpixel((x, y), BUTTON_OUTLINE)
            elif color == INSIDE:
                image.putpixel((x, y), body)
            elif color == EDGE:
                image.putpixel((x, y), BUTTON_BOTTOM if y >= height - 2 else BUTTON_EDGE)
    for x in (1, width - 2):
        image.putpixel((x, 1), BUTTON_GLINT)
    return image


def make_bar_frame():
    image = button_frame(12, 10, INSIDE)
    # jauge creusée : ombre en haut, liseré clair en bas
    for x in range(2, 10):
        image.putpixel((x, 2), HOLLOW_SHADOW)
    for x in range(2, 10):
        image.putpixel((x, 8), BUTTON_EDGE)
    for x in (1, 10):
        image.putpixel((x, 1), BUTTON_EDGE)
    return image


def make_bar_fill():
    image = Image.new("RGBA", (4, len(FILL)))
    for y, color in enumerate(FILL):
        for x in range(4):
            image.putpixel((x, y), color)
    return image


def make_life_panel():
    return button_frame(16, 16, BUTTON_BODY)


def make_portrait():
    return button_frame(28, 28, INSIDE)


# à la taille de pixel du jeu : recadrage seul, sans agrandissement
def make_head():
    return Image.open(PLAYER_SHEET).convert("RGBA").crop(HEAD_BOX)


def make_heart():
    image = Image.new("RGBA", (len(HEART[0]), len(HEART)), (0, 0, 0, 0))
    for y, row in enumerate(HEART):
        for x, code in enumerate(row):
            if code in HEART_COLORS:
                image.putpixel((x, y), HEART_COLORS[code])
    return image


# panneau : liseré clair en haut et sur les côtés, sombre en bas
def make_panel():
    image = frame(24, 24, 3)
    for y in range(12, 24):
        for x in range(24):
            # le liseré du bas, coins compris (les côtés restent clairs)
            if image.getpixel((x, y)) == EDGE and image.getpixel((x, y + 1)) == OUTLINE:
                image.putpixel((x, y), SHADE)
    return image


IMAGES = {
    "hud-bar-frame.png": (make_bar_frame, (12, 10)),
    "hud-bar-fill.png": (make_bar_fill, (4, 10)),
    "hud-life-panel.png": (make_life_panel, (16, 16)),
    "hud-portrait.png": (make_portrait, (28, 28)),
    "hud-head.png": (make_head, (20, 20)),
    "hud-heart.png": (make_heart, (9, 8)),
    "hud-panel.png": (make_panel, (24, 24)),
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
