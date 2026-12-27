#!/usr/bin/env python3
"""Découpe et anime les planches de l'équipage (tools/crew.py).

    python3 tools/build_crew.py [rat lapin chat loutre renard sanglier] [portraits]

Sans argument, tout est refait. Sorties : assets/<nom>.png et .json, assets/portraits.png.
"""
import sys

import numpy as np
from PIL import Image

import crew
import matte
import stride
from build_atlas import FOOT, ROOT, assemble, cut as cut_badger, load as load_badger, place
from pose import tumble

FACE = (220, 250)       # une vignette de l'écran de choix ; ordre de CAST dans game/cast.gd
PORTRAITS = ["badger", "lapin", "chat", "loutre", "renard", "sanglier"]
PORTRAIT_SEED = {"lapin": (150, 180), "chat": (130, 200), "loutre": (110, 180), "renard": (140, 200), "sanglier": (130, 190)}


PORTRAIT_FILL = {"renard": [[(128, 92), (150, 84), (188, 98), (186, 110), (160, 118), (138, 114)],
                            [(134, 140), (160, 136), (168, 160), (164, 196), (138, 196)]]}


def read(name):
    s = crew.SHEETS[name]
    return matte.load(s["file"], s["seams"], s.get("patches", ()), s.get("seal", 0))


def cut(name, sheet, pose, **more):
    s = crew.SHEETS[name]
    where = pose if isinstance(pose, dict) else {"seed": pose}
    return matte.cut(sheet, head=s.get("head", matte.HEAD), paws=s.get("paws", False), **where, **more)


def anchor(sheet, scale):
    """L'ancre de la loutre, accrochée au milieu du bord haut de l'image."""
    c = sheet[0]
    x0, y0, half = crew.ANCHOR_TOP[0] - 45, crew.ANCHOR_TOP[1], 45
    alpha = matte.polygon(c.shape, crew.ANCHOR) & (sheet[3] > 0) & (sheet[1] > matte.PALE)
    win = np.s_[y0:y0 + 75, x0:x0 + 2 * half]
    im = Image.fromarray(np.dstack([c, alpha * 255.])[win].astype(np.uint8), "RGBA")
    a = np.asarray(im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS), np.float32) / 255
    return np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])


def build(name):
    s, sheet = crew.SHEETS[name], read(name)
    heads, specs = crew.HEADS[name], crew.ANIMS[name]
    drawn = {}

    def pose(p):
        if isinstance(p, tuple):
            return tumble(pose(p[0]), FOOT, p[1], 7 if name == "lapin" else 22)
        if p not in drawn:
            drawn[p] = place(cut(name, sheet, s["poses"][p], flat=p == "dead"), s["scale"] / heads.get(p, 1))
        return drawn[p]

    keys = {anim: [pose(p) for p in spec[0]] for anim, spec in specs.items()}
    extra = crew.GAITS[name]
    for anim in ("walk", "run"):
        k = 1 / heads.get(anim, 1)                 # les repères sont relevés avant correction de la tête
        g = {**stride.GAITS[anim], "colors": extra["colors"], **extra[anim]}
        if "carry" in extra:
            hand = (228, 164) if anim == "run" else extra["carry"]
            at = tuple(FOOT[i] + (hand[i] - FOOT[i]) * k for i in (0, 1))
            g["carry"] = (anchor(sheet, s["scale"]), at)
        stride.GAITS[f"{name}.{anim}"] = g
    assemble(name, specs, crew.LINKS, keys, lambda anim, p: 1 / heads.get(p, 1) if anim in ("walk", "run") else 1)


def portraits():
    """Les grands dessins en pied, pour l'écran de choix."""
    strip = Image.new("RGBA", (FACE[0] * len(PORTRAITS), FACE[1]))
    for i, name in enumerate(PORTRAITS):
        if name == "badger":
            rgb, lab, poses = load_badger("badger.png")
            art = cut_badger(rgb, lab, max(poses, key=lambda p: (p[2] - p[1]) * (p[4] - p[3])), False)
        elif name == "lapin":                      # lavis brun derrière lui : le seuil de clarté s'en sort mieux
            rgb, lab, poses = load_badger(crew.SHEETS[name]["file"])
            art = cut_badger(rgb, lab, max(poses, key=lambda p: (p[2] - p[1]) * (p[4] - p[3])), False)
        else:
            art = cut(name, read(name), {"seed": PORTRAIT_SEED[name], "fill": PORTRAIT_FILL.get(name, ())})
        im = Image.fromarray(art, "RGBA")
        k = min((FACE[0] - 6) / im.width, (FACE[1] - 6) / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        strip.paste(im, (i * FACE[0] + (FACE[0] - im.width) // 2, FACE[1] - 3 - im.height))
    strip.save(ROOT / "assets/portraits.png", optimize=True)


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*crew.SHEETS, "portraits"]
    for name in wanted:
        portraits() if name == "portraits" else build(name)
