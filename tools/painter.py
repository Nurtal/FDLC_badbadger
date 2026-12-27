"""Petit moteur de peinture (numpy + Pillow) pour les décors.

Deux couches : la couleur, passée à la fin dans un filtre de Kuwahara qui donne
la touche de pinceau, et l'encre, gardée nette par-dessus. Lumière en haut à gauche.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = np.array([40, 23, 17], np.float32)
SHADE = np.array([44, 34, 52], np.float32)   # les ombres tirent vers le violet
S = 3                                        # suréchantillonnage des masques
N = 1024                                     # côté des textures de bruit


def _noise(rng, cells):
    out = np.zeros((N, N), np.float32)
    for (cx, cy), amp in cells:
        g = rng.random((cy, cx)).astype(np.float32)
        g = np.pad(g, 2, mode="wrap")
        im = Image.fromarray(g, "F").resize((N * (cx + 4) // cx, N * (cy + 4) // cy), Image.BICUBIC)
        ox, oy = 2 * N // cx, 2 * N // cy
        out += amp * np.asarray(im)[oy:oy + N, ox:ox + N]
    out -= out.mean()
    return out / (2 * out.std())


def rgb(c):
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return np.array(c, np.float32)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def curve(pts, step=10, closed=False):
    """Catmull-Rom échantillonnée."""
    p = [np.array(q, float) for q in pts]
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n - 1)]
        k = max(2, int(np.hypot(*(c - b)) / step))
        for j in range(k):
            t = j / k
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                   + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed:
        out.append(tuple(p[-1]))
    return out


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def oval(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


class Canvas:
    def __init__(self, w, h, seed):
        self.w, self.h = w, h
        self.col = np.zeros((h, w, 3), np.float32)
        self.ink = np.zeros((h, w), np.float32)
        self.cover = np.zeros((h, w), np.float32)   # zone peinte, pour les objets détourés
        self.r = random.Random(seed)
        g = np.random.default_rng(seed)
        self.blot = _noise(g, [((8, 8), 1), ((19, 19), .7), ((47, 47), .4)])
        self.hor = _noise(g, [((6, 128), 1), ((14, 300), .8)])
        self.ver = self.hor.T.copy()
        self.grain = _noise(g, [((512, 512), 1), ((256, 256), .7)])

    # --- masques -------------------------------------------------------------
    def _box(self, xs, ys, m):
        x0, y0 = max(int(min(xs) - m), 0), max(int(min(ys) - m), 0)
        x1, y1 = min(int(max(xs) + m) + 1, self.w), min(int(max(ys) + m) + 1, self.h)
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def _mask(self, box, draw):
        x0, y0, x1, y1 = box
        im = Image.new("L", ((x1 - x0) * S, (y1 - y0) * S))
        draw(ImageDraw.Draw(im), lambda p: ((p[0] - x0) * S, (p[1] - y0) * S))
        return np.asarray(im.reduce(S), np.float32) / 255

    def _wobble(self, pts, amp, closed):
        """Rend les droites un peu tremblées, comme à la main."""
        out, seq = [], list(pts) + ([pts[0]] if closed else [])
        ph = [self.r.uniform(0, 6.3) for _ in range(4)]
        d = 0.0
        for a, b in zip(seq, seq[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(L / 16))
            for j in range(k):
                t, s = j / k, d + L * j / k
                out.append((a[0] + (b[0] - a[0]) * t + amp * (math.sin(s / 23 + ph[0]) + .6 * math.sin(s / 9 + ph[1])),
                            a[1] + (b[1] - a[1]) * t + amp * (math.sin(s / 27 + ph[2]) + .6 * math.sin(s / 11 + ph[3]))))
            d += L
        if not closed:
            out.append(tuple(seq[-1]))
        return out

    def _stroke(self, box, pts, width, closed=False, taper=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        ph = self.r.uniform(0, 6.3)
        n = len(seq)

        def draw(d, T):
            for i, (a, b) in enumerate(zip(seq, seq[1:])):
                w = width * (1 + .32 * math.sin(i * .55 + ph))
                if taper:
                    w *= .25 + .9 * math.sin(math.pi * (i + .5) / n)
                w = max(w, .5) * S
                A, B = T(a), T(b)
                d.line([A, B], 255, max(1, round(w)))
                d.ellipse([B[0] - w / 2, B[1] - w / 2, B[0] + w / 2, B[1] + w / 2], 255)
        return self._mask(box, draw)

    @staticmethod
    def _tex(tile, box, ox, oy):
        x0, y0, x1, y1 = box
        return tile[np.ix_((np.arange(y0, y1) + oy) % N, (np.arange(x0, x1) + ox) % N)]

    # --- peinture ------------------------------------------------------------
    def _fill(self, box, m, color, lx=.12, ly=.22, cyl=0., blot=.10, streak=0., way="h",
              pool=.22, rim=.22, alpha=1., ink_hide=True):
        x0, y0, x1, y1 = box
        ox, oy = self.r.randrange(N), self.r.randrange(N)
        u = np.linspace(0, 1, x1 - x0, dtype=np.float32)[None]
        v = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None]
        k = 1 + lx * (.5 - u) + ly * (.5 - v) + blot * self._tex(self.blot, box, ox, oy)
        if cyl:
            k = k + cyl * (np.cos((u - .33) * math.pi * 1.15) - .55)
        if streak:
            k = k + streak * self._tex(self.hor if way == "h" else self.ver, box, ox, oy)
        im = Image.fromarray((m * 255).astype(np.uint8))
        if pool:
            soft = np.asarray(im.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
            k = k - pool * np.clip(1 - soft, 0, 1) * 1.3
        if rim:
            off = m.copy()                       # pas de liseré au bord du tableau
            off[3:, 3:] = m[:-3, :-3]
            k = k + rim * np.clip(m - off, 0, 1)
        k = np.clip(k, .15, 1.6)[..., None]
        base = rgb(color)
        c = np.where(k < 1, base * k + SHADE * (1 - k) * .55, base + (rgb((255, 236, 190)) - base) * (k - 1) * .75)
        a = (m * alpha)[..., None]
        win = np.s_[y0:y1, x0:x1]
        self.col[win] = self.col[win] * (1 - a) + c * a
        self.cover[win] = np.maximum(self.cover[win], m * alpha)
        if ink_hide:
            self.ink[win] *= 1 - m * alpha

    def _ink(self, box, m, a=1.):
        x0, y0, x1, y1 = box
        self.ink[y0:y1, x0:x1] = np.maximum(self.ink[y0:y1, x0:x1], m * a)

    def shape(self, pts, color, ink=2.4, wob=1., ink_a=1., **kw):
        pts = self._wobble(pts, wob, True)
        box = self._box([p[0] for p in pts], [p[1] for p in pts], 4)
        if not box:
            return
        m = self._mask(box, lambda d, T: d.polygon([T(p) for p in pts], 255))
        self._fill(box, m, color, **kw)
        if ink:
            self._ink(box, self._stroke(box, pts, ink, True), ink_a)

    def puffs(self, circles, color, ink=0, ink_a=1., **kw):
        """Union de cercles : nuages, feuillages, fumée."""
        box = self._box([c[0] + s * c[2] for c in circles for s in (-1, 1)],
                        [c[1] + s * c[2] * .8 for c in circles for s in (-1, 1)], 5)
        if not box:
            return

        def disks(g):
            def draw(d, T):
                for x, y, r in circles:
                    a, b = T((x - r - g, y - r * .8 - g)), T((x + r + g, y + r * .8 + g))
                    if b[0] > a[0] and b[1] > a[1]:
                        d.ellipse([*a, *b], 255)
            return draw
        m = self._mask(box, disks(0))
        self._fill(box, m, color, **kw)
        if ink:
            self._ink(box, np.clip(m - self._mask(box, disks(-ink)), 0, 1), ink_a)

    def line(self, pts, w=2., a=1., wob=.8, taper=True):
        pts = self._wobble(pts, wob, False)
        box = self._box([p[0] for p in pts], [p[1] for p in pts], w + 3)
        if box:
            self._ink(box, self._stroke(box, pts, w, taper=taper), a)

    def rope(self, pts, w, color="b08a58", twist=True, ink=1.6):
        pts = self._wobble(pts, .4, False)
        box = self._box([p[0] for p in pts], [p[1] for p in pts], w + 5)
        if not box:
            return
        state = self.r.getstate()
        big = self._stroke(box, pts, w + 2 * ink)
        self.r.setstate(state)
        small = self._stroke(box, pts, w)
        self._fill(box, big, color, pool=0, rim=.25)
        self._ink(box, np.clip(big - small, 0, 1))
        if twist and w >= 5:
            for a, b in zip(pts[::1], pts[1::1]):
                L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
                for j in range(max(1, int(L / 8))):
                    t = j * 8 / L
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                    q = w * .42
                    self.line([(x - dy * q - dx * 2, y + dx * q - dy * 2), (x + dy * q + dx * 2, y - dx * q + dy * 2)],
                              1.1, .7, 0, False)

    def strokes(self, box, colorfn, n, length, width, tilt=.06):
        """Fond brossé : n touches opaques, couleur donnée par colorfn(x, y)."""
        x0, y0, x1, y1 = box
        for y in range(y0, y1):                  # sous-couche : aucun trou entre les touches
            self.col[y, x0:x1] = colorfn(x0, y)
        im = Image.fromarray(np.clip(self.col[y0:y1, x0:x1], 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for _ in range(n):
            x, y = self.r.uniform(x0 - 20, x1 + 20), self.r.uniform(y0, y1)
            L, w = length * self.r.uniform(.4, 1.3), width * self.r.uniform(.5, 1.3)
            t = self.r.gauss(0, tilt)
            c = np.clip(colorfn(x, y) * self.r.uniform(.94, 1.06), 0, 255)
            f = tuple(int(q) for q in c)
            pts = [(x - x0 + L * (s - .5), y - y0 + L * (s - .5) * t + 3 * math.sin(s * 3)) for s in (0, .33, .66, 1)]
            d.line(pts, f, max(1, int(w)), joint="curve")
        self.col[y0:y1, x0:x1] = np.asarray(im, np.float32)

    # --- lumière -------------------------------------------------------------
    def shadow(self, cx, cy, rx, ry, a=.5):
        box = self._box([cx - rx, cx + rx], [cy - ry, cy + ry], 2)
        if not box:
            return
        x0, y0, x1, y1 = box
        Y, X = np.ogrid[y0:y1, x0:x1]
        d = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
        k = (a * np.clip(1.25 * (1 - d), 0, 1)).astype(np.float32)[..., None]
        self.col[y0:y1, x0:x1] = self.col[y0:y1, x0:x1] * (1 - k) + SHADE * .5 * k

    def band(self, y0, y1, a0, a1):
        """Assombrit une bande horizontale, de a0 (haut) à a1 (bas)."""
        k = np.linspace(a0, a1, y1 - y0, dtype=np.float32)[:, None, None]
        self.col[y0:y1] = self.col[y0:y1] * (1 - k) + SHADE * .5 * k

    def haze(self, color, a, y1=None):
        self.col[:y1] = self.col[:y1] * (1 - a) + rgb(color) * a
        self.ink[:y1] *= 1 - a

    def light(self, ambient, lamps):
        """lamps : (x, y, rayon, couleur, force). Multiplie la couleur en place."""
        L = np.empty_like(self.col)
        L[:] = rgb(ambient) / 255
        X = np.arange(self.w, dtype=np.float32)[None]
        Y = np.arange(self.h, dtype=np.float32)[:, None]
        for x, y, r, color, f in lamps:
            a, b = max(int(x - r), 0), min(int(x + r), self.w)
            if b <= a:
                continue
            box = (a, 0, b, self.h)
            d = np.sqrt((X[:, a:b] - x) ** 2 + ((Y - y) * 1.05) ** 2) / r
            d = d + .05 * self._tex(self.blot, box, int(x), 0)   # bord brossé
            L[:, a:b] += (np.clip(1 - d, 0, 1) ** 1.6)[..., None] * rgb(color) / 255 * f
        self.col *= L

    def beam(self, pts, color, a):
        """Rai de lumière translucide, plus fort en haut."""
        box = self._box([p[0] for p in pts], [p[1] for p in pts], 48)
        if not box:
            return
        x0, y0, x1, y1 = box
        m = self._mask(box, lambda d, T: d.polygon([T(p) for p in pts], 255))
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(16)), np.float32) / 255
        m *= np.linspace(1, 0, y1 - y0, dtype=np.float32)[:, None] * (1 + .25 * self._tex(self.ver, box, 0, 0))
        k = np.clip(m * a, 0, 1)[..., None]
        self.col[y0:y1, x0:x1] += (rgb(color) - self.col[y0:y1, x0:x1] * .5) * k

    # --- sortie --------------------------------------------------------------
    def finish(self, path, brush=3, cutout=False):
        self.render(brush, cutout).save(path, optimize=True)

    def render(self, brush=3, cutout=False):
        """cutout : fond transparent, seuls les objets peints restent (sans leurs ombres)."""
        out = np.empty((self.h, self.w, 3), np.uint8)
        pad = 2 * brush
        for x in range(0, self.w, 600):           # par bandes : peu de mémoire
            a, b = max(x - pad, 0), min(x + 600 + pad, self.w)
            c = kuwahara(np.clip(self.col[:, a:b], 0, 255), brush)
            box = (a, 0, b, self.h)
            c = c * (1 + .022 * self._tex(self.grain, box, 0, 0) + .03 * self._tex(self.blot, box, 77, 5))[..., None]
            k = (np.clip(self.ink[:, a:b], 0, 1) * .92)[..., None]
            c = c * (1 - k) + INK * k
            e = min(x + 600, self.w)
            out[:, x:e] = np.clip(c[:, x - a:e - a], 0, 255)
        im = Image.fromarray(out)
        if cutout:
            a = np.clip(np.maximum(self.cover, self.ink), 0, 1)
            im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
        return im


def kuwahara(c, r):
    h, w = c.shape[:2]
    p = np.pad(c, ((r + 1, r), (r + 1, r), (0, 0)), mode="edge").astype(np.float64)
    g = p.mean(2)
    n = (r + 1) ** 2

    def box(a):
        s = a.cumsum(0).cumsum(1)
        k = r + 1
        return s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]
    # box()[i, j] couvre les pixels i+1..i+r+1 de p, soit i-r..i de c
    m, v, q = box(p) / n, None, box(g) / n
    v = box(g * g) / n - q * q
    best = np.full((h, w), np.inf)
    out = np.zeros((h, w, 3), np.float32)
    for dy in (0, r):
        for dx in (0, r):
            vv = v[dy:dy + h, dx:dx + w]
            sel = vv < best
            best = np.where(sel, vv, best)
            out[sel] = m[dy:dy + h, dx:dx + w][sel]
    return out
