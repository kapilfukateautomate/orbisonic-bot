"""doubling_race: one ball falls through 20 gates and every gate doubles every ball that passes
(one goes left, its twin goes right). 1, 2, 4, 8 ... the count passes a thousand at gate 10 and a
million at gate 20 (2^20 = 1,048,576). The paths make a branching fan of light.
"""

import numpy as np

from .. import fmt_event, theme
from ..scene import FrameSpec, Stroke, Wall

NAME = "doubling_race"
FAMILY = "races"
FORMAT = "event"
DURATION = 34
FINGERPRINT = ["spread"]
GATES = 20
ENUM_MAX = 15            # up to 2^15 balls are all drawn; beyond that a fixed sample of paths
TRAIL_MAX = 11           # paths are drawn as lines up to this gate


def random_params(rng):
    return {"spread": float(rng.choice([0.5, 0.56, 0.62, 0.68]))}


def final_count(recipe):
    return 2 ** GATES


def offsets(r):
    """How far each gate pushes the two twins apart (shrinking, so the fan stays on screen)."""
    a = 0.9 * (1 - r) / (1 - r ** GATES)
    return a * r ** np.arange(GATES)


def build(recipe, w, h, fps):
    r = float(recipe["spread"])
    d = offsets(r)
    P = fmt_event.play_seconds(recipe)
    ys = 0.98 - 1.96 * np.arange(GATES + 2) / (GATES + 1)
    t_at = 0.3 + (0.9 * P - 0.3) * (np.arange(GATES + 2) / (GATES + 1)) ** 0.7
    rng = np.random.default_rng(int(recipe.get("seed", 1)))
    signs = {}                       # stage -> (M, stage) +-1 choices (all, or a fixed sample)

    def bits(j):
        if j not in signs:
            if j <= ENUM_MAX:
                m = (np.arange(2 ** j)[:, None] >> np.arange(j)[None]) & 1
                signs[j] = (m * 2 - 1).astype(float)
            else:                    # the sample grows one choice per gate, so paths stay continuous
                signs[j] = np.hstack([bits(j - 1), rng.integers(0, 2, (2 ** ENUM_MAX, 1)) * 2.0 - 1])
        return signs[j]

    def stage(t):
        j = int(np.searchsorted(t_at, t, side="right")) - 1
        j = int(np.clip(j, 0, GATES))
        f = float(np.clip((t - t_at[j]) / (t_at[j + 1] - t_at[j]), 0, 1))
        return j, f

    def xs(j, f):
        if j == 0:
            return np.zeros(1)
        s = bits(j)
        base = s[:, :j - 1] @ d[:j - 1] if j > 1 else np.zeros(len(s))
        return base + s[:, j - 1] * d[j - 1] * f

    edges = []                       # per stage: (M,2,2) path pieces (unit coords)
    for j in range(1, TRAIL_MAX + 1):
        m = np.arange(2 ** j)
        parent = xs(j - 1, 1.0)[m & (2 ** (j - 1) - 1)]
        child = xs(j, 1.0)
        edges.append(np.stack([np.stack([parent, np.full(len(m), ys[j])], 1),
                               np.stack([child, np.full(len(m), ys[j + 1])], 1)], 1))
    gate_cols = [fmt_event.level_color(k, GATES) for k in range(GATES)]

    def draw(t, lay):
        j, f = stage(t)
        spec = FrameSpec()
        spec.walls = [Wall(lay.px(np.array([[-0.98, ys[k]], [0.98, ys[k]]])), gate_cols[k - 1], 2.0 * lay.u,
                           0.85 if k <= j else 0.3) for k in range(1, GATES + 1)]
        top = np.array([[0.0, ys[0]], [0.0, ys[1] if j > 0 else ys[0] + (ys[1] - ys[0]) * f]])
        spec.strokes = [Stroke(lay.px(top), theme.gradient(0.3), 2.0 * lay.u, 0.8)]
        for k in range(1, min(j, TRAIL_MAX) + 1):
            e = edges[k - 1].copy()
            if k == j:
                e[:, 1] = e[:, 0] + (e[:, 1] - e[:, 0]) * f
            spec.strokes.append(Stroke(lay.px(e), gate_cols[k - 1], max(1.0, 2.4 - 0.15 * k) * lay.u,
                                       max(0.35, 0.95 - 0.05 * k)))
        x = xs(j, f)
        y = np.full(len(x), ys[j] + (ys[j + 1] - ys[j]) * f)
        pts = lay.px(np.stack([x, y], 1))
        col = np.tile(np.array(gate_cols[max(0, j - 1)])[None], (len(x), 1))
        if len(x) <= 256:
            spec.balls, spec.ball_colors = pts, np.minimum(1, col + 0.3)
            spec.ball_radius = max(3.0, 12 - 1.1 * j) * lay.u
        else:
            spec.points, spec.point_colors = pts, col
            spec.point_alpha = float(np.clip(40 / len(x) ** 0.5, 0.25, 2.5)) * (lay.w / 1080)
        spec.labels = [("\u00d72", *map(float, lay.px(np.array([0.9, ys[k] + 0.035]))), 22,
                        tuple(int(255 * c) for c in gate_cols[k - 1])) for k in range(1, GATES + 1, 2)]
        return spec

    def count(t):
        j, _ = stage(t)
        return 2 ** j

    def counter(t):
        c = count(t)
        return f"{c:,} ball{'s' if c != 1 else ''}"

    hits = []
    for j in range(1, GATES + 1):
        n = min(2 ** (j - 1), 6)
        for i in range(n):
            hits.append((t_at[j] + 0.11 * i / n, j / GATES, 0.5 + 0.4 * np.sin(i * 2.4), 1.0 if i == 0 else 0.5))
    levels = [0.0] + [float(t_at[int(np.ceil(np.log2(10 ** m)))]) for m in range(1, 7)]
    show = fmt_event.Show(
        question="One ball. Every gate doubles it. A million?",
        draw=draw, counter=counter, hits=hits, payoff=float(t_at[GATES]),
        answer="20 doublings pass one million!",
        answer_counter="2^20 = 1,048,576", levels=levels)
    return fmt_event.scene(recipe, w, h, fps, show)
