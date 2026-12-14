"""planet_orbits: two real planets go around the Sun; every few days a line is drawn between
them. Over the years the lines weave a pattern set by their real orbit times. Earth and Venus
draw a 5-fold rose in 8 years (8 Earth years are almost exactly 13 Venus years).

Data: orbital periods (days) and average distances (AU), circular orbits for drawing.
Each time the two planets line up with the Sun (a conjunction) a stronger note plays.
Runs on the shared satisfying format (bot/sim/fmt.py): the first lines come one by one, then
the years speed up until the whole rose is woven.
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "planet_orbits"
FAMILY = "gears"
FINGERPRINT = ["pair"]
PLANETS = {                      # period (days), distance (AU)
    "Mercury": (87.969, 0.387), "Venus": (224.701, 0.723), "Earth": (365.256, 1.0),
    "Mars": (686.980, 1.524), "Jupiter": (4332.59, 5.203), "Saturn": (10759.22, 9.537),
}
PAIRS = {                        # pair -> years shown
    "Earth-Venus": 8, "Mercury-Venus": 2, "Earth-Mars": 15, "Mercury-Earth": 1,
    "Jupiter-Saturn": 60, "Mars-Jupiter": 24, "Venus-Mars": 12,
}
LINES = 700                      # lines drawn over the whole video (1,100 filled in to a grey disc)
K = 2.2                          # slow start: the first lines come one by one


def random_params(rng):
    pair = str(rng.choice(sorted(PAIRS)))
    return {"pair": pair, "years": PAIRS[pair], "answer": "Real orbit times drew this."}


def final_count(recipe):
    return int(recipe["years"])


def synodic_years(a, b):
    pa, pb = PLANETS[a][0] / 365.256, PLANETS[b][0] / 365.256
    return 1 / abs(1 / pa - 1 / pb)


def build(recipe, w, h, fps):
    a_name, b_name = recipe["pair"].split("-")
    years = float(recipe.get("years", PAIRS[recipe["pair"]]))
    ra, rb = PLANETS[a_name][1], PLANETS[b_name][1]
    size = 0.97 / max(ra, rb)

    def pos(name, yr):
        per, dist = PLANETS[name]
        ang = 2 * np.pi * np.asarray(yr, float) * 365.256 / per + np.pi / 2
        return np.stack([dist * size * np.cos(ang), dist * size * np.sin(ang)], -1)

    line_years = np.linspace(0, years, LINES)
    A, B = pos(a_name, line_years), pos(b_name, line_years)
    col = theme.gradient(0.25 + 0.75 * np.linspace(0, 1, LINES))
    look = fmt.Look(paths=[np.stack([A[k], B[k]]) for k in range(LINES)],
                    colors=[np.stack([col[k], col[k]]) for k in range(LINES)], width=1.1, alpha=0.65)
    circ = np.linspace(0, 2 * np.pi, 181)
    unit = np.stack([np.cos(circ), np.sin(circ)], 1)
    syn = synodic_years(a_name, b_name)
    n_conj = int(years / syn + 1e-9)
    gap_days = years * 365.256 / (LINES - 1)
    every = f"every {gap_days * 24:.0f} hours" if gap_days < 1 else f"every {gap_days:.0f} days"

    def draw(u, lay):
        y = years * fmt.grow(u, K)
        m = LINES if u >= 1 else int(np.searchsorted(line_years, y + 1e-9, side="right"))
        spec = fmt.flat(fmt.part(look, [2] * m + [0] * (LINES - m)), lay)
        spec.walls = [Wall(lay.px(unit * r * size), theme.wall(), 1.5 * lay.u, 0.35, closed=True) for r in (ra, rb)]
        spec.balls = lay.px(np.stack([pos(a_name, y), pos(b_name, y), [0.0, 0.0]]))
        spec.ball_colors = np.array([theme.gradient([1.0])[0], theme.gradient([0.6])[0], [1.0, 0.97, 0.88]])
        spec.ball_radius = 8 * lay.u
        spec.question = f"A line from {a_name} to {b_name}, {every}."
        spec.counter = f"year {min(y, years):.1f} · {m:,} lines"
        return spec

    notes = []
    for m in range(0, LINES, 6):
        notes.append((fmt.ungrow(line_years[m] / years, K), (m // 6) % 9 / 8,
                      float(np.clip(0.5 + A[m, 0] * 0.45, 0, 1)), 0.5))
    for k in range(1, n_conj + 1):                            # they line up with the Sun
        notes.append((fmt.ungrow(k * syn / years, K), 0.0, 0.5, 1.0))

    words = fmt.Words(hook_counter=f"{a_name} + {b_name}",
                      finale=(f"{int(years)} year{'s' if int(years) != 1 else ''}: "
                              f"they lined up {n_conj} time{'s' if n_conj != 1 else ''}."),
                      finale_counter=f"{LINES:,} lines", answer=recipe.get("answer", "Real orbit times drew this."),
                      end_counter=f"{a_name} & {b_name}")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
