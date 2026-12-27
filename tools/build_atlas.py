#!/usr/bin/env python3
"""Découpe les planches de data/ en un atlas transparent + métadonnées.

    python3 tools/build_atlas.py      (numpy + Pillow, une vingtaine de secondes, 3 processus)

Sorties : assets/badger.png et assets/badger.json, lus par game/atlas.gd.
"""
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

from pose import SOURCE, tumble, wield
from stride import stride
from tween import between, breathe

ROOT = Path(__file__).resolve().parent.parent
SHEETS = {  # nom de fichier -> facteur d'échelle pour aligner les deux planches
    "A": ("Planche d’animations du pirate blaireau.png", 1.0),
    "B": ("Planche de sprites d’un pirate blaireau-2.png", 1.12),
}
RATE = 30            # images/s de toutes les animations
# nom: (planche, (x0, x1, y0, y1) contenant les centres des poses,
#       poses gardées de gauche à droite ; (pose, angle) = pose recomposée par
#       pose.py : lame à cet angle, ou corps tourné pour la roulade ; instant de chacune (s), durée (s), mode)
# Entre deux poses, tween.py dessine les intermédiaires. Modes :
#   "loop"   boucle, mouvement régulier     "hit"  départ retenu puis détente
#   "ease"   départ et arrivée amortis      "live" une pose qui respire, en boucle
#   "legs"   buste de la pose et jambes articulées (stride.py), en boucle
#   "raw"    boucle des poses telles quelles (animations pas encore dans le jeu)
# La fenêtre de coup de chaque attaque est dans game/fighter.gd (ATTACKS) :
# garder la même durée ici, et le balayage de la lame (0,1 s) au début de la fenêtre.
ANIMS = {
    # les poses 1 et 2 ont un trait trop différent : la 0 respire
    "idle":    ("A", (350, 930, 60, 270), [0], [0], 1.6, "live"),
    # une seule pose, pour le buste : les jambes sont peintes par stride.py
    "walk":    ("A", (935, 1536, 60, 270), [1], [0], .5333, "legs"),
    "run":     ("A", (0, 605, 380, 560), [0], [0], .3667, "legs"),
    # la dernière pose, accroupie, sert à l'atterrissage (LINKS)
    "jump":    ("A", (606, 1015, 360, 560), [0, 1], [0, .2], .24, "ease"),
    "land":    ("A", (606, 1015, 360, 560), [2], [0], .04, "ease"),
    # pose 2 écartée : la traînée de lame, claire, mange le corps
    "slash":   ("A", (1020, 1536, 360, 560), [0, 1, (3, -80), (3, -25), (3, 25), (3, 45)],
                [0, .06, .1, .1333, .1667, .2], .3, "hit"),
    "thrust":  ("A", (0, 765, 630, 800), [(0, -25), 1, 2, 3], [0, .06, .17, .26], .3636, "hit"),
    "hurt":    ("A", (770, 1090, 630, 810), [0, 1], [.03, .16], .3333, "ease"),
    "die":     ("A", (1100, 1536, 660, 800), [0, 1], [.12, .42], .6667, "hit"),
    # pose 2 écartée : lame effacée par le détourage
    "block":   ("A", (0, 465, 845, 1005), [0, 1], [0, .12], .16, "ease"),
    # la pose 1, ramassée, fait un tour complet ; la 2 (en boule, avec sabre) est écartée
    "roll":    ("A", (480, 1070, 865, 1005), [0, *((1, a) for a in range(20, 336, 45)), 3],
                [0, *(f / 30 for f in range(2, 10)), .3333], .4, "ease"),
    "taunt":   ("A", (1100, 1536, 845, 1010), [0, 1], [0, .33], .6667, "raw"),
    # pose 1 écartée : seule pose sans sabre
    "combo":   ("B", (0, 850, 350, 515), [0, 2, 3, (4, -75), (4, -25), (4, 22), (4, 42)],
                [0, .07, .13, .1667, .2333, .2667, .3], .4545, "hit"),
    # pose 1 écartée : le sabre disparaît entre l'armé et le coup
    "heavy":   ("B", (890, 1536, 310, 515), [0, 2, (3, -85), (3, -25), (3, 20), (3, 38)],
                [0, .15, .2667, .3333, .3667, .4], .5714, "hit"),
    "turn":    ("B", (30, 520, 815, 990), [0, 1, 2, 3], [0, .17, .33, .5], .6667, "raw"),
    # pose 1 écartée : lame effacée par le détourage
    "victory": ("B", (1140, 1536, 795, 995), [0], [0], 1.2, "live"),
}
FLAT = {("die", 0), ("die", 1)}  # corps au sol : garder les zones claires
# Taille de la tête sur chaque dessin (pointe arrière du chapeau - bout du museau, en
# pixels, corrigée quand la tête est tournée). Tout est ramené à HEAD_SIZE.
HEAD_SIZE = 88
HEADS = {
    "idle": {0: 95.6}, "walk": {1: 93.3}, "run": {0: 88.8}, "jump": {0: 81, 1: 80}, "land": {2: 78.5},
    "slash": {0: 77, 1: 77, 3: 84}, "thrust": {0: 80, 1: 84, 2: 82, 3: 78}, "hurt": {0: 85, 1: 84},
    "block": {0: 83, 1: 81.6}, "roll": {0: 81, 1: 81, 3: 78},
    "combo": {0: 87, 2: 83, 3: 89, 4: 92}, "heavy": {0: 86, 2: 86, 3: 86},
}
# Liaisons vers la pose de repos (jouées à l'envers pour en partir).
LINKS = ["walk", "run", "land", "slash", "thrust", "hurt", "block", "roll", "combo", "heavy"]
LINK_TIMES = (.2, .45, .7, .9)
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


EASE = {"loop": lambda t: t, "hit": lambda t: t * t, "ease": lambda t: t * t * (3 - 2 * t)}


def timeline(spec):
    """Images d'une animation : (indice de pose, indice de la suivante, avancement)."""
    *_, keep, times, total, mode = spec
    if mode == "raw":
        return [(i, i, 0.) for i in range(len(keep))]
    out = []
    for f in range(round(total * RATE)):
        now = f / RATE
        i = max((k for k, t in enumerate(times) if t <= now + 1e-6), default=0)
        last = i == len(keep) - 1
        if last and mode != "loop" or now < times[0]:
            out.append((i, i, 0.))
            continue
        end = total if last else times[i + 1]
        t = EASE[mode]((now - times[i]) / (end - times[i]))
        out.append((i, (i + 1) % len(keep), round(t, 3)) if t > .04 else (i, i, 0.))
    return out


def job(args):
    """Les images sont rognées dans le processus fils : quinze fois moins de mémoire à renvoyer."""
    return [trim(a) for a in draw(args)]


def draw(args):
    kind, a, b, times = args
    if kind == "legs":
        return [stride(a, b[0], t, FOOT, b[1]) for t in times]
    if kind == "live":
        return [breathe(a, FOOT[1], t) for t in times]
    return between(a, b, times)


# toile commune : les poses y sont calées sur leur point au sol
STAGE = (260, 430)
FOOT = (200, 250)


def place(px, scale):
    im = Image.fromarray(px, "RGBA")
    if scale != 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    ax = int(np.median(np.nonzero(a[..., 3] > .5)[1]))   # la médiane ignore la lame
    out = np.zeros((*STAGE, 4), np.float32)
    y, x = FOOT[1] - a.shape[0], FOOT[0] - ax
    out[y:y + a.shape[0], x:x + a.shape[1]] = a
    out[..., :3] *= out[..., 3:]
    return out


def zoom(a, k):
    """Agrandit autour du point au sol."""
    m = (1 / k, 0, FOOT[0] * (1 - 1 / k), 0, 1 / k, FOOT[1] * (1 - 1 / k))
    size = (a.shape[1], a.shape[0])
    return np.clip(np.dstack([np.asarray(Image.fromarray(a[..., i]).transform(size, Image.AFFINE, m, Image.BICUBIC))
                              for i in range(4)]), 0, 1)


def trim(a):
    """Image détourée au plus juste, et son point au sol."""
    alpha = a[..., 3]
    ys, xs = np.nonzero(alpha > .02)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    c = a[y0:y1, x0:x1]
    rgb = np.clip(c[..., :3] / np.maximum(c[..., 3:], .02), 0, 1)
    im = Image.fromarray((np.dstack([rgb, c[..., 3]]) * 255 + .5).astype(np.uint8), "RGBA")
    return im, int(FOOT[0] - x0), int(FOOT[1] - y0)


def resize(name, i):
    return HEAD_SIZE / HEADS.get(name, {}).get(i, HEAD_SIZE)


def main():
    sheets = {k: (*load(f), s) for k, (f, s) in SHEETS.items()}
    keys, recomposed, source = {}, [], None
    for name, (sheet, (x0, x1, y0, y1), keep, *_) in ANIMS.items():
        rgb, lab, poses, scale = sheets[sheet]
        row = sorted((p for p in poses
                      if x0 <= (p[1] + p[2]) / 2 < x1 and y0 <= (p[3] + p[4]) / 2 < y1),
                     key=lambda p: p[1] + p[2])
        posed = [k if isinstance(k, tuple) else (k, None) for k in keep]
        need = max(i for i, _ in posed) + 1
        if len(row) < need:
            raise SystemExit(f"{name}: {len(row)} pose(s) trouvée(s), {need} attendue(s)")
        raw = {i: cut(rgb, lab, row[i], (name, i) in FLAT) for i, _ in posed}
        keys[name] = []
        for i, angle in posed:
            if angle is None:
                keys[name].append(place(raw[i], scale * resize(name, i)))
            elif name == "roll":
                keys[name].append(tumble(place(raw[i], scale * resize(name, i)), FOOT, angle))
            else:
                recomposed.append((name, len(keys[name]), i, angle, place(raw[i], scale)))
                keys[name].append(None)
        if name == SOURCE[0]:
            source = place(raw[SOURCE[1]], scale)
    for name, slot, i, angle, pose in recomposed:
        keys[name][slot] = zoom(wield(pose, name, i, source, angle), resize(name, i))

    assemble("badger", ANIMS, LINKS, keys, resize)


def assemble(target, specs, linked, keys, resize):
    """Anime les poses clés et écrit assets/<target>.png et .json.

    specs : comme ANIMS ; linked : comme LINKS ; keys : poses sur la toile commune,
    par animation ; resize(animation, pose) : correction de taille déjà appliquée."""
    def gait(name):
        return name if target == "badger" else f"{target}.{name}"

    # inventaire des dessins à produire, groupés par paire de poses
    jobs, slots = {}, {}
    for name, (*_, total, mode) in specs.items():
        if mode == "live":
            n = round(total * RATE / 2)          # la respiration est lente : 15 images/s
            jobs["live", name, 0, name, 0] = [i / n for i in range(n)]
            slots[name] = [("live", name, 0, name, 0, i / n) for i in range(n)]
            continue
        if mode == "legs":                       # deux lots, pour répartir le travail
            n = round(total * RATE)
            slots[name] = [("legs", name, f % 2, name, 0, f / n) for f in range(n)]
            for f in range(n):
                jobs.setdefault(("legs", name, f % 2, name, 0), []).append(f / n)
            continue
        slots[name] = []
        for i, j, t in timeline(specs[name]):
            if t:
                jobs.setdefault(("tween", name, i, name, j), []).append(t)
                slots[name].append(("tween", name, i, name, j, t))
            else:
                slots[name].append(("key", name, i))
    for name in linked:
        if specs[name][-1] == "legs":             # partir d'une image complète, pas du buste seul
            keys[name].append(stride(keys[name][0], gait(name), 0., FOOT, resize(name, specs[name][-4][0])))
        k = ("tween", name, len(keys[name]) - 1, "idle", 0)
        jobs[k] = list(LINK_TIMES)
    order = list(jobs)
    with Pool(3) as pool:
        done = pool.map(job, [
            ("legs", keys[k[1]][0], (gait(k[1]), resize(k[1], specs[k[1]][-4][0])), jobs[k]) if k[0] == "legs"
            else (k[0], keys[k[1]][k[2]], keys[k[3]][k[4]], jobs[k]) for k in order], 1)
    drawn = {(*k, t): im for k, ims in zip(order, done) for t, im in zip(jobs[k], ims)}

    frames, index = [], {}

    def frame(slot):
        if slot not in index:
            index[slot] = len(frames)
            frames.append(trim(keys[slot[1]][slot[2]]) if slot[0] == "key" else drawn[slot])
        return index[slot]

    anims = {}
    for name, (*_, times, total, mode) in specs.items():
        ids = [frame(s) for s in slots[name]]
        anims[name] = {"frames": ids, "fps": round(len(ids) / total, 3) if mode in ("raw", "live") else RATE,
                       "loop": mode in ("raw", "live", "loop", "legs"), "duration": total}
    links = {k[1]: [frame((*k, t)) for t in LINK_TIMES] for k in order if k[3] != k[1]}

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
    atlas.save(out / f"{target}.png", optimize=True)
    text = json.dumps({"image": f"{target}.png", "size": atlas.size, "frames": meta, "anims": anims, "links": links})
    (out / f"{target}.json").write_text(text + "\n")
    print(f"{target} : {len(frames)} images, {len(anims)} animations, atlas {atlas.size}")


if __name__ == "__main__":
    main()
