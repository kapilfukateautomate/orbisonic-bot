"""chaos_game: start anywhere. Pick a corner of the shape at random and jump part of the way
to it; leave a dot; repeat. The first jumps look like nonsense... but after thousands of dots
a perfect fractal appears (a triangle gives the Sierpinski triangle). Pure randomness, perfect
pattern.

Runs on the shared satisfying format (bot/sim/fmt.py): the first jumps are shown one by one
with a line to the chosen corner, then the dots grow exponentially into the fractal.
"""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "chaos_game"
FAMILY = "numbers"
FINGERPRINT = ["rule", "dots"]
RULES = {                        # corners, jump share, never the same corner twice, words
    "triangle": (3, 0.5, False, "halfway"),
    "square": (4, 0.5, True, "halfway"),
    "pentagon": (5, 0.618, False, "61.8% of the way"),
    "hexagon": (6, 2 / 3, False, "two thirds of the way"),
    "pentagon_norepeat": (5, 0.5, True, "halfway"),
}
SLOW_JUMPS = 36
BIG_UNTIL = 20_000               # up to here the dots are also drawn as small round balls
SLOW_U = 0.25                    # build progress spent on the first 36 jumps, one by one
R = 0.96


def random_params(rng):
    return {
        "rule": str(rng.choice(sorted(RULES))),
        "dots": int(rng.choice([300_000, 400_000, 500_000])),
        "answer": "Random jumps. A perfect fractal.",
    }


def final_count(recipe):
    return int(recipe["dots"])


def play(rule, n, seed):
    """The dots (n,2) in a unit polygon and which corner each jump went to."""
    k, share, norepeat, _ = RULES[rule]
    rng = np.random.default_rng(seed)
    ang = np.pi / 2 + 2 * np.pi * np.arange(k) / k
    corners = np.stack([np.cos(ang), np.sin(ang)], 1)
    if norepeat:
        pick = np.cumsum(rng.integers(1, k, n)) % k
    else:
        pick = rng.integers(0, k, n)
    pts = np.empty((n, 2))
    x, y = 0.05, -0.1
    cx, cy = corners[:, 0], corners[:, 1]
    keep = 1 - share
    for i in range(n):
        c = pick[i]
        x = x * keep + cx[c] * share
        y = y * keep + cy[c] * share
        pts[i, 0], pts[i, 1] = x, y
    return pts, pick, corners


def build(recipe, w, h, fps):
    rule = recipe["rule"]
    k, share, norepeat, how = RULES[rule]
    n = int(recipe["dots"])
    pts, pick, corners = play(rule, n, int(recipe.get("seed", 1)))
    cols = theme.gradient(0.15 + 0.85 * pick / max(1, k - 1))
    # soft dots: hundreds of thousands pile up, and packed areas must not blow out to white
    alpha = 0.42 * float(np.clip(0.55 * 400_000 / n, 0.3, 0.8)) * (w / 1080) ** 2
    look = fmt.Look(dots=pts * R, dot_colors=cols, dot_alpha=alpha)
    gaps = 0.42 * 0.93 ** np.arange(SLOW_JUMPS)
    jump_u = np.concatenate([[0], np.cumsum(gaps)[:-1]]) / gaps.sum() * SLOW_U     # first jump at u = 0
    lam = math.log(n / SLOW_JUMPS) / (1 - SLOW_U)

    def count(u):
        if u < SLOW_U:
            return int(np.searchsorted(jump_u, u, side="right"))
        return n if u >= 1 else int(min(n, SLOW_JUMPS * math.exp(lam * (u - SLOW_U))))

    shape = np.vstack([corners, corners[:1]]) * R
    question = f"Jump {how} to a random corner" + (" (never the same twice)." if norepeat else ".")
    name = {"triangle": "the Sierpiński triangle"}.get(rule, "a fractal")

    def draw(u, lay):
        b = count(u)
        spec = fmt.flat(fmt.part(look, n_dots=b), lay)
        if b <= SLOW_JUMPS:                                       # the first dots must be easy to see
            spec.point_alpha = 3.0
        elif b < 150_000:                                         # few dots: each one brighter
            spec.point_alpha = alpha * min(12.0, (150_000 / b) ** 0.5)
        spec.walls = [Wall(lay.px(shape), theme.wall(), 2 * lay.u, 0.4)]
        if SLOW_JUMPS < b < BIG_UNTIL:                            # clear round dots, fading into dust
            fade = 1.0 - max(0.0, (b - 4_000) / (BIG_UNTIL - 4_000))
            spec.balls = lay.px(pts[:b] * R)
            spec.ball_colors = cols[:b] * (0.85 * fade)
            spec.ball_radius = float(np.clip(3.2 - b / 4_000, 1.4, 3.2)) * lay.u
        if u < SLOW_U and b > 0:
            prev = pts[b - 2] * R if b > 1 else np.array([0.05, -0.1]) * R
            spec.walls.append(Wall(lay.px(np.stack([prev, corners[pick[b - 1]] * R])), theme.wall(), 1.4 * lay.u, 0.3))
            spec.balls = lay.px(pts[b - 1:b] * R)
            spec.ball_colors = cols[b - 1:b]
            spec.ball_radius = 6 * lay.u
        spec.question = question
        spec.counter = f"{b:,} jump{'s' if b != 1 else ''}"
        return spec

    notes = [(float(jump_u[j]), float(pick[j] / max(1, k - 1)), float(np.clip(0.5 + pts[j, 0] * 0.45, 0, 1)), 0.9)
             for j in range(SLOW_JUMPS)]
    u = SLOW_U + 0.004
    while u < 1:
        m = max(1, count(u) - 1)
        notes.append((u, float(pick[m] / max(1, k - 1)), float(np.clip(0.5 + pts[m, 0] * 0.45, 0, 1)), 0.45))
        u += 0.012
    for mark in (1_000, 10_000, 100_000):
        if mark < n:
            notes.append((SLOW_U + math.log(mark / SLOW_JUMPS) / lam, 0.0, 0.5, 1.0))
    words = fmt.Words(hook_counter=f"{n:,} jumps", finale=f"{n:,} random jumps made {name}.",
                      finale_counter="no jump was planned", answer=recipe["answer"],
                      end_counter="pure chance, perfect shape")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
