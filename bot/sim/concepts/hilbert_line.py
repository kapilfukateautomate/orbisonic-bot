"""hilbert_line: one line that visits every cell of a grid exactly once and never crosses itself.
Each round every cell splits into four and the line bends to visit all four: 4, 16, 64 ...
16,384 cells. Keep going forever and the single line fills the whole square.
"""

import numpy as np

from .. import fmt_event
from ..engines import copies
from ..scene import FrameSpec

NAME = "hilbert_line"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 30
FINGERPRINT = ["orders"]


def random_params(rng):
    return {"orders": int(rng.choice([6, 7]))}


def final_count(recipe):
    return 4 ** int(recipe["orders"])


def build(recipe, w, h, fps):
    L = int(recipe["orders"])
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, ease=1.1)

    def draw(t, lay):
        k, s = at(t)
        pts = copies.hilbert_morph(k, s if t >= edges[0] else 0.0) * 0.9
        spec = FrameSpec()
        spec.strokes = fmt_event.rainbow(lay.px(pts), max(1.2, 5.0 - 0.55 * k) * lay.u, 0.95, n=64)
        return spec

    def counter(t):
        k, s = at(t)
        f = k if s >= 0.5 else k - 1
        return f"{4 ** f:,} cell{'s' if f else ''}, one line"

    hits = []
    for k in range(1, L + 1):
        t0, t1 = float(edges[k - 1]), at.done(k)
        for j in range(4):
            hits.append((t0 + (t1 - t0) * j / 4, (k + j / 4) / (L + 1), [0.2, 0.2, 0.8, 0.8][j], 0.9))
    show = fmt_event.Show(
        question="One line, every cell once, never crossing?",
        draw=draw, counter=counter, hits=hits, payoff=at.done(L), chimes=[at.start(k) for k in range(1, L + 1)],
        answer="Keep going and one line fills the square.",
        answer_counter="the Hilbert curve (1891)",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)])
    return fmt_event.scene(recipe, w, h, fps, show)
