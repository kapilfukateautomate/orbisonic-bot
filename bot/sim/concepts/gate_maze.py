"""gate_maze: three columns, each starting with ONE ball, each falling through the SAME gates
(+10, x2, x3, half, ...) but in a different order. Order matters: adding before multiplying
gives far more. The balls stream down and the counts change at every gate.

Owner, 11 Dec 2026: 12-16 gates (was 6), every gate faster than the one before, and a camera
that starts close on the first gates and ZOOMS OUT as the balls fall, so every finished level
stays on screen and the whole maze is visible at the end.
"""

import numpy as np

from .. import fmt_event, theme
from ..scene import FrameSpec, Wall

NAME = "gate_maze"
FAMILY = "races"
FORMAT = "event"
DURATION = 34
FINGERPRINT = ["gates", "count"]
POOLS = [
    ["+10", "x2", "x3", "+5", "x2", "half", "+20", "x2", "half", "x3", "+8", "x2", "half", "+15", "x2", "half"],
    ["+20", "x3", "x2", "half", "+4", "x2", "+12", "half", "x3", "+6", "x2", "half", "+9", "x2", "half", "+3"],
    ["x2", "+15", "x3", "x2", "half", "+6", "+10", "x2", "half", "x3", "+5", "half", "x2", "+18", "half", "x2"],
    ["+8", "x4", "half", "x3", "+10", "x2", "half", "+14", "x2", "half", "x3", "+7", "half", "x2", "+11", "half"],
]
MAX_DRAWN = 1600
XC = (-0.64, 0.0, 0.64)
HALF_W = 0.27
GAP_Y = 0.40             # world distance between two gates
TOP = 0.0                # world y of the start line
SPEEDUP = 0.3            # the last gate takes 0.3 x as long as the first
Z_MAX = 1.15             # closest zoom (the columns still fit the width)
ZX_MIN = 0.8             # zoomed far out, the width shrinks less than the height (no thin strip)


def random_params(rng):
    return {"gates": int(rng.integers(0, len(POOLS))), "count": int(rng.choice([12, 14, 16]))}


def apply(op, n):
    if op == "half":
        return n // 2
    if op.startswith("+"):
        return n + int(op[1:])
    return n * int(op[1:])


def pool_of(recipe):
    return POOLS[int(recipe["gates"])][: int(recipe.get("count", 16))]


def orders(pool, seed):
    """A: every adding gate first; B: every multiplying gate first; C: a shuffled order."""
    adds = [g for g in pool if g.startswith("+")]
    rest = [g for g in pool if not g.startswith("+")]
    rng = np.random.default_rng(seed)
    c = list(pool)
    for _ in range(20):
        rng.shuffle(c)
        if c != adds + rest and c != rest + adds:
            break
    return [adds + rest, rest + adds, c]


def counts(order):
    out = [1]
    for g in order:
        out.append(apply(g, out[-1]))
    return out


def final_count(recipe):
    return max(counts(o)[-1] for o in orders(pool_of(recipe), int(recipe.get("seed", 1))))


def show_op(g):
    return {"half": "÷2"}.get(g, g.replace("x", "×"))


def _smooth(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def build(recipe, w, h, fps):
    pool = pool_of(recipe)
    cols3 = orders(pool, int(recipe.get("seed", 1)))
    C = [counts(o) for o in cols3]
    G = len(pool)
    P = fmt_event.play_seconds(recipe)
    ys = TOP - GAP_Y * np.arange(G + 2)                    # gate k at ys[k] (ys[0] = the start line)
    # every gate a little faster than the one before
    q = SPEEDUP ** (1 / max(1, G - 1))
    steps = q ** np.arange(G + 1)
    t_at = 0.5 + (0.9 * P - 0.5) * np.concatenate([[0.0], np.cumsum(steps)]) / steps[:G].sum()
    rng = np.random.default_rng(5)
    jx = rng.random(MAX_DRAWN)
    jy = rng.random(MAX_DRAWN)
    colours = [np.array(theme.gradient(v)) for v in (0.25, 0.6, 0.95)]
    names = "ABC"

    def stage(t):
        j = int(np.clip(np.searchsorted(t_at, t, side="right") - 1, 0, G))
        f = float(np.clip((t - t_at[j]) / (t_at[j + 1] - t_at[j]), 0, 1))
        return j, f

    def camera(t, lay):
        """Zoom and offset: the view always shows the start line down to the gate the balls are
        heading for (plus a margin), so it zooms OUT as they fall and finished levels stay."""
        j, f = stage(t)
        lowest = min(G, max(2, j + 1)) - (1 - _smooth(f)) * (1 if j + 1 > 2 and j < G else 0)
        span = TOP + 0.16 - (ys[0] - GAP_Y * lowest - 0.22)             # world height to show
        top_px, bot_px = lay.h * 0.20, lay.h * 0.95
        z = min(Z_MAX, (bot_px - top_px) / (span * lay.scale))
        return z, top_px + 0.16 * z * lay.scale

    def make_px(z, y0, lay):
        def px(p):
            p = np.asarray(p, float)
            zx = max(z, ZX_MIN)
            return np.stack([lay.cx + p[..., 0] * zx * lay.scale, y0 + (TOP - p[..., 1]) * z * lay.scale], -1)
        return px

    def draw(t, lay):
        j, f = stage(t)
        z, y0 = camera(t, lay)
        px = make_px(z, y0, lay)
        spec = FrameSpec()
        walls, labels, pts, pcol = [], [], [], []
        bottom = ys[G] - 0.2
        for c in range(3):
            x0, x1 = XC[c] - HALF_W, XC[c] + HALF_W
            for xx in (x0, x1):
                walls.append(Wall(px(np.array([[xx, TOP + 0.1], [xx, bottom]])), theme.wall(), 1.5 * lay.u, 0.35))
            for k in range(1, G + 1):
                lit = k <= j
                walls.append(Wall(px(np.array([[x0, ys[k]], [x1, ys[k]]])), tuple(colours[c]),
                                  2.4 * lay.u, 0.9 if lit else 0.35))
                gx, gy = px(np.array([XC[c], ys[k] + 0.06]))
                labels.append((show_op(cols3[c][k - 1]), float(gx), float(gy), max(14, int(26 * z)),
                               (255, 255, 255) if lit else (150, 150, 170)))
            tx, ty = px(np.array([XC[c], TOP + 0.1]))
            labels.append((names[c], float(tx), float(ty - 12 * lay.u), max(18, int(34 * z)),
                           tuple(int(255 * v) for v in colours[c])))
            n = min(C[c][j], MAX_DRAWN)
            if n:
                x = XC[c] + (jx[:n] - 0.5) * 2 * (HALF_W - 0.03)
                prog = np.clip(f * 1.4 - 0.4 * jy[:n], 0, 1)
                y = ys[j] - 0.03 + (ys[j + 1] - ys[j] + 0.06) * prog
                pts.append(np.stack([x, y], 1))
                pcol.append(np.tile(colours[c][None], (n, 1)))
        spec.walls, spec.labels = walls, labels
        if pts:
            P_ = np.vstack(pts)
            spec.balls, spec.ball_colors = px(P_), np.vstack(pcol)
            spec.ball_radius = max(2.0, 7 - 0.6 * np.log2(max(2, len(P_)))) * lay.u * min(1.0, z)
        return spec

    def counter(t):
        j, _ = stage(t)
        return " · ".join(f"{names[c]} {C[c][j]:,}" for c in range(3))

    hits = []
    for k in range(1, G + 1):
        for c in range(3):
            hits.append((t_at[k] + 0.07 * c, 0.5, 0.2 + 0.3 * c, 1.0))
    win = int(np.argmax([cc[-1] for cc in C]))
    show = fmt_event.Show(
        question=f"Same {G} gates, different order. Who wins?",
        draw=draw, counter=counter, hits=hits, payoff=float(t_at[G]),
        answer=f"{names[win]} wins: the order of the gates matters!",
        answer_counter=f"{C[win][-1]:,} balls from just 1",
        levels=[float(t_at[k]) for k in range(1, G + 1)][-(fmt_event.MAX_DOTS - 1):])
    return fmt_event.scene(recipe, w, h, fps, show)
