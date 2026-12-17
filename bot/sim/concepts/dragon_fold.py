"""dragon_fold: fold a strip of paper in half, again and again, then open every fold to a right
angle. Each fold doubles the pieces and the line swings open around its end. After 20 folds
the strip is the dragon curve: over a million right-angle turns and it never crosses itself.

Owner, 11 Dec 2026: 20 folds (past that a piece is smaller than a pixel), every fold faster than
the one before, a chime when each fold is done, and no music.
"""

import numpy as np

from .. import fmt_event
from ..engines import copies
from ..scene import FrameSpec

NAME = "dragon_fold"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 26
FINGERPRINT = ["folds"]


def random_params(rng):
    return {"folds": 20}


def final_count(recipe):
    return 2 ** int(recipe["folds"])


def _box(pts):
    lo, hi = pts.min(0), pts.max(0)
    return (lo + hi) / 2, max(float((hi - lo).max()), 1e-9)


def build(recipe, w, h, fps):
    L = int(recipe["folds"])
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, end=0.88, speedup=0.2)
    full = copies.dragon(L)                       # fold k = the first 2^k pieces of the full strip
    boxes = [_box(full[: 2 ** k + 1]) for k in range(L + 1)]

    def folded(k, s):
        """The strip after k folds, the last one s of the way open (same as copies.dragon)."""
        if s >= 1.0:
            return full[: 2 ** k + 1]
        base = full[: 2 ** (k - 1) + 1]
        ang = (np.pi / 2) * s
        c, sn = np.cos(ang), np.sin(ang)
        q = base[-2::-1] - base[-1]
        return np.vstack([base, np.stack([c * q[:, 0] - sn * q[:, 1], sn * q[:, 0] + c * q[:, 1]], 1) + base[-1]])

    def draw(t, lay):
        k, s = at(t)
        if t < edges[0]:
            s = 0.0
        pts = folded(k, s)
        e = s * s * (3 - 2 * s)
        (c0, w0), (c1, w1) = boxes[k - 1], boxes[k]
        c = c0 + (c1 - c0) * e
        span = max(w0 + (w1 - w0) * e, _box(pts)[1] * 0.98)
        unit = (pts - c) * (1.8 / span)
        spec = FrameSpec()
        spec.strokes = fmt_event.rainbow(lay.px(unit), max(1.2, 4.0 - 0.22 * k) * lay.u, 0.95, n=64)
        return spec

    def counter(t):
        k, s = at(t)
        f = k if s >= 0.5 else k - 1
        return f"{f} fold{'s' if f != 1 else ''} · {2 ** f:,} piece{'s' if f else ''}"

    show = fmt_event.Show(
        question=f"Fold a paper strip in half {L} times. Unfold.",
        draw=draw, counter=counter, payoff=at.done(L),
        chimes=[at.start(k) for k in range(1, L + 1)], music=False,
        answer="The dragon curve: it never crosses itself.",
        answer_counter=f"{2 ** L:,} pieces, all right angles",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)][-(fmt_event.MAX_DOTS - 1):])
    return fmt_event.scene(recipe, w, h, fps, show)
