"""Poses recomposées : sabre remis en main et orienté, corps en boule qui tourne.

Coordonnées dans la toile commune de build_atlas.py, avant mise à l'échelle.
"""
import numpy as np
from PIL import Image, ImageDraw

# Sabre et poing viennent du dernier dessin du coup lourd.
SOURCE = ("heavy", 3)
FIST = (235, 189.5)
REST = -45.              # angle de la lame sur ce dessin (0 = vers l'avant, + = vers le bas)
BLADE = [(240, 172), (253, 172), (258, 178), (269, 171), (281, 158), (288, 138), (299, 138), (299, 170), (262, 197), (253, 203), (240, 203)]

# main : centre du poing ; erase : zones du dessin d'origine à effacer avant
HANDS = {
    ("slash", 3): {"hand": (242, 180), "erase": [[(241, 160), (275, 160), (275, 200), (241, 200)]]},
    ("combo", 4): {"hand": (277, 149), "erase": [[(0, 0), (300, 0), (300, 136), (264, 136), (264, 128), (243, 124), (238, 108), (222, 98), (0, 98)],
                                                 [(267, 130), (300, 130), (300, 175), (267, 175)]]},
    ("heavy", 3): {"hand": (235, 189.5), "erase": [[(238, 171), (253, 169), (262, 160), (262, 132), (308, 128), (308, 176), (262, 206), (238, 205)]]},
    ("thrust", 0): {"hand": (232, 192), "erase": []},
}


def _mask(shape, draw):
    h, w = shape
    im = Image.new("L", (w * 4, h * 4))
    draw(ImageDraw.Draw(im))
    return (np.asarray(im.reduce(4), np.float32) / 255)[..., None]


def _poly(shape, pts):
    return _mask(shape, lambda d: d.polygon([(x * 4, y * 4) for x, y in pts], 255))


def _move(a, matrix):
    """Transformation affine (sortie -> entrée) d'une image RGBA prémultipliée."""
    size = (a.shape[1], a.shape[0])
    return np.clip(np.dstack([np.asarray(Image.fromarray(a[..., i]).transform(size, Image.AFFINE, matrix, Image.BICUBIC))
                              for i in range(4)]), 0, 1)


def _rotation(deg, src, dst, sx=1.):
    """Amène src sur dst en tournant de deg dans le sens horaire (écran)."""
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return (c / sx, s / sx, src[0] - (c * dst[0] + s * dst[1]) / sx, -s, c, src[1] + s * dst[0] - c * dst[1])


def wield(pose, name, index, source, angle):
    """La pose, sabre en main, lame à angle degrés."""
    h = HANDS[name, index]
    shape = pose.shape[:2]
    for zone in h["erase"]:
        pose = pose * (1 - _poly(shape, zone))
    x, y = FIST
    fist = _mask(shape, lambda d: d.ellipse([(x - 12) * 4, (y - 12.5) * 4, (x + 11) * 4, (y + 12.5) * 4], 255))
    turn = _rotation(angle - REST, FIST, h["hand"])
    part = _move(source * np.maximum(fist, _poly(shape, BLADE)), turn)
    return part + pose * (1 - part[..., 3:])


def tumble(pose, foot, deg, thin=22):
    """Corps ramassé, tourné de deg autour de son centre, posé au sol.
    thin : largeur sous laquelle une rangée peut s'enfoncer dans le sol (plumet)."""
    ys, xs = np.nonzero(pose[..., 3] > .5)
    centre = ((xs.min() + xs.max()) / 2 + 4, (ys.min() + ys.max()) / 2 + 6)
    out = _move(pose, _rotation(deg, centre, (foot[0], foot[1] - 60), .86))
    rows = np.nonzero((out[..., 3] > .5).sum(1) > thin)[0]
    drop = foot[1] - 1 - rows.max()
    return _move(out, (1, 0, 0, 0, 1, -float(drop)))
