"""Détourage des planches de l'équipage (lapin, chat, loutre, renard, sanglier, rats).

Plumets, pattes et queues y sont presque de la couleur du parchemin : on mesure
l'écart au parchemin, bien plus fin que le seuil de clarté des planches du blaireau.
"""
import numpy as np
from PIL import Image, ImageDraw

from build_atlas import ROOT, border_connected, grow, label, largest

PALE = 27        # écart au parchemin à partir duquel un pixel est dessiné (bruit du papier : 10)
FLAT = 18        # une zone fermée dont l'écart médian est plus faible est du parchemin
SURE = 9.5       # même chose près de la tête, où joues et plumets sont presque aussi unis
MIN_HOLE = 22
HEAD = .36       # part haute de la pose où les zones claires sont du dessin (plumet, joues)
SEAL = 2         # le trait des joues blanches a de petites coupures : on les bouche


def polygon(shape, pts, fill=1):
    im = Image.new("L", (shape[1], shape[0]))
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill)
    return np.asarray(im) > 0


def _shrink(m, n):
    for _ in range(n):
        m = ~grow(~m)
    return m


def _cheeks(mask, sturdy):
    """Zones claires ouvertes sur le fond par une simple coupure du trait (joues, bout de queue)."""
    wall = mask
    for _ in range(SEAL):
        wall = grow(wall)
    out = border_connected(np.pad(~wall, 1, constant_values=True))[1:-1, 1:-1]
    for _ in range(SEAL):
        out = grow(out)
    lab = label(border_connected(~mask) & ~out)
    core = np.unique(lab[_shrink(lab > 0, sturdy)])
    n = np.bincount(lab.ravel())
    keep = [k for k in core if k and n[k] < 420]        # au-delà : le creux d'une traînée de lame
    return np.isin(lab, keep)


def load(name, seams, patches=(), seal=0):
    """Planche, écart au parchemin et poses étiquetées. seams : lignes de coupe entre poses
    collées ; patches : (zone, (dx, dy), zone à blanchir), un morceau de dessin recopié ailleurs ;
    seal : épaisseur minimale des joues à refermer (0 : le trait est complet)."""
    im = Image.open(ROOT / "data" / name).convert("RGB")
    c = np.asarray(im).astype(np.float32)
    paper = np.median(np.asarray(im.resize((96, 64), Image.BOX), np.float32).reshape(-1, 3), 0)
    for src, (dx, dy), clear in patches:
        c = c.copy()
        ys, xs = np.nonzero(polygon(c.shape, src))
        piece = c[ys, xs]
        c[polygon(c.shape, clear)] = paper
        c[ys + dy, xs + dx] = piece
    d = np.abs(c - paper).max(2)
    dark = ~border_connected((c.min(2) > 105) & (c.sum(2) > 480))
    drawn = ~border_connected(d <= PALE)
    if seal:
        drawn |= _cheeks(d > PALE, seal)
    # les zones pâles comptent si elles sont épaisses : cela écarte traînées et poussière
    thick = _shrink(drawn, 2)
    for _ in range(3):
        thick = grow(thick)
    fg = dark | (drawn & thick)
    cut = Image.new("L", im.size)
    for line in seams:
        ImageDraw.Draw(cut).line([tuple(p) for p in line], 1, 2)
    fg &= np.asarray(cut) == 0
    return c, d, paper, label(fg)


def cut(sheet, seed=None, erase=(), clear=(), only=None, fill=(), flat=False, head=HEAD, paws=False):
    """La pose qui contient le point seed, en RGBA. erase, only, fill :
    polygones à effacer, à isoler, à garder pleins ; clear : n'y effacer que le clair ; en coordonnées de planche."""
    c, d, paper, lab = sheet
    if only:                                    # pose prise dans un enchevêtrement
        fg = polygon(d.shape, only) & (lab > 0)
    else:
        x, y = seed
        near = lab[y - 6:y + 7, x - 6:x + 7]
        near = near[near > 0]
        if not near.size:
            raise SystemExit(f"aucune pose en {seed}")
        fg = lab == np.bincount(near).argmax()
    for zone in erase:
        fg &= ~polygon(d.shape, zone)
    for zone in clear:
        fg &= ~(polygon(d.shape, zone) & (c.min(2) > 105) & (c.sum(2) > 420))
    kept = np.zeros_like(fg)
    for zone in fill:
        kept |= polygon(d.shape, zone)
    fg |= kept
    ys, xs = np.nonzero(fg)
    win = np.s_[max(ys.min() - 3, 0):ys.max() + 4, max(xs.min() - 3, 0):xs.max() + 4]
    fg, c, d, kept = fg[win], c[win], d[win], kept[win]
    h = fg.shape[0]
    rows = np.arange(h)[:, None]
    # ombre au sol, plus jaune que les pattes blanches
    band = rows > h - 20
    tan = (c.sum(2) > 300) & (c[..., 0] - c[..., 2] > 42) & band
    fg = fg & ~border_connected(np.pad(~fg | tan, 1, constant_values=True))[1:-1, 1:-1]
    if not flat:
        holes = label(fg & (d <= PALE))
        for k in np.unique(holes[holes > 0]):
            m = holes == k
            if m.sum() < MIN_HOLE or (m & kept).any():
                continue
            low = np.nonzero(m)[0].mean() > h * head
            white = (c[..., 2] - c[..., 0])[m].mean() - paper[2] + paper[0] > 12     # patte ou jabot
            if np.median(d[m]) < (FLAT if low and not white else SURE):
                fg &= ~m
    if paws:                                    # pattes blanches au trait ouvert vers le sol
        shut = fg
        for _ in range(3):
            shut = grow(shut)
        fg |= _shrink(shut, 3) & (rows > h - 14) & (c[..., 0] - c[..., 2] < 60)
    fg = largest(fg)
    ring = grow(~fg) & fg
    a = np.where(ring, np.clip((paper.mean() - c.mean(2)) / (paper.mean() - 95), .25, 1), fg)
    col = np.where(ring[..., None], (c - (1 - a[..., None]) * paper) / np.maximum(a, .25)[..., None], c)
    out = np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.uint8)
    out[a == 0] = 0
    ys, xs = np.nonzero(a)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
