"""sunflower: place seed after seed, each turned by the same angle from the last and a little
further out. With 90 degrees you get 4 straight arms, 120 gives 3 arms, 135 gives 8 arms, and
near-misses leave gaps. Only at 137.5 degrees (the golden angle) do the seeds pack perfectly,
with no gaps: the angle real sunflowers use. The angle slides from stop to stop.

Runs on the shared satisfying format (bot/sim/fmt.py): the seeds are first placed one by one
at the first angle, then the angle slides until the golden angle packs them.
"""

import math

import numpy as np

from .. import fmt, theme

NAME = "sunflower"
FAMILY = "numbers"
FINGERPRINT = ["seeds", "path"]
GOLDEN = 360 * (1 - 1 / ((1 + math.sqrt(5)) / 2))          # 137.5077...
PATHS = {
    "classic": [90.0, 120.0, 135.0, 137.0, GOLDEN],
    "close": [120.0, 135.0, 136.5, 137.3, GOLDEN],
    "wide": [60.0, 90.0, 120.0, 137.0, GOLDEN],
    "fractions": [72.0, 120.0, 135.0, 360 * 5 / 13, GOLDEN],      # 5/13 of a turn: 13 arms
}
DWELL = 0.42
SEED_U = 0.18                     # build progress spent placing the seeds one by one
LAST = 0.92                       # build progress where the golden angle arrives
R = 0.96


def random_params(rng):
    return {
        "seeds": int(rng.choice([1200, 1600, 2000, 2500])),
        "path": str(rng.choice(sorted(PATHS))),
        "answer": "137.5°: the golden angle. No gaps.",
    }


def final_count(recipe):
    return int(recipe["seeds"])


def label(angle):
    if abs(angle - GOLDEN) < 1e-6:
        return "137.5°: no gaps!"
    turns = angle / 360
    for arms in range(2, 30):
        if abs(turns * arms - round(turns * arms)) < 1e-6:
            return f"{angle:g}°: {arms} straight arms"
    return f"{angle:g}°: gaps"


def build(recipe, w, h, fps):
    n = int(recipe["seeds"])
    stops = PATHS[recipe["path"]]
    k = np.arange(1, n + 1)
    r = R * np.sqrt(k / n)
    cols = theme.gradient(0.1 + 0.9 * (k / n) ** 0.7) * 0.85
    size = float(np.clip(R * 0.44 * 1080 / math.sqrt(n) * 0.42, 1.6, 9))      # seed radius at 1080 px wide
    step = (LAST - SEED_U) / (len(stops) - 1)
    arrive = [SEED_U + j * step for j in range(len(stops))]

    def seeds(angle):
        th = np.radians(angle) * k
        return np.stack([r * np.cos(th), r * np.sin(th)], 1)

    def look_for(angle):
        return fmt.Look(dots=seeds(angle), dot_colors=cols, dot_radius=size)

    look, first = look_for(stops[-1]), look_for(stops[0])

    def angle_at(u):
        for j in range(len(stops) - 1):
            if u < arrive[j + 1]:
                p = max(0.0, (u - arrive[j]) / step)
                if p < DWELL:
                    return stops[j]
                q = (p - DWELL) / (1 - DWELL)
                return stops[j] + (stops[j + 1] - stops[j]) * q * q * (3 - 2 * q)
        return stops[-1]

    def draw(u, lay):
        if u < SEED_U:
            m = max(1, int(np.ceil(n * fmt.grow(u / SEED_U, 3.0))))
            spec = fmt.flat(fmt.part(first, n_dots=m), lay)
            spec.counter = f"seed {m:,} · {stops[0]:g}°"
        else:
            a = angle_at(u)
            spec = fmt.flat(look if u >= LAST else look_for(a), lay)
            resting = any(abs(a - s) < 1e-9 for s in stops)
            spec.counter = label(a) if resting else f"{a:.2f}°"
        spec.question = "Each seed turns the same angle from the last."
        return spec

    notes = [(SEED_U * fmt.ungrow(m / n, 3.0), (m % 7) / 6, 0.5 + 0.35 * math.sin(m * 2.4), 0.5)
             for m in range(1, n + 1, 3)]
    for j, ua in enumerate(arrive):
        notes.append((ua, 0.0, 0.5, 1.0))
        end = ua + DWELL * step if j < len(arrive) - 1 else 1.0
        q = ua + 0.01
        while q < end:
            notes.append((q, (int(q * 997) % 7) / 6, 0.5, 0.45))
            q += 0.012
    words = fmt.Words(hook_counter=f"{n:,} seeds", finale="Real sunflowers use this angle.",
                      finale_counter=f"{n:,} seeds, no gaps", answer=recipe["answer"],
                      end_counter="the golden angle")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
