"""harmonograph: three swinging pendulums, one for each direction (left-right, up-down,
front-back), move a single pen. Their swings are in a simple rhythm (like 2:3:4) but very
slightly out of tune, so the figure slowly turns; friction makes every swing a little smaller
until the pen comes to rest in the middle.

Runs on the shared satisfying format (bot/sim/fmt.py): the pen draws the big first loops, then
ever smaller ones; the front-back swing is the depth the drawing gets when it comes alive.
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "harmonograph"
FAMILY = "pendulums"
FINGERPRINT = ["ratio", "detune"]
RATIOS = [(2, 3, 4), (1, 2, 3), (3, 4, 5), (2, 3, 5), (3, 5, 7), (1, 3, 4), (2, 5, 7)]
PHYS_SECONDS = 150.0               # pendulum time shown in the video (fast-forwarded)
POINTS_PER_S = 60                  # pen samples per pendulum second
SIZE = 0.68                        # swing size: the drawing stays inside radius 1


def random_params(rng):
    ratio = list(RATIOS[int(rng.integers(len(RATIOS)))])
    return {
        "ratio": ratio,
        "detune": round(float(rng.uniform(0.004, 0.012)), 3),
        "phases": [round(float(p), 2) for p in rng.uniform(0, 2 * np.pi, 3)],
        "answer": "Three swings. One drawing.",
    }


def final_count(recipe):
    return 3


def shown(u):
    """Build progress -> share of the pen's path drawn (fast at first, calm at the end)."""
    return 1 - (1 - u) ** 1.7


def build(recipe, w, h, fps):
    r1, r2, r3 = recipe["ratio"]
    det = float(recipe["detune"])
    ph = recipe.get("phases", [0.0, 1.0, 2.0])
    base = 0.55                                         # Hz of the "1" in the ratio
    freq = np.array([r1, r2 * (1 + det), r3 * (1 - det)]) * base
    damp = 2.3 / PHYS_SECONDS                           # ends at ~10% of the first swing
    n_pts = int(PHYS_SECONDS * POINTS_PER_S)
    tp = np.linspace(0, PHYS_SECONDS, n_pts)
    env = np.exp(-damp * tp)
    P = np.stack([np.sin(2 * np.pi * freq[k] * tp + ph[k]) * env for k in range(3)], 1) * SIZE
    cols = theme.gradient(0.2 + 0.8 * np.linspace(0, 1, n_pts))
    look = fmt.Look(paths=[P], colors=[cols], width=1.4, alpha=0.75)
    rhythm = " : ".join(str(v) for v in recipe["ratio"])
    frame_box = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]) * (SIZE + 0.06)

    def draw(u, lay):
        m = n_pts if u >= 1 else max(2, int(n_pts * shown(u)))
        spec = fmt.flat(fmt.part(look, [m]), lay)
        spec.walls = [Wall(lay.px(frame_box), theme.wall(), 1.4 * lay.u, 0.25)]
        spec.balls = lay.px(P[m - 1:m, :2])
        spec.ball_colors = theme.gradient([1.0])
        spec.ball_radius = 6 * lay.u
        spec.question = "Three pendulums move one pen."
        spec.counter = f"rhythm {rhythm} · swing {int(tp[m - 1] * base * r1) + 1}"
        return spec

    notes = []
    for k in range(3):                                  # a note each time one pendulum turns around
        for tq in np.arange(1, int(2 * freq[k] * PHYS_SECONDS)) / (2 * freq[k]):
            idx = int(tq / PHYS_SECONDS * (n_pts - 1))
            u = 1 - (1 - idx / n_pts) ** (1 / 1.7)
            notes.append((float(u), (k * 3 + idx % 3) / 8, 0.2 + 0.3 * k, 0.3 + 0.6 * float(env[idx])))
    words = fmt.Words(hook_counter=f"rhythm {rhythm}", finale="The pen has come to rest.",
                      finale_counter=f"rhythm {rhythm}", answer=recipe["answer"],
                      end_counter="friction slowly stops them")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
