"""pythagoras_tree: on top of a square, put a right triangle, and on its two short sides two new
squares. Repeat on every new square. By Pythagoras (a^2 + b^2 = c^2) the two new squares
together always have exactly the area of the one below, so every level of the tree has the same
total area, however many squares it has.
"""

import math

import numpy as np

from .. import fmt_event
from ..engines import copies
from ..scene import FrameSpec, Stroke

NAME = "pythagoras_tree"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 32
FINGERPRINT = ["angle", "levels"]


def random_params(rng):
    return {"angle": int(rng.choice([45, 40, 36, 30])), "levels": int(rng.choice([11, 12]))}


def final_count(recipe):
    return 2 ** (int(recipe["levels"]) + 1) - 1


def build(recipe, w, h, fps):
    L = int(recipe["levels"])
    ang = math.radians(int(recipe["angle"]))
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, ease=1.1)
    sq = copies.pythagoras(L, ang)
    allp = np.vstack([s.reshape(-1, 2) for s in sq])
    lo, hi = allp.min(0), allp.max(0)
    span = float((hi - lo).max())
    mid = (lo + hi) / 2

    def unit(p):
        return (p - mid) * (1.85 / span)

    def draw(t, lay):
        k, s = at(t)
        if t < edges[0]:
            s = 0.0
        spec = FrameSpec()
        spec.strokes.append(Stroke(lay.px(unit(copies.grown(sq[0], 1.0))), fmt_event.level_color(0, L + 1),
                                   3.0 * lay.u, 0.95))
        for lv in range(1, k + 1):
            g = 1.0 if lv < k else s
            if g <= 0:
                continue
            spec.strokes.append(Stroke(lay.px(unit(copies.grown(sq[lv], g))), fmt_event.level_color(lv, L + 1),
                                       max(1.0, 3.0 - 0.2 * lv) * lay.u, 0.95))
        return spec

    def counter(t):
        k, s = at(t)
        f = k if s >= 0.5 else k - 1
        n = 2 ** (f + 1) - 1
        return f"{n:,} square{'s' if n != 1 else ''} · {f + 1} level{'s' if f else ''}"

    hits = []
    for k in range(1, L + 1):
        t0, t1 = float(edges[k - 1]), at.done(k)
        m = min(2 ** k, 8)
        for j in range(m):
            hits.append((t0 + (t1 - t0) * j / m, (k + j / m) / (L + 1), j / max(1, m - 1), 0.8))
    show = fmt_event.Show(
        question=f"Two squares on every square, at {int(recipe['angle'])}°. What grows?",
        draw=draw, counter=counter, hits=hits, payoff=at.done(L), chimes=[at.start(k) for k in range(1, L + 1)],
        answer="Every level has the same total area!",
        answer_counter="a² + b² = c² (Pythagoras)",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)][-(fmt_event.MAX_DOTS - 1):])
    return fmt_event.scene(recipe, w, h, fps, show)
