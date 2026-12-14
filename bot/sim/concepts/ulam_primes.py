"""ulam_primes: write the whole numbers in a square spiral, 1 in the middle, and light up only
the primes. They should look random, yet they crowd onto diagonal lines. Stanislaw Ulam found
this in 1963, doodling during a boring talk; nobody has fully explained it.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import numpaths
from ..scene import FrameSpec, Stroke

NAME = "ulam_primes"
FAMILY = "numbers"
FORMAT = "event"
DURATION = 32
FINGERPRINT = ["side"]
TRAIL = 80               # the walker's bright trail (cells)


def random_params(rng):
    return {"side": int(rng.choice([201, 251, 301]))}


def final_count(recipe):
    side = int(recipe["side"])
    return int(numpaths.primes_upto(side * side).sum())


def build(recipe, w, h, fps):
    side = int(recipe["side"])
    N = side * side
    xy = numpaths.ulam(N).astype(float)
    prime = numpaths.primes_upto(N)
    unit = xy * (1.84 / side)
    nums = np.nonzero(prime)[0]
    ppos = unit[nums]
    pcol = theme.gradient(0.35 + 0.65 * np.hypot(*ppos.T) / 1.3)
    P = fmt_event.play_seconds(recipe)
    t0, t1 = 0.4, 0.86 * P

    def upto(t):                                       # how many numbers are written by time t
        f = np.clip((t - t0) / (t1 - t0), 0, 1)
        return int(1 + (N - 1) * f ** 2.2)

    def draw(t, lay):
        n = upto(t)
        k = int(np.searchsorted(nums, n, side="right"))
        spec = FrameSpec()
        a = max(1, n - TRAIL)
        spec.strokes = [Stroke(lay.px(unit[a:n + 1]), theme.wall(), 1.6 * lay.u, 0.6)]
        if k:
            spec.points = lay.px(ppos[:k])
            spec.point_colors = pcol[:k]
            spec.point_alpha = float(np.clip(6.0 * 201 / side, 1.5, 6.0)) * (lay.w / 1080) ** 2
            if k < 400:                                # the first primes as clear round dots
                spec.balls, spec.ball_colors = lay.px(ppos[:k]), pcol[:k]
                spec.ball_radius = max(2.0, 0.6 * 1.84 / side * lay.scale)
        return spec

    def counter(t):
        n = upto(t)
        k = int(np.searchsorted(nums, n, side="right"))
        return f"{k:,} primes up to {n:,}"

    hits = []
    for p in nums[:: max(1, len(nums) // 500)]:
        f = ((p - 1) / (N - 1)) ** (1 / 2.2)
        hits.append((t0 + (t1 - t0) * float(f), float(np.clip(np.log(p) / np.log(N), 0, 1)),
                     float(np.clip(0.5 + unit[p, 0] * 0.45, 0, 1)), 0.7))
    show = fmt_event.Show(
        question="Numbers in a spiral. Light up the primes. Pattern?",
        draw=draw, counter=counter, hits=hits, payoff=t1,
        answer="Primes crowd onto diagonal lines!",
        answer_counter="the Ulam spiral (1963)",
        levels=[])
    return fmt_event.scene(recipe, w, h, fps, show)
