"""pendulum_wave: a row of pendulums, each a little shorter than the last, so in one cycle
pendulum i swings exactly base + i times. They drift into waves and snakes, form two perfect
rows at half time, look like chaos... and all line up again at the same moment.

Drawn like a recorder: the row of pendulums stands on a slowly turning disc (one turn = one
cycle), each bob swinging in and out along the row, and every bob leaves its line on the disc.
Pendulum i writes a ring with exactly base + i waves, so every ring closes, at the moment they
all line up again. Runs on the shared satisfying format (bot/sim/fmt.py).
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "pendulum_wave"
FAMILY = "pendulums"
FINGERPRINT = ["pendulums", "base_swings"]
INNER, SPREAD, AMP = 0.24, 0.66, 0.05     # ring radii: INNER .. INNER+SPREAD, swing +-AMP (max 0.95)
PTS_PER_SWING = 48


def random_params(rng):
    return {
        "pendulums": int(rng.integers(12, 21)),          # fewer rings: the full disc stays calm
        "base_swings": int(rng.integers(5, 9)),
        "question": "Each pendulum swings a bit faster than the last.",
        "question_b": "Halfway: two perfect lines.",
        "answer": "All back in line.",
    }


def final_count(recipe):
    return int(recipe["pendulums"])


def turn(u):
    """Build progress -> share of the cycle done (slow at first, then faster)."""
    return 0.35 * u + 0.65 * u * u


def bobs(n, base, tau):
    """Bob positions (n,2) at cycle share tau: on the row at angle -2 pi tau, swinging in and out."""
    i = np.arange(n)
    r = INNER + SPREAD * i / (n - 1) + AMP * np.cos(2 * np.pi * (base + i) * tau)
    ang = np.pi / 2 - 2 * np.pi * tau
    return np.stack([r * np.cos(ang), r * np.sin(ang)], -1)


def build(recipe, w, h, fps):
    n = int(recipe["pendulums"])
    base = int(recipe["base_swings"])
    cols = theme.gradient(np.linspace(0.15, 1.0, n))
    paths, pc = [], []
    for i in range(n):
        m = (base + i) * PTS_PER_SWING + 1
        tau = np.linspace(0, 1, m)
        r = INNER + SPREAD * i / (n - 1) + AMP * np.cos(2 * np.pi * (base + i) * tau)
        ang = np.pi / 2 - 2 * np.pi * tau
        paths.append(np.stack([r * np.cos(ang), r * np.sin(ang)], 1))
        pc.append(np.tile(cols[i], (m, 1)))
    look = fmt.Look(paths=paths, colors=pc, width=1.6, alpha=0.8)

    def draw(u, lay):
        tau = 1.0 if u >= 1 else turn(u)
        upto = [len(P) if u >= 1 else int(tau * (len(P) - 1)) + 1 for P in paths]
        spec = fmt.flat(fmt.part(look, upto), lay)
        pts = bobs(n, base, tau)
        ang = np.pi / 2 - 2 * np.pi * tau
        arm = np.array([[0.0, 0.0], [np.cos(ang), np.sin(ang)]]) * 0.97
        spec.walls = [Wall(lay.px(arm), theme.wall(), 1.4 * lay.u, 0.35),
                      Wall(lay.px(pts), theme.gradient([1.0])[0], 1.8 * lay.u, 0.5)]       # the "snake"
        spec.balls = lay.px(pts)
        spec.ball_colors = cols
        spec.ball_radius = max(3.0, 9 - 0.15 * n) * lay.u
        half = abs(tau - 0.5) < 0.04
        spec.question = recipe["question_b"] if half else recipe["question"]
        spec.counter = f"{n} of {n} in line" if tau >= 1 else f"{n} pendulums · {int(tau * 100)}% of the cycle"
        return spec

    notes = []
    for i in range(n):                                   # a soft note each time a bob swings out fully
        for m in range(1, base + i + 1):
            tau = m / (base + i)
            u = (-0.35 + np.sqrt(0.35 ** 2 + 4 * 0.65 * tau)) / (2 * 0.65)
            notes.append((float(u), i / max(1, n - 1), 0.5 + 0.4 * float(np.cos(2 * np.pi * tau)), 0.5))
    notes.append(((-0.35 + np.sqrt(0.35 ** 2 + 2 * 0.65)) / (2 * 0.65), 0.0, 0.5, 1.0))   # halfway
    words = fmt.Words(hook_counter=f"{n} pendulums", finale=recipe["answer"],
                      finale_counter=f"{n} of {n} in line",
                      answer=f"Each swings a whole number of times: {base} to {base + n - 1}.",
                      end_counter="so they all meet again")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
