"""collatz_coral: take any number. If it is even, halve it; if it is odd, triple it and add 1.
Repeat. Every number anyone has ever tried ends at 1, but nobody has proved that all of them
do (the Collatz problem, 1937). Draw each number's road back to 1 from the 1 outward: a small
turn one way for an even number, the other way for an odd one. The roads share their ends,
so together they grow like coral.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import numpaths
from ..scene import FrameSpec, Stroke

NAME = "collatz_coral"
FAMILY = "numbers"
FORMAT = "event"
DURATION = 34
FINGERPRINT = ["numbers", "turns"]
TURNS = {"soft": (0.12, -0.22), "classic": (0.15, -0.3), "curl": (0.2, -0.36)}
BANDS = 10


def random_params(rng):
    return {"numbers": int(rng.choice([2000, 3000, 4000])), "turns": str(rng.choice(sorted(TURNS)))}


def final_count(recipe):
    return int(recipe["numbers"])


def build(recipe, w, h, fps):
    N = int(recipe["numbers"])
    ev, od = TURNS[recipe["turns"]]
    branches, nodes = numpaths.coral(N, ev, od)
    pts = np.vstack([b for b in branches if b is not None])
    lo, hi = pts.min(0), pts.max(0)
    mid, span = (lo + hi) / 2, float((hi - lo).max())
    P = fmt_event.play_seconds(recipe)
    t0, t1 = 0.5, 0.86 * P
    order = np.arange(2, N + 1)
    times = t0 + (t1 - t0) * ((order - 2) / max(1, N - 2)) ** 0.55          # first numbers slowly
    steps = np.array([numpaths.collatz_steps(int(n)) for n in order])
    band = np.minimum(BANDS - 1, (steps / max(1, steps.max()) * BANDS).astype(int))
    groups = {}                                       # (band) -> list of (index, polyline)
    for i, b in enumerate(branches):
        if b is not None:
            groups.setdefault(int(band[i]), []).append((i, (b - mid) * (1.85 / span)))
    packed = {}                                       # band -> (index array, (M,K,2) padded lines)
    for g, items in groups.items():
        K = max(len(p) for _, p in items)
        arr = np.array([np.vstack([p, np.repeat(p[-1:], K - len(p), 0)]) for _, p in items])
        packed[g] = (np.array([i for i, _ in items]), arr)
    cols = {g: tuple(float(c) for c in theme.gradient(0.2 + 0.8 * g / (BANDS - 1))) for g in range(BANDS)}

    def shown(t):
        return int(np.searchsorted(times, t, side="right"))

    def draw(t, lay):
        m = shown(t)
        spec = FrameSpec()
        for g, (idx, arr) in packed.items():
            k = int(np.searchsorted(idx, m))
            if k:
                spec.strokes.append(Stroke(lay.px(arr[:k]), cols[g], 1.6 * lay.u, 0.85))
        tip = branches[m - 1] if m else None
        head = tip[-1:] if tip is not None else np.zeros((1, 2))          # the newest number, or the 1
        spec.balls = lay.px((head - mid) * (1.85 / span))
        spec.ball_colors = np.ones((1, 3))
        spec.ball_radius = 5 * lay.u
        return spec

    def counter(t):
        m = shown(t)
        n = m + 1
        return f"{n:,} numbers, all back to 1" if m else "1"

    hits = [(float(times[i]), float(np.clip(steps[i] / max(1, steps.max()), 0, 1)), 0.5, 0.7)
            for i in range(0, N - 1, max(1, (N - 1) // 400))]
    longest = int(order[int(np.argmax(steps))])
    show = fmt_event.Show(
        question="Halve if even, triple +1 if odd. Always back to 1?",
        draw=draw, counter=counter, hits=hits, payoff=float(times[-1]),
        answer="Every number tried so far: yes. Proof: none.",
        answer_counter=f"{longest:,} takes the longest: {int(steps.max())} steps",
        levels=[float(times[min(N - 2, m - 2)]) for m in (10, 100, 1000) if m <= N] + [float(times[-1])])
    return fmt_event.scene(recipe, w, h, fps, show)
