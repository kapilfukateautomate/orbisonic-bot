"""torus_knot (3D): a line winds around a donut: p times around the hole and q times through
it. When p and q share no common factor the line always comes back to its start and ties a
knot (2 and 3 make the trefoil). Each round draws a more complex knot; the finished knots stay
as soft ghosts.

Runs on the shared satisfying format (bot/sim/fmt.py): drawn seen from above (a star-like
rosette), and the donut's height comes back as real depth when the knots come alive.
"""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "torus_knot"
FAMILY = "space"
FINGERPRINT = ["knots"]
KNOT_SETS = [
    [(2, 3), (3, 5), (5, 8)], [(2, 5), (3, 7), (4, 9)], [(3, 4), (5, 7), (7, 9)],
    [(2, 3), (2, 7), (3, 10)], [(3, 2), (5, 3), (8, 5)], [(2, 9), (4, 7), (7, 11)],
]
PTS = 1400
GHOST = 0.5
SIZE = 1 / 1.55


def random_params(rng):
    knots = KNOT_SETS[int(rng.integers(len(KNOT_SETS)))]
    return {"knots": [list(k) for k in knots], "answer": "Whole numbers: it always closes."}


def final_count(recipe):
    return len(recipe["knots"])


def knot(p, q, tube, n=PTS):
    s = np.linspace(0, 2 * np.pi, n)
    r = 1 + tube * np.cos(q * s)
    return np.stack([r * np.cos(p * s), tube * np.sin(q * s) * 1.3, r * np.sin(p * s)], 1)


def build(recipe, w, h, fps):
    knots = [tuple(k) for k in recipe["knots"]]
    last = len(knots) - 1
    tubes = [0.36 + 0.06 * j for j in range(len(knots))]
    # seen from above: (x, z) on the screen, the donut's height y is the depth
    shapes = [knot(p, q, tb)[:, [0, 2, 1]] * SIZE for (p, q), tb in zip(knots, tubes)]
    cols = theme.gradient(0.4 + 0.6 * np.abs(np.linspace(-1, 1, PTS)))   # flat finale: brighter deep end
    ghost = cols * GHOST
    look = fmt.Look(paths=shapes, colors=[ghost] * last + [cols], width=2.8, alpha=1.0)
    weights = np.array([1.0 + 0.25 * j for j in range(len(knots))])
    ends = np.cumsum(weights / weights.sum())
    starts = np.concatenate([[0.0], ends[:-1]])
    circ = np.linspace(0, 2 * np.pi, 181)
    unit = np.stack([np.cos(circ), np.sin(circ)], 1)

    def done(j, u):
        p = min(1.0, max(0.0, (u - starts[j]) / (ends[j] - starts[j])))
        return 0.3 * p + 0.7 * p * p                       # speeds up towards the close

    def draw(u, lay):
        j = last if u >= 1 else min(last, int(np.searchsorted(ends, u, side="right")))
        m = PTS if u >= 1 else int(PTS * done(j, u))
        paths = shapes[:j] + ([shapes[j][:m]] if m >= 2 else [])
        pc = [ghost] * j + ([cols[:m]] if m >= 2 else [])
        spec = fmt.flat(fmt.Look(paths=paths, colors=pc, width=look.width, alpha=look.alpha), lay)
        tb = tubes[j]
        spec.walls = [Wall(lay.px(unit * (1 + s * tb) * SIZE), theme.wall(), 1.4 * lay.u, 0.3, closed=True)
                      for s in (-1, 1)]
        k = max(1, m)                                       # the pen is there from frame one
        spec.balls = lay.px(shapes[j][k - 1:k, :2])
        spec.ball_colors = theme.gradient([1.0])
        spec.ball_radius = 6 * lay.u
        p, q = knots[j]
        spec.question = "A line winds around a donut."
        spec.counter = f"{p}× around, {q}× through"
        return spec

    notes = []
    for j, (p, q) in enumerate(knots):                 # a note each time the line passes the hole
        for k in range(1, 2 * q):
            frac = k / (2 * q)
            pp = (-0.3 + math.sqrt(0.09 + 2.8 * frac)) / 1.4
            notes.append((starts[j] + pp * (ends[j] - starts[j]), (k % 8) / 7, 0.5 + 0.35 * math.sin(k), 0.7))
        notes.append((float(ends[j]), 0.0, 0.5, 1.0))
    p, q = knots[-1]
    words = fmt.Words(hook_counter=f"{len(knots)} knots", finale=f"{p}× around, {q}× through: one closed knot.",
                      finale_counter=f"{len(knots)} knots", answer=recipe["answer"], end_counter="torus knots")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
