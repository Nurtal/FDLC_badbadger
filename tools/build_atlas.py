#!/usr/bin/env python3
"""Découpe les planches de data/ en un atlas transparent + métadonnées.

    python3 tools/build_atlas.py      (numpy + Pillow, quelques secondes, un cœur)

Sorties : assets/badger.png et assets/badger.json, lus par game/atlas.gd.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHEETS = {  # nom de fichier -> facteur d'échelle pour aligner les deux planches
    "A": ("Planche d’animations du pirate blaireau.png", 1.0),
    "B": ("Planche de sprites d’un pirate blaireau-2.png", 1.12),
}
# nom: (planche, (x0, x1, y0, y1) contenant les centres des poses,
#       poses gardées de gauche à droite, images/s, boucle, options)
# "flat" : corps au sol, on ne retire pas les zones claires internes (chemise,
# museau). "ball" : idem, pose 2 seule. Toutes les poses sont ramenées au sol.
ANIMS = {
    "idle":    ("A", (350, 930, 60, 270), [0, 1, 2], 3, True, ""),
    # pose 2 écartée : seule pose armée de la marche, et lame trouée
    "walk":    ("A", (935, 1536, 60, 270), [0, 1, 3], 6, True, ""),
    "run":     ("A", (0, 605, 380, 560), [0, 1, 2, 3], 10, True, ""),
    "jump":    ("A", (606, 1015, 360, 560), [0, 1, 2], 6, False, ""),
    # pose 2 écartée : la traînée de lame, claire, mange le corps
    "slash":   ("A", (1020, 1536, 360, 560), [0, 1, 3], 10, False, ""),
    "thrust":  ("A", (0, 765, 630, 800), [0, 1, 2, 3], 11, False, ""),
    "hurt":    ("A", (770, 1090, 630, 810), [0, 1], 6, False, ""),
    "die":     ("A", (1100, 1536, 660, 800), [0, 1], 3, False, "flat"),
    # pose 2 écartée : lame effacée par le détourage
    "block":   ("A", (0, 465, 845, 1005), [0, 1], 6, False, ""),
    "roll":    ("A", (480, 1070, 865, 1005), [0, 1, 2, 3], 10, False, "ball"),
    "taunt":   ("A", (1100, 1536, 845, 1010), [0, 1], 3, True, ""),
    "combo":   ("B", (0, 850, 350, 515), [0, 1, 2, 3, 4], 11, False, ""),
    "heavy":   ("B", (890, 1536, 310, 515), [0, 1, 2, 3], 7, False, ""),
    "turn":    ("B", (30, 520, 815, 990), [0, 1, 2, 3], 6, False, ""),
    # pose 1 écartée : lame effacée par le détourage
    "victory": ("B", (1140, 1536, 795, 995), [0], 2, True, ""),
}
MIN_POSE = 3000      # pixels ; en dessous : texte, poussière, étoiles
MIN_HOLE = 60        # zone claire entre les jambes
ATLAS_W = 2048
PAD = 2


def label(mask):
    """Composantes connexes : segments horizontaux + union-find (sans scipy)."""
    h, w = mask.shape
    d = np.diff(np.pad(mask.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    ys, xs = np.nonzero(d == 1)
    _, xe = np.nonzero(d == -1)
    parent = list(range(len(ys)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first = np.searchsorted(ys, np.arange(h + 1)).tolist()
    s, e = xs.tolist(), xe.tolist()
    for y in range(1, h):
        i, iend, j, jend = first[y - 1], first[y], first[y], first[y + 1]
        while i < iend and j < jend:
            if s[i] <= e[j] and s[j] <= e[i]:
                a, b = find(i), find(j)
                if a != b:
                    parent[max(a, b)] = min(a, b)
            if e[i] < e[j]:
                i += 1
            else:
                j += 1
    roots = np.array([find(i) for i in range(len(ys))], dtype=np.int64)
    _, ids = np.unique(roots, return_inverse=True)
    out = np.zeros((h, w), np.int32)
    for y, x0, x1, k in zip(ys.tolist(), s, e, ids.tolist()):
        out[y, x0:x1] = k + 1
    return out


def grow(m):
    p = np.pad(m, 1)
    return (p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])


def border_connected(mask):
    lab = label(mask)
    ids = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return np.isin(lab, ids[ids > 0])


def largest(mask):
    lab = label(mask)
    n = np.bincount(lab.ravel())
    n[0] = 0
    return lab == n.argmax()


def load(name):
    rgb = np.asarray(Image.open(ROOT / "data" / name).convert("RGB")).astype(np.float32)
    light = (rgb.min(2) > 105) & (rgb.sum(2) > 480)
    fg = ~border_connected(light)
    lab = label(fg)
    sizes = np.bincount(lab.ravel())
    poses = []
    for k in np.nonzero(sizes >= MIN_POSE)[0]:
        if k == 0:
            continue
        ys, xs = np.nonzero(lab == k)
        poses.append((k, xs.min(), xs.max() + 1, ys.min(), ys.max() + 1))
    return rgb, lab, poses


def cut(rgb, lab, pose, flat):
    """Une pose détourée en RGBA."""
    k, x0, x1, y0, y1 = pose
    m = 3
    x0, y0 = max(x0 - m, 0), max(y0 - m, 0)
    win = np.s_[y0:y1 + m, x0:x1 + m]
    c, fg = rgb[win], lab[win] == k
    h = c.shape[0]
    rows = np.arange(h)[:, None]
    light = (c.min(2) > 105) & (c.sum(2) > 480) & (c[..., 0] - c[..., 2] > 25)  # crème, pas acier
    if not flat:  # fond enfermé entre les jambes
        holes = label(fg & light & (rows > h * 0.72))
        n = np.bincount(holes.ravel())
        n[0] = 0
        fg &= ~np.isin(holes, np.nonzero(n >= MIN_HOLE)[0])
    # ombre beige au sol, atteignable depuis l'extérieur
    tan = (c.sum(2) > 330) & (c[..., 0] - c[..., 2] > 30) & (rows > h - 22)
    fg &= ~border_connected(np.pad(~fg | tan, 1, constant_values=True))[1:-1, 1:-1]
    fg = largest(fg)

    # bord adouci : on retire la part de parchemin des pixels de contour
    paper = np.array([250, 232, 205], np.float32)
    ring = grow(~fg) & grow(fg)
    a = np.clip((paper.mean() - c.mean(2)) / (paper.mean() - 75), 0, 1)
    alpha = np.where(ring, a, fg.astype(np.float32))
    alpha[alpha < 0.12] = 0
    safe = np.maximum(alpha, 0.12)[..., None]
    col = np.where(ring[..., None], (c - (1 - alpha[..., None]) * paper) / safe, c)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    out[alpha == 0] = 0
    ys, xs = np.nonzero(alpha)
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out[box]


def main():
    sheets = {k: (*load(f), s) for k, (f, s) in SHEETS.items()}
    frames, anims = [], {}
    for name, (sheet, (x0, x1, y0, y1), keep, fps, loop, opt) in ANIMS.items():
        rgb, lab, poses, scale = sheets[sheet]
        row = sorted((p for p in poses
                      if x0 <= (p[1] + p[2]) / 2 < x1 and y0 <= (p[3] + p[4]) / 2 < y1),
                     key=lambda p: p[1] + p[2])
        if len(row) <= max(keep):
            raise SystemExit(f"{name}: {len(row)} pose(s) trouvée(s), {max(keep) + 1} attendue(s)")
        cuts = [cut(rgb, lab, row[i], opt == "flat" or (opt == "ball" and i == 2)) for i in keep]
        ids = []
        for px in cuts:
            im = Image.fromarray(px, "RGBA")
            if scale != 1:
                im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
            solid = np.nonzero(np.asarray(im)[..., 3] > 128)[1]
            ids.append(len(frames))
            # ancre = point au sol, sous le corps (la médiane ignore la lame)
            frames.append((im, int(np.median(solid)), im.height))
        anims[name] = {"frames": ids, "fps": fps, "loop": loop}

    # rangement par étagères, plus grandes images d'abord
    x = y = shelf = 0
    rects = [None] * len(frames)
    for i in sorted(range(len(frames)), key=lambda i: -frames[i][0].height):
        im = frames[i][0]
        if x + im.width > ATLAS_W:
            x, y, shelf = 0, y + shelf + PAD, 0
        rects[i] = (x, y)
        x += im.width + PAD
        shelf = max(shelf, im.height)
    atlas = Image.new("RGBA", (ATLAS_W, y + shelf))
    meta = []
    for (im, ax, ay), pos in zip(frames, rects):
        atlas.paste(im, pos)
        meta.append({"x": pos[0], "y": pos[1], "w": im.width, "h": im.height, "ax": ax, "ay": ay})

    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    atlas.save(out / "badger.png", optimize=True)
    text = json.dumps({"image": "badger.png", "size": atlas.size, "frames": meta, "anims": anims})
    (out / "badger.json").write_text(text + "\n")
    print(f"{len(frames)} poses, {len(anims)} animations, atlas {atlas.size}")


if __name__ == "__main__":
    main()
