#!/usr/bin/env python3
"""Peint les décors des trois niveaux (assets/backgrounds/) et les objets (assets/props.png).

    python3 tools/paint_backgrounds.py [hold|gundeck|deck|props ...]

Dimensions prévues pour game/levels.gd : largeur du niveau x 720. Le plancher
commence à y = 430 et les combattants marchent entre y = 480 et 680 : rien de
haut ne doit être peint dans cette zone.
"""
import math
import sys
from pathlib import Path

from painter import Canvas, curve, mix, oval, rect, rgb

OUT = Path(__file__).resolve().parent.parent / "assets" / "backgrounds"
FLOOR = 430
IRON = "4a4a52"


# --- bois ---------------------------------------------------------------------
def plank(c, x, y, w, h, color, ink=1.8, way="h", detail=True, **kw):
    col = mix(color, "2a1a14", c.r.uniform(0, .16)) if c.r.random() < .5 else mix(color, "d8a566", c.r.uniform(0, .13))
    c.shape(rect(x, y, w, h), col, ink=ink, wob=.8, streak=.13, way=way, ly=.2 if way == "h" else .05,
            lx=.04 if way == "h" else .2, pool=.15, rim=.16, **kw)
    if not detail:
        return
    long, thick = (w, h) if way == "h" else (h, w)
    for _ in range(int(long / 170) + 1):         # veines
        a = c.r.uniform(.05, .8) * long
        b = min(a + c.r.uniform(30, 130), long - 6)
        t = c.r.uniform(.25, .8) * thick
        pts = [(a, t), ((a + b) / 2, t + c.r.uniform(-2.5, 2.5)), (b, t)]
        c.line([(x + p, y + q) if way == "h" else (x + q, y + p) for p, q in pts], 1.2, .5)
    if c.r.random() < .22 and thick > 20:        # nœud
        a, t = c.r.uniform(.15, .85) * long, thick * .5
        k = (x + a, y + t) if way == "h" else (x + t, y + a)
        c.line(oval(*k, 6, 3.6, 12), 1.2, .6, .3)
        c.line(oval(*k, 2.2, 1.4, 8), 1.4, .7, 0)


def floor(c, color):
    y, gap, row = FLOOR, 17., 0
    while y < c.h:
        x = -c.r.uniform(0, 400)
        while x < c.w:
            w = c.r.uniform(300, 620)
            plank(c, x, y, w, gap + 1, color, ink=1.5 + row * .14)
            for nx in (x + 9, x + w - 9):
                for ny in ((.5,) if gap < 26 else (.28, .72)):
                    c.shape(oval(nx, y + gap * ny, 1.1 + row * .1, 1 + row * .09, 8), "2b211f", ink=1.5, wob=0, rim=0, pool=0)
            x += w
        y += gap
        gap *= 1.19
        row += 1
    c.band(FLOOR, FLOOR + 45, .5, 0)
    c.band(640, c.h, 0, .4)


def beam(c, x, y, w, h, color, way="h"):
    """Grosse pièce de charpente avec chant éclairé."""
    c.shape(rect(x, y, w, h), color, ink=3.2, streak=.16, way=way, blot=.12, pool=.28, rim=.4)
    n = int((w if way == "h" else h) / 120) + 1
    for _ in range(n):
        if way == "h":
            a, t = x + c.r.uniform(0, w * .8), y + c.r.uniform(.3, .8) * h
            c.line([(a, t), (a + 60, t + 2), (a + c.r.uniform(80, 150), t - 1)], 1.5, .6)
        else:
            a, t = y + c.r.uniform(0, h * .7), x + c.r.uniform(.25, .75) * w
            c.line([(t, a), (t + 2, a + 40), (t - 1, a + c.r.uniform(60, 120))], 1.5, .6)


def post(c, x, w, color, y0=40, y1=FLOOR + 14):
    c.shadow(x + w / 2 + 14, y1, w * 1.5, 13, .6)
    beam(c, x, y0, w, y1 - y0, color, "v")
    for s in (-1, 1):                            # goussets
        a = x if s < 0 else x + w
        c.shape(curve([(a, y0 + 92), (a + s * 14, y0 + 40), (a + s * 66, y0 + 4)]) + [(a, y0)], color, ink=2.8, streak=.1, rim=.3)
    c.shape(rect(x - 6, y1 - 24, w + 12, 24), mix(color, "2a1a14", .3), ink=2.8, rim=.3)
    c.shape(rect(x - 2, y0 + 150, w + 4, 11), IRON, ink=2)


# --- accessoires --------------------------------------------------------------
def barrel(c, x, y, r=36, h=92, color="8a5730"):
    """x : centre ; y : bas."""
    c.shadow(x + 12, y - 1, r * 1.55, 12, .65)
    side = [(x - r * .82, y - h), (x - r * 1.03, y - h * .5), (x - r * .82, y)]
    right = [(2 * x - a, b) for a, b in reversed(side)]
    bot = [(x + r * .82 * math.cos(t), y + 6 * math.sin(t)) for t in (.6, 1.2, 1.9, 2.5)]
    c.shape(curve(side) [::-1] + [(x, y - h - 5)] + curve(right)[::-1] + bot, color, ink=2.8, cyl=.4, streak=.12, way="v", wob=.5)
    for k in (-.55, -.2, .2, .55):
        c.line(curve([(x + r * .82 * k, y - h + 8), (x + r * 1.05 * k, y - h / 2), (x + r * .82 * k, y + 3)]), 1.3, .65, .3)
    for t, f in ((.12, .9), (.33, 1.02), (.7, 1.02), (.9, .88)):
        yy, q = y - h + h * t, r * f
        top = curve([(x - q, yy - 3), (x, yy + 3), (x + q, yy - 3)])
        c.shape(top + [(a, b + 8) for a, b in reversed(top)], IRON, ink=1.9, cyl=.5, wob=.3)
    c.shape(oval(x, y - h, r * .82, 9), mix(color, "d8a566", .25), ink=2.4, streak=.1, wob=.4)
    c.line([(x - r * .5, y - h + 2), (x + r * .6, y - h + 1)], 1.2, .6)


def keg(c, x, y, r=27):
    """Tonnelet couché, vu de face."""
    c.shape(oval(x, y - r, r, r), "7a4a2a", ink=2.8, wob=.5, rim=.35)
    c.shape(oval(x, y - r, r * .78, r * .78), "a06c3d", ink=1.8, wob=.4, streak=.15, way="v", rim=0)
    for k in (-.4, 0, .4):
        q = r * .74 * math.sqrt(1 - k * k)
        c.line([(x + k * r, y - r - q), (x + k * r, y - r + q)], 1.2, .7, .3)
    c.shape(oval(x, y - r * .7, 4, 4, 10), "3a2418", ink=1.2, wob=0)


def crate(c, x, y, w, h, color="94643a"):
    c.shadow(x + w / 2 + 12, y, w * .72, 12, .65)
    n = max(2, round(h / 26))
    for i in range(n):
        plank(c, x + 4, y - h + i * h / n, w - 8, h / n, mix(color, "2a1a14", .15), ink=1.5)
    c.shape([(x + 10, y - h + 12), (x + 24, y - h + 4), (x + w - 10, y - 12), (x + w - 24, y - 4)], color, ink=2, streak=.1, rim=.3)
    for r in (rect(x, y - h, 14, h), rect(x + w - 14, y - h, 14, h)):
        c.shape(r, mix(color, "d8a566", .15), ink=2.4, streak=.1, way="v", rim=.35)
    for r in (rect(x - 2, y - h - 3, w + 4, 14), rect(x - 2, y - 13, w + 4, 14)):
        c.shape(r, mix(color, "d8a566", .2), ink=2.6, streak=.1, rim=.4)
    for a in (x + 7, x + w - 7):
        for b in (y - h + 4, y - 6):
            c.shape(oval(a, b, 2.2, 2.2, 8), "33302f", ink=0, wob=0, rim=0)


def sack(c, x, y, w=74, h=62, color="b09a6c"):
    c.shadow(x + 10, y, w * .72, 10, .6)
    c.shape(curve([(x - w * .5, y - 4), (x - w * .52, y - h * .45), (x - w * .22, y - h * .86), (x, y - h * .84),
                   (x + w * .24, y - h * .86), (x + w * .54, y - h * .4), (x + w * .48, y - 3), (x, y + 2)], closed=True),
            color, ink=2.7, cyl=.25, blot=.14)
    c.shape(curve([(x - 7, y - h * .82), (x - 17, y - h * 1.12), (x, y - h * 1.04), (x + 18, y - h * 1.13), (x + 8, y - h * .82)]),
            mix(color, "f0dcae", .2), ink=2.2)
    c.rope([(x - 11, y - h * .84), (x, y - h * .8), (x + 11, y - h * .84)], 4, "7d5a35", False)
    for s in (-1, 1):
        c.line(curve([(x + s * 6, y - h * .74), (x + s * 14, y - h * .5), (x + s * 17, y - h * .22)]), 1.7, .7)


def coil(c, x, y, r=40):
    c.shadow(x + 8, y, r * 1.4, 10, .6)
    for i in range(4):
        q = r * (1 - .05 * i)
        c.rope(curve([(x - q, y - 8 - i * 9), (x - q * .5, y - 2 - i * 9), (x + q * .5, y - 2 - i * 9), (x + q, y - 8 - i * 9)]), 8.5)
    c.shape(oval(x, y - 40, r * .82, 9), "3b271b", ink=2, rim=0)
    c.rope(curve([(x - r * .8, y - 40), (x, y - 50), (x + r * .8, y - 40)]), 7)


def lantern(c, x, y, hang=0, s=1.):
    """À peindre après light() : elle éclaire."""
    if hang is not None:
        c.line([(x, hang), (x, y - 34 * s)], 2.6, 1, .3, False)
    c.shape(oval(x, y - 32 * s, 6 * s, 6 * s, 12), "4a3a2a", ink=1.6, wob=0)
    c.shape([(x - 13 * s, y - 18 * s), (x + 13 * s, y - 18 * s), (x + 16 * s, y + 18 * s), (x - 16 * s, y + 18 * s)],
            "ffc761", ink=2.4, wob=.4, pool=.1, ly=-.1)
    c.shape(curve([(x, y - 12 * s), (x + 6 * s, y + 4 * s), (x, y + 13 * s), (x - 6 * s, y + 4 * s)], 4, True), "fff3b8", ink=0, wob=0, pool=0, rim=0, lx=0, ly=0, blot=0)
    c.line([(x, y - 17 * s), (x, y + 17 * s)], 1.6, .8, .2, False)
    c.shape([(x - 8 * s, y - 28 * s), (x + 8 * s, y - 28 * s), (x + 19 * s, y - 16 * s), (x - 19 * s, y - 16 * s)], "6b4a26", ink=2.4, wob=.3, rim=.5)
    c.shape(rect(x - 19 * s, y + 16 * s, 38 * s, 8 * s), "6b4a26", ink=2.4, wob=.3, rim=.5)


def bottle(c, x, y, color="4c7a56", h=30):
    c.shape(curve([(x - 6, y), (x - 7, y - h * .5), (x - 3, y - h * .68), (x - 3, y - h)], 5)
            + curve([(x + 3, y - h), (x + 3, y - h * .68), (x + 7, y - h * .5), (x + 6, y)], 5), color, ink=1.7, wob=.2, cyl=.4)


def cutlass(c, x, y, L=96, s=1):
    """Sabre accroché au mur, pointe en bas."""
    a = curve([(x, y), (x + s * 3, y + L * .5), (x + s * 20, y + L)])
    b = curve([(x + s * 20, y + L), (x + s * 14, y + L * .5), (x + s * 9, y)])
    c.shape(a + b, "b9bcc0", ink=2, wob=.2, rim=.4)
    c.shape(rect(x - 6, y - 5, 22, 6), "c99a3f", ink=1.7, wob=.2)
    c.shape(rect(x + 1, y - 21, 7, 17), "5b3524", ink=1.7, wob=.2)


def cloth_flag(c, x, y, w, h, color, skull=True):
    c.shape([(x, y), *curve([(x, y), (x + w * .5, y + 8), (x + w, y)]), (x + w - 3, y + h * .8), (x + w * .8, y + h * .92),
             (x + w * .62, y + h * .8), (x + w * .45, y + h), (x + w * .25, y + h * .86), (x + 4, y + h * .95)],
            color, ink=2.6, blot=.16, streak=.12, way="v")
    if skull:                                    # un crâne de blaireau
        k, q, r = x + w * .5, y + h * .42, w * .15
        for s in (-1, 1):
            c.line([(k - s * r * 2, q + r * 2.1), (k + s * r * 2, q - r * .2)], 4, .5, .4)
        c.shape(curve([(k - r, q - r * .7), (k, q - r * 1.2), (k + r, q - r * .7), (k + r * .8, q + r * .3), (k + r * .35, q + r * 1.5),
                       (k - r * .35, q + r * 1.5), (k - r * .8, q + r * .3)], 5, True), "e2d3ae", ink=1.8, wob=.3)
        for s in (-1, 1):
            c.shape(curve([(k + s * r * .2, q - r * .9), (k + s * r * .75, q - r * .3), (k + s * r * .3, q + r * .9)], 5, True), "2a1d1a", ink=0, wob=0, rim=0)


def stairs(c, x, y0, y1, w, steps, color, run=0.):
    """Escalier raide vu de face ; run : décalage horizontal total vers la droite."""
    for i in range(steps):                       # du haut vers le bas
        t = i / (steps - 1)
        xx, yy = x + run * (1 - t), y0 + (y1 - y0) * t
        c.shape(rect(xx, yy - 14, w, 14), mix(color, "1c1210", .55), ink=0, rim=0)
        c.shape([(xx - 4, yy - 3), (xx + w + 4, yy - 3), (xx + w + 9, yy + 10), (xx - 9, yy + 10)], mix(color, "e0b878", .15), ink=2.4, streak=.12, rim=.5)
    for s in (0, 1):
        xx = x + s * w
        a, b = (xx + run, y0 - 20), (xx, y1 + 8)
        q = -14 if s == 0 else 2
        c.shape([(a[0] + q, a[1]), (a[0] + q + 14, a[1]), (b[0] + q + 14, b[1]), (b[0] + q, b[1])], color, ink=2.9, streak=.1, way="v", rim=.35)


# --- 1. la cale ---------------------------------------------------------------
def hold():
    W = 3400
    c = Canvas(W, 720, 11)
    y, row = -10, 0
    while y < FLOOR:                             # bordé de coque
        x = -c.r.uniform(0, 500)
        while x < W:
            w = c.r.uniform(380, 700)
            plank(c, x, y, w, 47, mix("6d4a33", "4c3a38", row / 12), ink=1.7)
            x += w
        y += 46
        row += 1
    for _ in range(26):                          # coulures d'humidité et mousse
        x, y = c.r.uniform(0, W), c.r.uniform(150, 330)
        c.shape(curve([(x, y), (x + 9, y + 50), (x + 4, y + c.r.uniform(80, 130)), (x - 6, y + 50)], closed=True),
                "4f6650", ink=0, alpha=.38, rim=0, ink_hide=False)
    c.haze("2e2c3c", .22, FLOOR)
    for i, x in enumerate(range(120, W, 330)):   # membrures courbes
        q = [(x + 62, -10), (x + 26, 110), (x + 4, 260), (x + 2, FLOOR + 8)]
        c.shadow(x + 50, 250, 45, 260, .4)
        c.shape(curve(q) + curve([(a + 44, b) for a, b in reversed(q)]), "5a3a28", ink=3.2, streak=.16, way="v", blot=.13, rim=.45, pool=.28)
        for yy in (70, 190, 330):
            xx = x + 22 + (52 if yy < 100 else 22 if yy < 200 else 2)
            c.shape(oval(xx, yy, 4, 4, 10), "33302f", ink=1.2, wob=0)
    floor(c, "8f653f")
    beam(c, -20, -8, W + 40, 44, "50331f")
    for x in range(285, W, 660):                 # barrots vus en bout
        c.shape(rect(x - 26, 14, 58, 46), "6b452a", ink=3, streak=.1, rim=.45)
        for q in (18, 11, 5):
            c.line(oval(x + 3, 38, q, q * .75, 16), 1.3, .6, .4)

    crate(c, 60, 446, 118, 104); crate(c, 184, 450, 92, 78); crate(c, 92, 343, 96, 80); sack(c, 330, 452)
    coil(c, 560, 450); barrel(c, 660, 448); barrel(c, 742, 452, 34, 86)
    for x in (905, 965, 1025):                   # tonnelets gerbés
        keg(c, x, 448, 30)
    for x in (935, 995):
        keg(c, x, 397, 30)
    keg(c, 965, 346, 30)
    sack(c, 1130, 450, 84, 66); sack(c, 1204, 453, 78, 60, "a08a62"); sack(c, 1166, 402, 76, 58, "bca678")
    crate(c, 1370, 448, 150, 124, "845633"); bottle(c, 1400, 322); bottle(c, 1420, 322, "8a5a2c", 26)
    barrel(c, 1575, 451)
    # filet de cordages pendu
    for i in range(7):
        c.rope(curve([(1720 + i * 26, 48), (1712 + i * 28, 150), (1730 + i * 23, 268 - abs(i - 3) * 10)]), 2.6, "9b7a4c", False, 1.2)
    for j in range(6):
        c.rope(curve([(1718, 78 + j * 32), (1800, 90 + j * 34), (1880, 76 + j * 31)]), 2.6, "9b7a4c", False, 1.2)
    crate(c, 1735, 449, 104, 90); coil(c, 1900, 452, 36)
    barrel(c, 2040, 448, 40, 104, "7a4c2c"); barrel(c, 2128, 451); sack(c, 2210, 453)
    crate(c, 2370, 447, 130, 110); crate(c, 2506, 450, 104, 84, "845633"); crate(c, 2410, 337, 104, 82, "a06c3d")
    # chaîne d'ancre
    pts = curve([(2690, 40), (2676, 180), (2690, 330), (2720, 432)], 17)
    for i, (x, y) in enumerate(pts):
        rx, ry = (7, 11) if i % 2 else (4, 11)
        c.shape(oval(x, y, rx, ry, 14), "5d5f66", ink=2.4, wob=0, rim=.5)
    coil(c, 2800, 451, 44)
    # butin entrouvert avant la sortie
    c.shadow(2960, 452, 100, 13, .6)
    c.shape([(2890, 392), (3014, 392), (3010, 450), (2894, 450)], "7c4a28", ink=3, streak=.12)
    c.shape(curve([(2886, 380), (2892, 338), (2952, 322), (3012, 338), (3018, 380)]), "8f5a31", ink=3, streak=.12, rim=.4)
    c.shape(curve([(2894, 394), (2910, 376), (2952, 366), (2996, 377), (3010, 394)]), "e0aa3e", ink=2.2, blot=.2)
    for _ in range(26):
        a = c.r.uniform(2902, 3002)
        c.shape(oval(a, 390 - 17 * (1 - ((a - 2952) / 52) ** 2) * c.r.random(), 5, 3.2, 10), "f3c95c", ink=1.2, wob=0, rim=.5)
    for a in (2902, 2952, 3002):
        c.shape(rect(a - 5, 393, 11, 57), "b98a3a", ink=1.9, wob=.3, rim=.5)
    c.shape(rect(2942, 392, 20, 20), "d6a845", ink=2, wob=.2)

    c.shape(rect(3150, -6, 190, 66), "f3d9a0", ink=3.4, rim=0)       # écoutille
    stairs(c, 3178, 64, 448, 120, 10, "7d5232", 24)
    lamps = [(300, 165), (960, 140), (1560, 175), (2290, 150), (2830, 170)]
    c.light("6d6a88", [(x, y, 470, "ffb765", 1.15) for x, y in lamps] + [(3250, 60, 560, "ffe2ae", 1.0)]
            + [(x, y + 390, 420, "f0b070", .58) for x, y in lamps])
    c.beam([(3165, 50), (3325, 50), (3300, 560), (3040, 560)], "ffbe6e", .30)
    for x, y in lamps:
        lantern(c, x, y, 36)
    for x, y in ((520, 395), (2620, 414)):       # yeux de rats dans l'ombre
        for d in (0, 11):
            c.shape(oval(x + d, y, 3, 3.4, 8), "ffd76a", ink=1.2, wob=0, rim=0)
    return c


# --- 2. l'entrepont -------------------------------------------------------------
def port(c, x, y):
    """Sabord ouvert sur la mer, et canon vu de derrière."""
    c.shape(rect(x - 72, y - 66, 144, 128), "5b3a26", ink=3.2, streak=.1, rim=.45)
    c.shape(rect(x - 58, y - 53, 116, 102), "f2d9a4", ink=2.4, wob=.5, rim=0, pool=.08, ly=-.1)
    c.puffs([(x - 32, y - 22, 14), (x - 14, y - 27, 18), (x + 6, y - 21, 13)], "fbeccb", rim=0, pool=.05)
    c.shape(rect(x - 57, y + 4, 114, 44), "3b6f78", ink=0, streak=.2, rim=0, pool=0)
    for i in range(4):
        a = x + c.r.uniform(-48, 14)
        c.shape(rect(a, y + 10 + i * 8, c.r.uniform(14, 32), 2.5), "9cc0b4", ink=0, wob=.4, rim=0, pool=0)
    c.line(rect(x - 58, y - 53, 116, 102) + [(x - 58, y - 53)], 2.4, 1, .4, False)
    c.shape([(x - 66, y - 70), (x + 66, y - 70), (x + 80, y - 112), (x - 80, y - 112)], "80502f", ink=3, streak=.14, rim=.5)
    for a in (x - 44, x + 36):
        c.shape(rect(a, y - 110, 9, 44), IRON, ink=1.8, wob=.3)


def cannon(c, x, y=452):
    c.shadow(x + 14, y, 112, 15, .7)
    for s in (-1, 1):                            # brague
        c.rope(curve([(x + s * 100, y - 116), (x + s * 84, y - 62), (x + s * 44, y - 74)]), 7)
        c.shape(oval(x + s * 100, y - 120, 8, 8, 14), IRON, ink=2.2, wob=0)
    for s in (-1, 1):                            # roues puis flasques en escalier
        c.shape(rect(x + s * 58 - 12, y - 36, 24, 38), "6b4327", ink=2.8, cyl=.2, rim=.4)
        c.shape(oval(x + s * 58, y - 17, 5, 7, 12), "2e2a2a", ink=1.6, wob=0)
    c.shape([(x - 50, y - 16), (x - 50, y - 62), (x - 40, y - 86), (x + 40, y - 86), (x + 50, y - 62), (x + 50, y - 16)], "96532f", ink=3, streak=.1, rim=.4)
    c.shape(rect(x - 54, y - 30, 108, 16), "7a4427", ink=2.4, streak=.1, rim=.4)
    c.shape(oval(x, y - 88, 43, 41), "3e4047", ink=3.2, wob=.4, blot=.12, cyl=.25, rim=.5)
    c.shape(oval(x, y - 88, 32, 30), "4d5058", ink=2, wob=.3, cyl=.3, rim=.4)
    c.shape(oval(x, y - 87, 14, 13, 18), "5e626b", ink=2.2, wob=.2, rim=.6)
    c.shape(oval(x, y - 86, 8, 7.5, 14), "777b84", ink=1.8, wob=0, rim=.6)
    c.shape(rect(x - 4, y - 132, 8, 7), "2a2a2e", ink=1.4, wob=0)


def balls(c, x, y):
    c.shadow(x + 6, y, 62, 9, .6)
    for j, n in enumerate((4, 3, 2)):
        for i in range(n):
            c.shape(oval(x + (i - (n - 1) / 2) * 23, y - 11 - j * 19, 11.5, 11.5, 18), "43464e", ink=2.2, wob=0, cyl=.35, rim=.6)
    c.shape(rect(x - 52, y - 6, 104, 9), "7d5232", ink=2.2, rim=.4)


def hammock(c, x0, x1, y, color):
    m, d = (x0 + x1) / 2, 64
    for s, a in ((-1, x0), (1, x1)):
        e = m + s * (x1 - x0) * .33
        for q in (-9, 0, 9):
            c.rope([(a, y), (e, y + 30 + q)], 2.2, "b08a58", False, 1.1)
    e0, e1 = m - (x1 - x0) * .34, m + (x1 - x0) * .34
    c.shape(curve([(e0, y + 20), (m - 40, y + 44), (m + 40, y + 44), (e1, y + 20)])
            + curve([(e1, y + 40), (m + 46, y + d + 32), (m - 46, y + d + 32), (e0, y + 40)]), color, ink=2.7, streak=.12, blot=.14, rim=.35)
    for k in (-.5, -.15, .2, .55):
        a = m + k * (e1 - e0) * .5
        c.line(curve([(a, y + 48), (a + 6, y + 68), (a + 2, y + 86)]), 1.5, .6)


def table(c, x, y=452):
    c.shadow(x + 80, y, 118, 13, .6)
    for a in (x + 14, x + 134):
        c.shape(rect(a, y - 62, 15, 62), "6b4327", ink=2.6, streak=.1, way="v", rim=.35)
    c.shape(rect(x - 6, y - 76, 176, 17), "a26f42", ink=2.9, streak=.14, rim=.5)
    bottle(c, x + 22, y - 76); bottle(c, x + 40, y - 76, "8a5a2c", 24)
    c.shape(rect(x + 66, y - 95, 17, 19), "9c7443", ink=2, wob=.3, cyl=.3)      # chope
    c.puffs([(x + 69, y - 97, 5), (x + 76, y - 99, 6), (x + 82, y - 96, 4)], "f3e6c8", ink=1.2, rim=0)
    c.shape([(x + 100, y - 80), (x + 158, y - 84), (x + 162, y - 77), (x + 102, y - 74)], "ead6a4", ink=1.8, wob=.3)
    c.line([(x + 112, y - 79), (x + 134, y - 80), (x + 148, y - 80)], 1.3, .6)
    c.shape(rect(x + 90, y - 100, 7, 24), "f0e4c4", ink=1.6, wob=.2)            # bougie


def gundeck():
    W = 4000
    c = Canvas(W, 720, 23)
    y, row = -10, 0
    while y < FLOOR:
        x = -c.r.uniform(0, 500)
        while x < W:
            w = c.r.uniform(360, 680)
            plank(c, x, y, w, 45, mix("966a43", "74503a", row / 10), ink=1.6)
            x += w
        y += 44
        row += 1
    c.haze("5c4a4c", .2, FLOOR)
    ports = [330, 790, 1250, 1900, 2360, 3010, 3390]
    for x in ports:
        port(c, x, 262)
    c.shape(rect(-10, 396, W + 20, 40), "6b4529", ink=3, streak=.15, rim=.4)      # serre-gouttière
    floor(c, "b07c4c")
    beam(c, -20, -10, W + 40, 52, "5e3c24")
    for x in range(100, W, 230):                 # barrots
        c.shape(rect(x - 24, 22, 50, 38), "7b5030", ink=2.8, streak=.1, rim=.45)
    # détails muraux
    for i in range(4):
        cutlass(c, 1530 + i * 40, 215, 100)
    c.shape(rect(1510, 236, 176, 13), "6b4327", ink=2.4, rim=.4)
    cloth_flag(c, 2590, 120, 190, 176, "33303a")
    c.shape(rect(2578, 112, 214, 11), "7d5232", ink=2.4, rim=.4)
    c.shape([(1050, 176), (1160, 170), (1164, 256), (1106, 262), (1052, 256)], "e3cc98", ink=2.2, blot=.14)   # avis cloué
    for k in range(4):
        c.line([(1064, 194 + k * 15), (1108, 192 + k * 15), (1148 - k * 9, 191 + k * 15)], 1.8, .6)
    for x in (560, 1020, 1480, 2130, 2570, 3200, 3620):
        post(c, x - 21, 42, "7a4d2e", 46)
    hammock(c, 1500, 1720, 66, "bfa87c")

    barrel(c, 90, 450); keg(c, 160, 450, 28); coil(c, 220, 453, 34)
    for x in ports:
        cannon(c, x)
    balls(c, 470, 453); balls(c, 1390, 453); balls(c, 2500, 453); balls(c, 3510, 453)
    c.shadow(655, 452, 50, 9, .5)                # seau et écouvillon
    c.shape([(628, 410), (682, 410), (676, 452), (634, 452)], "8a5730", ink=2.6, cyl=.3)
    c.shape(rect(629, 422, 52, 7), IRON, ink=1.7)
    table(c, 1580)
    barrel(c, 1780, 452, 32, 80)
    keg(c, 910, 451, 27); keg(c, 964, 451, 27); keg(c, 937, 405, 27)
    sack(c, 2050, 453)
    barrel(c, 2640, 450, 38, 100); crate(c, 2700, 451, 128, 98); bottle(c, 2740, 350)
    coil(c, 2880, 453); barrel(c, 3140, 453, 32, 80)
    c.shape(rect(3690, -8, 200, 70), "f6d79a", ink=3.4, rim=0)
    stairs(c, 3718, 66, 448, 132, 10, "8a5a36", 24)
    crate(c, 3895, 450, 90, 76)

    lamps = [(560, 170), (1100, 122), (1785, 165), (2130, 170), (2910, 150), (3200, 170)]
    c.light("9c93a0", [(x, y, 420, "ffb566", .75) for x, y in lamps] + [(x, 262, 330, "cfe0d8", .42) for x in ports]
            + [(x - 120, 560, 330, "f3d6a0", .32) for x in ports] + [(3790, 70, 560, "ffe2ae", .85)])
    for x in ports:
        c.beam([(x - 52, 212), (x + 52, 212), (x - 60, 640), (x - 250, 640)], "ffd08a", .2)
    c.beam([(3700, 50), (3880, 50), (3850, 570), (3590, 570)], "ffc67a", .28)
    for x, y in lamps:
        lantern(c, x, y, 42 if x not in (560, 2130, 3200) else y - 44)
    return c


# --- 3. le pont -----------------------------------------------------------------
def cloud(c, x, y, s, color, under):
    base = [(x + i * 34 * s + c.r.uniform(-8, 8), y - math.sin(math.pi * (i + .5) / 8) * 34 * s * c.r.uniform(.6, 1.2),
             c.r.uniform(24, 42) * s) for i in range(8)]
    c.puffs([(a + 5, b + 11 * s, r) for a, b, r in base], under, rim=0, pool=.08)
    c.puffs([(a, b, r * .93) for a, b, r in base], color, rim=.2, pool=.12, ly=.35, blot=.08)
    c.puffs([(a - 7 * s, b - 8 * s, r * .55) for a, b, r in base[1:-1]], mix(color, "fff6dc", .6), rim=0, pool=.05, alpha=.75)


def mast(c, x, sail):
    for s in (-1, 1):                            # haubans et enfléchures
        feet = [x + s * q for q in (150, 190, 230, 268)]
        tops = [x + s * q for q in (14, 18, 22, 26)]
        for t in range(1, 11):
            y = 330 - t * 32
            k = (330 - y) / 360
            a, b = feet[0] + (tops[0] - feet[0]) * k, feet[-1] + (tops[-1] - feet[-1]) * k
            c.rope(curve([(a, y), ((a + b) / 2, y + 4), (b, y)]), 1.8, "8a6a42", False, 1.)
        for f, t in zip(feet, tops):
            c.rope([(f, 330), (t, -30)], 3, "6b4c30", False, 1.3)
            c.shape(oval(f, 326, 7, 8, 14), "4a3020", ink=2, wob=0, rim=.4)
    c.shadow(x + 26, FLOOR + 12, 74, 15, .6)
    c.shape([(x - 23, -10), (x + 23, -10), (x + 28, FLOOR + 12), (x - 28, FLOOR + 12)], "8d5b35", ink=3.4, cyl=.4, streak=.14, way="v", rim=.3)
    for y in (120, 250, 372):
        c.shape(rect(x - 30, y, 60, 15), IRON, ink=2.3, cyl=.4, rim=.4)
    for i in range(5):
        c.rope(curve([(x - 29, 292 + i * 8), (x, 297 + i * 8), (x + 29, 292 + i * 8)]), 6.5, "b8935f", False)
    c.shape(rect(x - 35, FLOOR - 12, 70, 26), "6b4327", ink=3, cyl=.3, rim=.4)
    if sail:                                     # bas de voile gonflé, sous la vergue
        L = 300
        bottom = curve([(x + L, 96), (x + L * .5, 132), (x, 142), (x - L * .5, 132), (x - L, 96)])
        c.shape([(x - L + 12, -10), (x + L - 12, -10), *bottom], "ead7ac", ink=3, streak=.07, way="v", blot=.12, ly=-.18, pool=.2)
        for k in (-.66, -.33, 0, .33, .66):
            c.line(curve([(x + k * L * .95, -8), (x + k * L * 1.03, 60), (x + k * L, 134 - 34 * k * k)]), 1.5, .5)
        c.shape(rect(x - 100, 30, 62, 50), "d2b27c", ink=1.9, rim=0, streak=.1)     # pièce cousue
        for q in range(5):
            c.line([(x - 104, 36 + q * 10), (x - 95, 36 + q * 10)], 1.3, .8, 0, False)
        for s in (-1, 1):
            c.rope(curve([(x + s * L, 96), (x + s * L * .96, 200), (x + s * L * .84, 322)]), 3.4, "b08a58", False, 1.4)


def deck():
    W = 4600
    c = Canvas(W, 720, 37)
    stops = [(0, "5f8a94"), (90, "8fa79b"), (170, "dcc296"), (240, "f1b878"), (300, "ee9a62")]

    def sky(x, y):
        for (a, p), (b, q) in zip(stops, stops[1:]):
            if y <= b:
                return mix(p, q, max(0, (y - a) / (b - a)))
        return rgb(stops[-1][1])
    c.strokes((0, 0, W, 300), sky, 15000, 95, 17)
    sun = 2360
    for r, a in ((150, .16), (105, .22), (72, .3)):
        c.shape(oval(sun, 236, r, r, 40), "ffe3a0", ink=0, wob=0, rim=0, pool=0, alpha=a)
    c.shape(oval(sun, 236, 46, 46, 40), "fff0c0", ink=0, wob=.5, rim=0, pool=.05)
    for x, y, s in ((40, 150, 1.), (520, 215, .7), (930, 130, 1.2), (1500, 205, .8), (1900, 120, 1.), (2560, 170, 1.1),
                    (3050, 215, .7), (3280, 130, 1.25), (3720, 200, .8)):
        cloud(c, x, y, s, mix("f3d3a2", "e9e0cc", max(0, (190 - y) / 90)), "c98a6c")
    for x, w, h in ((180, 420, 60), (1330, 300, 40), (2900, 520, 74)):              # îles
        c.shape([(x, 292), *curve([(x, 290), (x + w * .2, 290 - h * .5), (x + w * .42, 290 - h), (x + w * .6, 290 - h * .6),
                                   (x + w * .8, 290 - h * .45), (x + w, 290)]), (x + w, 292)], "7f8a8c", ink=1.6, ink_a=.5, blot=.14, rim=.25)
    # navire au loin
    x = 830
    c.shape(curve([(x - 58, 268), (x - 40, 290), (x + 46, 290), (x + 64, 262)]) + [(x + 30, 272), (x - 30, 272)], "6d5450", ink=1.7, ink_a=.7)
    for a, h in ((-26, 58), (4, 74), (34, 56)):
        c.line([(x + a, 272), (x + a, 272 - h)], 2, .7, 0, False)
        for k in (.32, .7):
            q = 15 * (1.25 - k * .5)
            yy = 272 - h * k
            c.shape(curve([(x + a - q, yy - 9), (x + a, yy - 11), (x + a + q, yy - 9), (x + a + q + 4, yy + 9), (x + a, yy + 5), (x + a - q + 3, yy + 9)], 5, True),
                    "d9bd92", ink=1.4, ink_a=.7, wob=.2)

    def sea(x, y):
        k = (y - 285) / 145
        b = mix(mix("8aa79a", "3d7f8a", min(1, k * 1.8)), "245563", max(0, k * 1.2 - .3))
        near = math.exp(-((x - sun) / (60 + 200 * k)) ** 2)
        return mix(b, "ffd890", near * .75 * c.r.random())
    c.strokes((0, 287, W, FLOOR), sea, 9000, 60, 6, .03)
    for _ in range(170):                         # crêtes
        y = 292 + 110 * c.r.random() ** 1.3
        k, x = (y - 285) / 145, c.r.uniform(0, W)
        L = 14 + 46 * k
        c.shape(curve([(x, y), (x + L * .5, y - 5 * k - 1), (x + L, y), (x + L * .5, y - 1.5 * k)], 6, True), "d7e6d2", ink=0, wob=.2, rim=0, pool=0, alpha=.7)
    for x, y in ((420, 90), (470, 74), (1240, 150), (2060, 84), (2120, 104), (2780, 92), (3560, 90)):   # mouettes
        c.line(curve([(x - 16, y - 5), (x - 7, y - 9), (x, y), (x + 8, y - 10), (x + 18, y - 6)], 5), 2.6, .8, .2)

    floor(c, "bd8752")
    # bastingage
    for x in range(-10, W, 52):
        c.shape([*curve([(x + 13, 342), (x + 8, 358), (x + 15, 378), (x + 6, 402), (x + 13, 424)], 7),
                 *curve([(x + 27, 424), (x + 34, 402), (x + 25, 378), (x + 32, 358), (x + 27, 342)], 7)], "a26b3d", ink=2.3, cyl=.35, wob=.3)
    for x in range(200, W, 416):
        c.shape(rect(x, 316, 34, 122), "8a5730", ink=2.9, cyl=.25, streak=.1, way="v", rim=.35)
        c.shape(rect(x - 5, 306, 44, 14), "b07a48", ink=2.7, rim=.5)
    c.shape(rect(-10, 422, W + 20, 17), "7d4f2e", ink=2.9, streak=.15, rim=.45)
    c.shape(rect(-10, 324, W + 20, 20), "b57f4b", ink=3.1, streak=.15, rim=.6)
    for x in range(256, W, 416):                 # drisses lovées sur les cabillots
        c.rope(curve([(x + 60, 336), (x + 52, 372), (x + 62, 394), (x + 74, 372), (x + 66, 336)]), 5, "c39c66", False)

    mast(c, 640, True); mast(c, 1800, True); mast(c, 2980, True)
    coil(c, 330, 453); barrel(c, 470, 450); barrel(c, 90, 451, 38, 98); keg(c, 160, 452, 28)
    crate(c, 940, 450, 128, 100); crate(c, 1074, 453, 92, 72, "845633"); sack(c, 1002, 351, 70, 54)
    coil(c, 1250, 453, 44); balls(c, 1420, 453); barrel(c, 1530, 451); barrel(c, 1606, 453, 32, 82)
    sack(c, 2010, 453, 84, 64); sack(c, 2084, 455, 74, 56, "a08a62"); crate(c, 2200, 450, 116, 92)
    keg(c, 2480, 452, 29); keg(c, 2538, 452, 29); keg(c, 2509, 403, 29); coil(c, 2660, 453)
    crate(c, 3190, 450, 110, 90, "845633"); barrel(c, 3360, 451, 38, 100); balls(c, 3490, 453); coil(c, 3640, 453, 36)

    # dunette du capitaine, au bout du niveau
    X = 3850
    c.shadow(X + 10, 330, 60, 230, .35)
    for i in range(7):
        plank(c, X, 150 + i * 41, W - X + 20, 42, "a5653c", ink=1.9)
    c.shape(rect(X, 170, 26, 272), "7d4f2e", ink=3, streak=.1, way="v", rim=.4)
    for i, x in enumerate((X + 70, X + 560)):    # fenêtres à croisillons
        c.shape(rect(x - 12, 212, 144, 122), "6b4327", ink=3, rim=.4)
        c.shape(curve([(x, 322), (x, 240), (x + 60, 218), (x + 120, 240), (x + 120, 322)]), "ffcf72", ink=2.5, pool=.12, ly=-.1)
        for k in (30, 60, 90):
            c.line([(x + k, 224), (x + k, 322)], 2.6, 1, .4, False)
        for k in (256, 289):
            c.line([(x, k), (x + 120, k)], 2.6, 1, .4, False)
        c.shape(rect(x - 20, 330, 160, 14), "c4934a", ink=2.6, rim=.5)
    D = X + 300                                  # porte
    c.shape(rect(D - 18, 196, 176, 248), "6b4327", ink=3.2, rim=.4)
    for i in range(4):
        plank(c, D + i * 35, 214, 36, 228, "7a3f2c", way="v")
    for y in (250, 380):
        c.shape(rect(D, y, 92, 13), "c4934a", ink=2.2, rim=.5)
    c.shape(oval(D + 120, 330, 9, 9, 16), "d8a845", ink=2.4, wob=0, rim=.6)
    k = D + 70                                   # emblème : tête de blaireau dorée
    c.shape(oval(k, 180, 46, 34), "c4934a", ink=3, rim=.5)
    c.shape(curve([(k - 24, 168), (k, 156), (k + 24, 168), (k + 11, 192), (k, 204), (k - 11, 192)], 6, True), "f0e2bf", ink=2.2, wob=.3)
    for s in (-1, 1):
        c.shape(curve([(k + s * 5, 160), (k + s * 18, 168), (k + s * 5, 196)], 5, True), "2f2523", ink=0, wob=0, rim=0)
    c.shape(oval(k, 203, 4, 3, 10), "1d1514", ink=0, wob=0)
    c.shape(rect(X - 24, 138, W - X + 40, 22), "c08850", ink=3.2, streak=.12, rim=.6)
    for x in range(X, W, 48):                    # balustrade haute
        c.shape(curve([(x + 6, 138), (x + 2, 112), (x + 9, 88)], 7) + curve([(x + 18, 88), (x + 25, 112), (x + 20, 138)], 7), "a26b3d", ink=2.2, cyl=.35, wob=.3)
    c.shape(rect(X - 18, 76, W - X + 30, 15), "b57f4b", ink=3, streak=.12, rim=.6)
    q = X + 470                                  # barre à roue
    for i in range(8):
        a = math.pi * i / 4 + .2
        c.rope([(q + 8 * math.cos(a), 52 + 8 * math.sin(a)), (q + 50 * math.cos(a), 52 + 50 * math.sin(a))], 5, "9c6338", False, 1.8)
    c.rope(oval(q, 52, 36, 36, 32) + [(q + 36, 52)], 8, "9c6338", False, 2)
    c.shape(oval(q, 52, 10, 10, 16), "d8a845", ink=2.4, wob=0, rim=.6)

    lamps = [(X + 250, 262), (X + 506, 262)]
    c.light("f2e6dc", [(sun, 300, 1300, "ffb264", .22)] + [(x, y, 260, "ffb765", .4) for x, y in lamps])
    for x, y in lamps:
        lantern(c, x, y, None, .9)
    return c


# --- objets du jeu --------------------------------------------------------------
def props():
    """Trois cases de 160 x 140, posées en (80, 130) : tonneau, débris, ration."""
    c = Canvas(480, 140, 5)
    c.col[:] = rgb("8a5730")
    # tonneau cassable : bois clair et marque rouge, pour le distinguer du décor
    barrel(c, 80, 126, 38, 98, "d39a58")
    for s in (-1, 1):
        c.shape([(80 - s * 15 - 4, 64), (80 - s * 15 + 5, 62), (80 + s * 15 + 4, 91), (80 + s * 15 - 5, 93)], "c8402f", ink=1.7, wob=.7, rim=.3)
    # débris : douelles éclatées et cercle tordu
    for x, y, w, h, t in ((178, 116, 62, 13, -.16), (262, 118, 52, 13, .2), (196, 126, 88, 12, .04)):
        c.shape([(x, y - 4), (x + w * .5, y - 5 + w * .5 * t), (x + w - 5, y - 5 + w * t), (x + w + 3, y + w * t), (x + w - 7, y + h * .5 + w * t),
                 (x + w - 1, y + h - 4 + w * t), (x + w * .5, y + h - 4 + w * .5 * t), (x + 5, y + h - 4), (x - 5, y + h * .3)],
                "d39a58", ink=2.3, streak=.14, rim=.45)
        c.line([(x + 9, y + 3 + 9 * t), (x + w * .7, y + 2 + w * .7 * t)], 1.3, .6)
    c.rope(curve([(292, 104), (306, 112), (298, 125), (280, 128)]), 5, IRON, False, 1.7)
    # ration : jambon sur l'os
    c.shape(curve([(424, 101), (440, 90), (443, 82), (451, 84), (452, 91), (459, 94), (456, 102), (447, 101), (432, 111)], 5, True),
            "f1e3c2", ink=2.4, wob=.3, rim=.4)
    c.shape(curve([(362, 108), (368, 88), (390, 77), (414, 84), (433, 100), (430, 112), (408, 124), (378, 126)], 6, True),
            "c2643a", ink=2.9, wob=.5, blot=.16, ly=.4, rim=.5)
    c.shape(curve([(364, 109), (370, 94), (383, 93), (390, 107), (383, 121), (371, 121)], 5, True), "eda184", ink=2, wob=.4, rim=.3)
    c.shape(oval(377, 107, 5, 6, 14), "f1e3c2", ink=1.7, wob=.2)
    c.line(curve([(396, 90), (408, 92), (419, 100)]), 1.8, .6)
    c.line(curve([(399, 103), (409, 105), (416, 111)]), 1.8, .6)
    return c


SCENES = {"hold": hold, "gundeck": gundeck, "deck": deck, "props": props}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or SCENES:
        path = (OUT.parent if name == "props" else OUT) / f"{name}.png"
        SCENES[name]().finish(path, brush=2 if name == "props" else 3, cutout=name == "props")
        print("peint :", path)
