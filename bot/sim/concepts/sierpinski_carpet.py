"""sierpinski_carpet: cut a square into 9 and take out the middle one. Do the same to the 8
squares left, and again, and again. The holes multiply (1, 8, 64, 512 ...) and the area left
shrinks by 8/9 each time towards zero, yet the carpet always stays in one piece.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import copies
from ..scene import FrameSpec, Stroke, Wall

NAME = "sierpinski_carpet"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 30
FINGERPRINT = ["levels"]


def random_params(rng):
    return {"levels": int(rng.choice([5, 6]))}


def holes_upto(k):
    return sum(8 ** i for i in range(k))


def final_count(recipe):
    return holes_upto(int(recipe["levels"]))


def build(recipe, w, h, fps):
    L = int(recipe["levels"])
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, ease=1.1)
    holes = copies.carpet_holes(L)
    holes[:, :3] *= 0.9
    frame = np.array([[-0.9, -0.9], [0.9, -0.9], [0.9, 0.9], [-0.9, 0.9], [-0.9, -0.9]])

    def draw(t, lay):
        k, s = at(t)
        if t < edges[0]:
            s = 0.0
        spec = FrameSpec()
        spec.strokes = [Stroke(lay.px(frame), theme.wall(), 2.5 * lay.u, 0.9)]      # the whole square
        for lv in range(1, k + 1):
            a, b = holes_upto(lv - 1), holes_upto(lv)
            g = 1.0 if lv < k else s
            if g <= 0:
                continue
            sq = copies.squares(holes[a:b], g)
            spec.strokes.append(Stroke(lay.px(sq), fmt_event.level_color(lv - 1, L),
                                       max(1.0, 2.8 - 0.4 * lv) * lay.u, 0.95))
        return spec

    def n_holes(t):
        k, s = at(t)
        return holes_upto(k if s >= 0.5 else k - 1)

    def counter(t):
        k, s = at(t)
        done = k if s >= 0.5 else k - 1
        m = n_holes(t)
        return f"{m:,} hole{'s' if m != 1 else ''} · {100 * (8 / 9) ** done:.0f}% left"

    hits = []
    for k in range(1, L + 1):
        t0, t1 = float(edges[k - 1]), at.done(k)
        m = min(8 ** (k - 1), 10)
        for j in range(m):
            hits.append((t0 + (t1 - t0) * (j + 0.5) / m, (k + j / m) / (L + 1), 0.5 + 0.4 * np.cos(j), 0.8))
    show = fmt_event.Show(
        question="Cut out the middle square. Again. And again.",
        draw=draw, counter=counter, hits=hits, payoff=at.done(L), chimes=[at.start(k) for k in range(1, L + 1)],
        answer="Area heads to zero, but it never falls apart.",
        answer_counter="the Sierpiński carpet (1916)",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)])
    return fmt_event.scene(recipe, w, h, fps, show)
