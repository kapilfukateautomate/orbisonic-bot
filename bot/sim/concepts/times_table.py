"""times_table: dots around a circle; dot n is joined to dot n x k. As k glides from one whole
number to the next, the lines fold into a heart (x2, a cardioid), a kidney (x3, a nephroid),
and in general a flower with k - 1 petals. The multiplier stops on a list of numbers
(counting, Fibonacci, primes...).

Runs on the shared satisfying format (bot/sim/fmt.py): first the lines of the first number are
drawn one by one (the rule), then k glides from stop to stop; the finished drawing is the
last stop.
"""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "times_table"
FAMILY = "numbers"
FINGERPRINT = ["points", "path"]
PATHS = {
    "counting": [2, 3, 4, 5, 6, 7, 8],
    "fibonacci": [2, 3, 5, 8, 13],
    "primes": [2, 3, 5, 7, 11, 13],
    "odd": [3, 5, 7, 9, 11, 13],
    "doubling": [2, 4, 8, 16],
}
DWELL = 0.38                       # share of each step spent resting on the whole number
TEACH = 0.2                        # build progress spent drawing the first lines one by one
LAST = 0.95                        # build progress where k arrives on the last number
R = 0.96


def random_params(rng):
    return {
        "points": int(rng.choice([300, 360, 420, 480])),
        "path": str(rng.choice(sorted(PATHS))),
        "question": "Join every dot n to dot n × k.",
        "answer": "Just one rule: n × k.",
    }


def final_count(recipe):
    return int(recipe["points"])


def shape_name(k):
    return {2: "a heart", 3: "a kidney"}.get(k, f"{k - 1} petals")


def stops_and_times(recipe):
    """The whole numbers k stops on, the build progress where it arrives on each, the step."""
    stops = PATHS[recipe["path"]]
    step = (LAST - TEACH) / (len(stops) - 1)
    arrive = [TEACH + j * step for j in range(len(stops))]
    return stops, arrive, step


def multiplier(u, stops, arrive, step):
    if u < arrive[0]:
        return float(stops[0])
    for j in range(len(stops) - 1):
        if u < arrive[j + 1]:
            p = (u - arrive[j]) / step
            if p < DWELL:
                return float(stops[j])
            q = (p - DWELL) / (1 - DWELL)
            e = q * q * (3 - 2 * q)
            return stops[j] + (stops[j + 1] - stops[j]) * e
    return float(stops[-1])


def build(recipe, w, h, fps):
    n = int(recipe["points"])
    stops, arrive, step = stops_and_times(recipe)
    idx = np.arange(n)
    cols = theme.gradient(0.15 + 0.85 * np.abs(idx / n * 2 - 1))
    pair_cols = [np.stack([c, c]) for c in cols]
    start = np.pi / 2 - 2 * np.pi * idx / n                  # dot 0 at the top, clockwise
    dots = np.stack([R * np.cos(start), R * np.sin(start)], 1)

    def look_for(k):
        end = np.pi / 2 - 2 * np.pi * ((idx * k) % n) / n
        ends = np.stack([R * np.cos(end), R * np.sin(end)], 1)
        return fmt.Look(paths=[np.stack([dots[m], ends[m]]) for m in idx], colors=pair_cols, width=1.3, alpha=0.8)

    look, first = look_for(stops[-1]), look_for(stops[0])
    circ = np.linspace(0, 2 * np.pi, 181)
    ring = np.stack([np.cos(circ), np.sin(circ)], 1) * (R + 0.02)

    def draw(u, lay):
        if u < TEACH:
            m = max(1, int(np.ceil(n * fmt.grow(u / TEACH, 2.5))))
            spec = fmt.flat(fmt.part(first, [2] * m + [0] * (n - m)), lay)
            spec.counter = f"line {m} of {n} · × {stops[0]}"
        else:
            k = multiplier(u, stops, arrive, step)
            spec = fmt.flat(look if u >= LAST else look_for(k), lay)
            whole = abs(k - round(k)) < 1e-9
            spec.counter = f"× {int(round(k))}: {shape_name(int(round(k)))}" if whole else f"× {k:.2f}"
        spec.walls = [Wall(lay.px(ring), theme.wall(), 2 * lay.u, 0.4, closed=True)]
        spec.balls = lay.px(dots)
        spec.ball_colors = cols
        spec.ball_radius = 1.8 * lay.u
        spec.question = recipe["question"]
        return spec

    notes = [(TEACH * fmt.ungrow(m / n, 2.5), (m % 6) / 5, 0.5 + 0.4 * math.sin(2 * math.pi * m / n), 0.55)
             for m in range(1, n + 1)]
    for j, ua in enumerate(arrive):
        notes.append((ua, 0.0, 0.5, 1.0))                       # arriving on a whole number
        if j < len(arrive) - 1:
            for q in range(1, 9):
                notes.append((ua + DWELL * step + q * (1 - DWELL) * step / 9, (q % 8) / 7, 0.5, 0.45))
    words = fmt.Words(hook_counter=f"× {stops[-1]}", finale=f"× {stops[-1]}: {shape_name(stops[-1])}.",
                      finale_counter=f"{n} dots, {n} lines", answer=recipe["answer"],
                      end_counter=" → ".join(f"×{s}" for s in stops))
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
