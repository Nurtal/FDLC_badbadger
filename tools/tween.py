"""Dessins intermédiaires entre deux poses (numpy seul).

On cherche le champ de déplacement u, vu du milieu du mouvement, tel que la pose
A avancée d'un demi-pas et la pose B reculée d'un demi-pas se superposent. Un
intermédiaire est l'une OU l'autre pose déformée, jamais un fondu : le trait
reste net, sans image fantôme.
"""
import numpy as np


def _blur(a, sigma):
    r = max(1, int(sigma * 2.5))
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r, r)
        p = np.pad(a, pad, mode="edge")
        n = a.shape[axis]
        a = sum(w * (p[i:i + n] if axis == 0 else p[:, i:i + n]) for i, w in enumerate(k))
    return a


def warp(img, dx, dy):
    """img lue en (x + dx, y + dy), bilinéaire ; le vide autour vaut 0."""
    h, w = img.shape[:2]
    p = np.pad(img, ((1, 1), (1, 1), (0, 0)))
    x = np.clip(np.arange(w, dtype=np.float32)[None] + dx + 1, 0, w + .999)
    y = np.clip(np.arange(h, dtype=np.float32)[:, None] + dy + 1, 0, h + .999)
    xi, yi = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - xi)[..., None], (y - yi)[..., None]
    return ((p[yi, xi] * (1 - fx) + p[yi, xi + 1] * fx) * (1 - fy)
            + (p[yi + 1, xi] * (1 - fx) + p[yi + 1, xi + 1] * fx) * fy)


def _shrink(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3))


def flow(a, b, steps=(60, 50, 30)):
    """Champ (h, w, 2) entre deux images RGBA prémultipliées, valeurs 0..1."""
    h, w = a.shape[:2]
    fa, fb = (np.dstack([i[..., :3], i[..., 3:] * 1.5]) for i in (a, b))   # la silhouette pèse plus
    u = None
    for k, n in zip((8, 4, 2), steps):
        A, B = _shrink(fa, k), _shrink(fb, k)
        s = A.shape[:2]
        if u is None:
            u = np.zeros((*s, 2), np.float32)
        else:
            u = np.repeat(np.repeat(u, 2, 0), 2, 1) * 2
            u = np.pad(u, ((0, max(0, s[0] - u.shape[0])), (0, max(0, s[1] - u.shape[1])), (0, 0)), mode="edge")[:s[0], :s[1]]
        for _ in range(n):
            p, q = warp(A, -u[..., 0] / 2, -u[..., 1] / 2), warp(B, u[..., 0] / 2, u[..., 1] / 2)
            d = p - q
            gy, gx = np.gradient((p + q) / 2, axis=(0, 1))
            e = (gx * gx + gy * gy).sum(2) + .3 * (d * d).sum(2) + 1e-3
            du = np.stack([(d * gx).sum(2) / e, (d * gy).sum(2) / e], 2)
            u = _blur(u + _blur(du, 1.2), 1.0)
    u = np.repeat(np.repeat(u, 2, 0), 2, 1) * 2
    u = np.pad(u, ((0, h - u.shape[0]), (0, w - u.shape[1]), (0, 0)), mode="edge")
    return _blur(u.astype(np.float32), 2.)


def between(a, b, times):
    u = flow(a, b)
    out = []
    for t in times:
        f = warp(a, -t * u[..., 0], -t * u[..., 1]) if t < .5 else warp(b, (1 - t) * u[..., 0], (1 - t) * u[..., 1])
        f = f + .4 * (f - _blur(f, .7))          # rend le piqué perdu à l'interpolation
        alpha = np.clip(f[..., 3:], 0, 1)
        out.append(np.dstack([np.clip(f[..., :3], 0, alpha), alpha]))
    return out


def breathe(a, foot, phase, lift=3.2, sway=2.2):
    """Respiration : pieds fixes, buste qui monte, plumet et pans qui flottent."""
    h, w = a.shape[:2]
    up = np.clip((foot - np.arange(h, dtype=np.float32)) / foot, 0, 1)[:, None]
    s = np.sin(2 * np.pi * phase)
    late = np.sin(2 * np.pi * (phase - .18))
    rise = up * up * (3 - 2 * up)
    x = (np.arange(w, dtype=np.float32)[None] - w / 2) / (w / 2)
    back = np.clip(-x, 0, 1)
    dx = -sway * late * back * (np.clip(up * 1.6 - .8, 0, 1) + .5 * np.clip(1 - abs(up - .3) * 4, 0, 1))
    return np.clip(warp(a, dx, np.broadcast_to(lift * s * rise, (h, w))), 0, 1)
