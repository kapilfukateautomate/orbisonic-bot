"""koch_snowflake: start with a triangle. On every side, push the middle third out into a small
triangle. Repeat on every new side. Each round the edge gets 4/3 longer, so it grows without
end, yet the shape never leaves its circle: an infinitely long edge around a finite area.

Owner, 11 Dec 2026: 8 rounds (196,608 sides; past that a side is smaller than a pixel), every
round faster than the one before, a chime when each round is done, and no music.
"""

import numpy as np

from .. import fmt_event
from ..engines import copies
from ..scene import FrameSpec

NAME = "koch_snowflake"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 22
FINGERPRINT = ["levels", "turn"]


def random_params(rng):
    return {"levels": 8, "turn": float(rng.choice([0.0, 0.5236]))}


def final_count(recipe):
    return 3 * 4 ** int(recipe["levels"])


def build(recipe, w, h, fps):
    L = int(recipe["levels"])
    turn = float(recipe["turn"])
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, end=0.86, speedup=0.3)
    c, s_ = np.cos(turn), np.sin(turn)
    rot = np.array([[c, -s_], [s_, c]])

    def draw(t, lay):
        k, s = at(t)
        pts = copies.koch(k, s if t >= edges[0] else 0.0) @ rot.T * 0.86
        spec = FrameSpec()
        spec.strokes = fmt_event.rainbow(lay.px(pts), max(1.2, 3.0 - 0.25 * k) * lay.u, 0.95, n=48)
        return spec

    def sides(t):
        k, s = at(t)
        return 3 * 4 ** (k if s >= 0.5 else k - 1)

    def counter(t):
        n = sides(t)
        k = int(round(np.log(n / 3) / np.log(4)))
        return f"{n:,} sides · edge ×{(4 / 3) ** k:.2f}"

    show = fmt_event.Show(
        question="Push out the middle of every side. Forever?",
        draw=draw, counter=counter, payoff=at.done(L),
        chimes=[at.start(k) for k in range(1, L + 1)], music=False,
        answer="An endless edge around a finite area.",
        answer_counter="the Koch snowflake (1904)",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)])
    return fmt_event.scene(recipe, w, h, fps, show)
