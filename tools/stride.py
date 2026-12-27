"""Marche et course : un seul buste d'origine, et des jambes articulées peintes.

Les planches montrent toujours la même jambe devant ; ici chaque pied suit un
trajet (appui au sol, puis retour en l'air) et les deux sont décalés d'un
demi-cycle. Pendant l'appui, le pied recule à la vitesse du personnage
(210 px/s en marche, 400 en course) : il ne glisse pas.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from painter import Canvas, curve, mix, oval, rgb
from tween import warp

Z = 3                       # les jambes sont peintes trois fois plus grand
AREA = (110, 160, 310, 256)  # zone des jambes dans la toile commune
THIGH, SHIN = 28., 28.
TROUSERS, BOOT, CUFF = "7e522c", "8a5830", "9c683a"

# trajet de la cheville : phase, x devant la hanche, hauteur, angle du pied (+ pointe levée)
GAITS = {
    "walk": {
        "path": [(0, 29, 11, 20), (.07, 23, 8, 0), (.46, -21, 8, 0), (.58, -32, 15, -38), (.70, -20, 22, -40),
                 (.84, 10, 18, -8), (.94, 28, 15, 18)],
        "hip": (207, 191), "height": 57., "bob": 1.6, "arm": 8., "tail": 2.5,
        "arms": ((170, 186), (240, 179)), "hem": (150, 212),
        # sous cette ligne, le dessin d'origine est remplacé
        "cut": [(90, 225), (142, 223.5), (152, 222), (163, 220), (172, 222), (184, 226), (188, 222), (193, 206), (199, 190),
                (224, 190), (240, 193), (262, 200), (262, 260), (90, 260)],
    },
    "run": {
        "path": [(0, 25, 12, 12), (.06, 19, 8, 0), (.30, -19, 9, -12), (.40, -33, 20, -55), (.54, -29, 37, -80),
                 (.70, 0, 35, -45), (.84, 27, 27, 0), (.93, 32, 19, 14)],
        "hip": (201, 203), "height": 58., "bob": 3.5, "arm": 9., "tail": 5.,
        "arms": ((166, 176), (243, 196)), "hem": (142, 196),
        "cut": [(90, 212), (126, 212), (137, 206), (147, 213.5), (160, 219), (171, 215), (184, 206), (191, 199), (203, 202),
                (214, 204), (221, 206), (232, 210), (246, 211), (275, 215), (275, 260), (90, 260)],
    },
}
_canvas = None


def _path(keys, phase):
    p = np.array([(k[0] + d, *k[1:]) for d in (-1, 0, 1) for k in keys], float)
    ts = phase % 1 + np.linspace(-.035, .035, 7)   # lissage léger des angles du trajet
    return [float(np.interp(ts, p[:, 0], p[:, i]).mean()) for i in (1, 2, 3)]


def _limb(a, b, wa, wb, bulge=0.):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    mid = (a[0] + dx * .5, a[1] + dy * .5)
    wm = (wa + wb) / 2 + bulge
    side = [(a, wa), (mid, wm), (b, wb)]
    one = [(p[0] - uy * w, p[1] + ux * w) for p, w in side]
    two = [(p[0] + uy * w, p[1] - ux * w) for p, w in reversed(side)]
    return curve(one + [(b[0] + ux * wb * .8, b[1] + uy * wb * .8)] + two + [(a[0] - ux * wa * .6, a[1] - uy * wa * .6)], 5, True)


def _leg(c, hip, ankle, tilt, far, colors):
    """hip, ankle : pixels de AREA à l'échelle Z. Genou vers l'avant."""
    L1, L2 = THIGH * Z, SHIN * Z
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    d = min(max(math.hypot(dx, dy), 12 * Z), (L1 + L2) * .995)
    base = math.atan2(dy, dx)
    ankle = (hip[0] + d * math.cos(base), hip[1] + d * math.sin(base))
    bend = math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))
    knee = (hip[0] + L1 * math.cos(base - bend), hip[1] + L1 * math.sin(base - bend))

    def on(t):
        return knee[0] + (ankle[0] - knee[0]) * t, knee[1] + (ankle[1] - knee[1]) * t
    trousers, boot, cuff = colors
    dark = .38 if far else 0
    tone = lambda col: mix(col, "2e2028", dark)
    s, co = math.sin(math.radians(-tilt)), math.cos(math.radians(-tilt))
    foot = [(-7.5, -5), (-8.5, 3), (-7.5, 8), (2, 7.5), (9, 8), (17, 8), (20, 4.5), (17, 0), (9, -3), (6, -7)]
    foot = [(ankle[0] + Z * (x * co - y * s), ankle[1] + Z * (x * s + y * co)) for x, y in foot]
    kw = dict(ink=2.1 * Z, wob=.5, blot=.13, rim=.28)
    c.shape(_limb(on(.42), on(1.), 7. * Z, 6.6 * Z), tone(boot), **kw)
    c.shape(curve(foot, 6, True), tone(boot), ly=.35, **kw)
    sole = [foot[2], foot[3], foot[4], foot[5]]
    c.line(curve([(x + Z * 1.6 * s, y - Z * 1.6 * co) for x, y in sole], 6), 1.1 * Z, .6, .2)
    c.shape(_limb(on(.36), on(.52), 8.6 * Z, 8.2 * Z), tone(cuff), **kw)
    # culotte bouffante : cuisse et genou d'un seul tenant
    c.shape(_limb(knee, on(.3), 10. * Z, 8.6 * Z), tone(trousers), **kw)
    c.shape(_limb(hip, knee, 13.5 * Z, 10.5 * Z, 1.2 * Z), tone(trousers), **{**kw, "ly": .3})
    c.shape(oval(*((knee[0] * .75 + on(.3)[0] * .25), (knee[1] * .75 + on(.3)[1] * .25)), 8. * Z, 7.5 * Z), tone(trousers), ink=0, rim=0, pool=0, blot=.1)
    for k in (.35, .62):                         # plis
        x, y = hip[0] + (knee[0] - hip[0]) * k, hip[1] + (knee[1] - hip[1]) * k
        nx, ny = -(knee[1] - hip[1]) / L1, (knee[0] - hip[0]) / L1
        c.line(curve([(x - nx * 8 * Z, y - ny * 8 * Z), (x - nx * 3 * Z + Z, y - ny * 3 * Z + 1.5 * Z), (x + nx * 1.5 * Z, y + ny * 1.5 * Z)], 5), 1.1 * Z, .55, .3)


def legs(gait, phase, foot):
    """Calque RGBA prémultiplié des deux jambes, à la taille de la toile commune."""
    global _canvas
    x0, y0, x1, y1 = AREA
    if _canvas is None:
        _canvas = Canvas((x1 - x0) * Z, (y1 - y0) * Z, 3)
    c = _canvas
    c.ink[:] = 0
    c.cover[:] = 0
    g = GAITS[gait]
    colors = g.get("colors", (TROUSERS, BOOT, CUFF))
    c.col[:] = rgb(colors[0])
    hx, hy = foot[0] + g["root"], foot[1] - g["height"] + bob(gait, phase)
    for far in (True, False):
        c.r.seed(9)                              # même tremblé à chaque image : rien ne grouille
        x, h, tilt = _path(g["path"], phase + (.5 if far else 0))
        off = 2.5 if far else -2.5
        _leg(c, ((hx + off - x0) * Z, (hy - y0) * Z), ((hx + off + x - x0) * Z, (foot[1] - h - y0) * Z), tilt, far, colors)
    im = c.render(brush=3, cutout=True)
    a = np.asarray(im, np.float32) / 255
    a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
    return a.reshape(y1 - y0, Z, x1 - x0, Z, 4).mean((1, 3))


def bob(gait, phase):
    """Le corps descend à l'appui et remonte entre deux."""
    return GAITS[gait]["bob"] * math.cos(4 * math.pi * (phase - .09))


def _carried(carry, shape, drop, angle):
    """Objet qui pend à la main (l'ancre de la loutre), balancé de angle degrés."""
    art, (hx, hy) = carry
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    y0 = hy + drop
    m = (c, s, art.shape[1] / 2 - c * hx - s * y0, -s, c, s * hx - c * y0)
    size = (shape[1], shape[0])
    return np.clip(np.dstack([np.asarray(Image.fromarray(art[..., i]).transform(size, Image.AFFINE, m, Image.BICUBIC))
                              for i in range(4)]), 0, 1)


def stride(torso, gait, phase, foot, scale):
    """torso : pose entière sur la toile commune ; scale : échelle déjà appliquée."""
    g = GAITS[gait]
    fit = lambda p: (foot[0] + (p[0] - foot[0]) * scale, foot[1] + (p[1] - foot[1]) * scale)
    h, w = torso.shape[:2]
    im = Image.new("L", (w * 4, h * 4), 255)
    ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in map(fit, g["cut"])], 0)
    for zone in g.get("wipe", ()):               # parchemin resté dans un creux du dessin
        ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in map(fit, zone)], 0)
    top = torso * (np.asarray(im.reduce(4), np.float32) / 255)[..., None]
    hip = fit(g["hip"])
    g["root"] = hip[0] - foot[0]

    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    swing = math.cos(2 * math.pi * phase)
    dx = np.zeros((h, w), np.float32)
    for (px, py), s in zip(map(fit, g["arms"]), (1, -1)):       # chaque bras s'oppose à sa jambe
        dx += s * swing * g["arm"] * np.exp(-(((X - px) / 21) ** 2 + ((Y - py) / 19) ** 2))
    hx, hy = fit(g["hem"])
    wave = math.sin(4 * math.pi * phase + .6)
    dy = g["tail"] * wave * np.exp(-(((X - hx) / 22) ** 2 + ((Y - hy) / 24) ** 2))
    dy += g["tail"] * .5 * math.sin(4 * math.pi * phase - .5) * np.exp(-(((X - hx - 25) / 26) ** 2 + ((Y - hy + 118) / 20) ** 2))
    lift = (foot[1] - g["height"] + bob(gait, phase)) - hip[1]
    top = np.clip(warp(top, dx, dy - lift), 0, 1)

    out = np.zeros_like(torso)
    x0, y0, x1, y1 = AREA
    out[y0:y1, x0:x1] = legs(gait, phase, foot)
    if "carry" in g:
        a = _carried(g["carry"], (h, w), bob(gait, phase), 7 * math.sin(2 * math.pi * phase))
        out = a + out * (1 - a[..., 3:])
    return top + out * (1 - top[..., 3:])
