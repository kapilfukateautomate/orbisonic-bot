"""newton_cradle: a row of steel balls hanging side by side. Lift some on the left and let go:
the same number fly out on the right, and back, and back again. Lift 1 -> 1 flies out, lift 3
-> 3 fly out, even when that means the middle balls swing too. Only that answer keeps BOTH the
momentum and the energy of the hit.
"""

import math

import numpy as np

from .. import fmt_event, theme
from ..scene import FrameSpec, Stroke, Wall

NAME = "newton_cradle"
FAMILY = "pendulums"
FORMAT = "event"
DURATION = 34
FINGERPRINT = ["balls"]
SWING = 0.62             # how far the balls are lifted (radians)
LIFT_S = 0.9             # seconds to lift them
CLACKS = 4               # hits per round


def random_params(rng):
    return {"balls": int(rng.choice([5, 6, 7]))}


def final_count(recipe):
    return int(recipe["balls"]) - 1


def plan(n, P):
    """Rounds: lift k = 1 .. n-1. Returns [(k, t_start, t_end)] and the swing period."""
    rounds = list(range(1, n))
    span = (0.9 * P - 0.6) / len(rounds)
    period = 2 * (span - LIFT_S) / (CLACKS + 0.5)
    out = [(k, 0.6 + i * span, 0.6 + (i + 1) * span) for i, k in enumerate(rounds)]
    return out, period


def angles(n, k, t_in, period):
    """Angle of every string, t_in seconds after the lift started (left group swings first)."""
    th = np.zeros(n)
    if t_in < LIFT_S:                                   # lifting the first k balls
        a = t_in / LIFT_S
        th[:k] = -SWING * a * a * (3 - 2 * a)
        return th, None
    s = t_in - LIFT_S
    quarter = period / 4
    damp = math.exp(-0.05 * s)
    if s < quarter:                                     # falling to the first hit
        th[:k] = -SWING * math.cos(math.pi / 2 * s / quarter)
        return th, None
    s -= quarter
    half = period / 2
    m = int(s // half)
    f = (s % half) / half
    a = SWING * damp * math.sin(math.pi * f)
    if m % 2 == 0:
        th[n - k:] = a                                  # the right group flies out and back
    else:
        th[:k] = -a
    return th, m


def build(recipe, w, h, fps):
    n = int(recipe["balls"])
    P = fmt_event.play_seconds(recipe)
    rounds, period = plan(n, P)
    r = 0.9 / n
    length = 0.95
    bar_y = 0.75
    xs = (np.arange(n) - (n - 1) / 2) * 2 * r

    def state(t):
        for k, t0, t1 in rounds:
            if t < t1 or k == rounds[-1][0]:
                return k, max(0.0, t - t0)
        return rounds[-1][0], 0.0

    def balls_at(t):
        k, t_in = state(t)
        th, _ = angles(n, k, t_in, period)
        pos = np.stack([xs + length * np.sin(th), bar_y - length * np.cos(th)], 1)
        return pos, k

    cols = np.array([theme.gradient(0.3 + 0.7 * i / max(1, n - 1)) for i in range(n)])

    def draw(t, lay):
        pos, k = balls_at(t)
        spec = FrameSpec()
        spec.walls = [Wall(lay.px(np.array([[xs[0] - 0.4, bar_y], [xs[-1] + 0.4, bar_y]])), theme.wall(), 4 * lay.u, 0.9)]
        strings = np.stack([np.stack([xs, np.full(n, bar_y)], 1), pos], 1)
        spec.strokes = [Stroke(lay.px(strings), (0.75, 0.75, 0.85), 1.6 * lay.u, 0.7)]
        trail_t = np.linspace(max(0.0, t - 0.5), t, 12)              # a short glowing trail
        for i in (0, n - 1):
            path = np.array([balls_at(tt)[0][i] for tt in trail_t])
            spec.strokes.append(Stroke(lay.px(path), tuple(cols[i]), 5 * lay.u, 0.5))
        spec.balls = lay.px(pos)
        spec.ball_colors = cols
        spec.ball_radius = r * 0.96 * lay.scale
        return spec

    def counter(t):
        k, t_in = state(t)
        _, m = angles(n, k, t_in, period)
        return f"lift {k} → {k} fl{'ies' if k == 1 else 'y'} out" if m is not None else f"lifting {k}..."

    hits = []
    for k, t0, t1 in rounds:
        t_hit = t0 + LIFT_S + period / 4
        while t_hit < t1:
            hits.append((t_hit, 0.15 + 0.8 * (k - 1) / max(1, n - 2), 0.5, 1.0))
            t_hit += period / 2
    show = fmt_event.Show(
        question="Lift some balls and let go. How many fly out?",
        draw=draw, counter=counter, hits=hits, payoff=rounds[-1][1] + LIFT_S + period / 4,
        answer="Always as many as you lift!",
        answer_counter="momentum and energy both kept",
        levels=[t0 for _, t0, _ in rounds])
    return fmt_event.scene(recipe, w, h, fps, show)
