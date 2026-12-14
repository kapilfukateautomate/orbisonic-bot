"""escape_clone: balls inside nested spinning rings, and EVERY TIME A BALL SLIPS OUT OF A RING IT
BECOMES TWO (the twin flies off as its mirror image). 1 ball, then 2, 4, 8 ... the rings fill up
with a swarm. Every bounce makes a sound.
"""

import math

import numpy as np

from .. import fmt_event, theme
from ..engines import cages as eng
from ..scene import FrameSpec
from . import _cagefx as fx

NAME = "escape_clone"
FAMILY = "escapes"
FORMAT = "event"
DURATION = 36
FINGERPRINT = ["rings", "gap"]
MAX_BALLS = 1024


def random_params(rng):
    return {"rings": int(rng.choice([8, 9, 10])), "gap": float(rng.choice([0.5, 0.6, 0.7]))}


def final_count(recipe):
    return 2 ** int(recipe["rings"])


def build(recipe, w, h, fps):
    n = int(recipe["rings"])
    seed = int(recipe.get("seed", 1))
    cages = eng.nested(n, 0.15, 0.98, 0, 0.7, float(recipe["gap"]), seed)
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * math.pi)
    v0 = eng.start_speed(fx.GRAVITY, 0.4)
    track, speed = fx.simulate(recipe, cages, [[0.0, 0.0]], [[v0 * math.cos(a), v0 * math.sin(a)]],
                               mode="clone", max_balls=MAX_BALLS)
    P = fmt_event.play_seconds(recipe)
    born = np.array(sorted(e[0] for e in track.escapes)) / speed       # each escape adds one twin

    def pitch_of(i, cage):
        return 0.1 + 0.85 * cage / max(1, n - 1), 0.7, None
    hits = fx.hits_from(track, speed, P, pitch_of, limit_gap=0.04)
    payoff = min(P - 0.05, track.done / speed)
    total = 1 + min(len(born), MAX_BALLS - 1)
    marks = [m for m in (2, 4, 16, 64, 256, 1024) if m <= total]
    levels = [0.0] + [float(born[m - 2]) for m in marks if m - 2 < len(born)]

    def draw(t, lay):
        ts = t * speed
        spec = FrameSpec()
        spec.walls = fx.cage_walls(cages, track.opened, ts, lay, keep=True)
        pos, k = eng.at(track, ts)
        spec.balls = lay.px(pos)
        spec.ball_colors = theme.gradient(0.2 + 0.8 * k / max(1, n))
        spec.ball_radius = max(4.0, 11 - 1.2 * math.log2(max(1, len(pos)))) * lay.u
        return spec

    def counter(t):
        c = 1 + int(np.searchsorted(born, t, side="right"))
        return f"{min(c, MAX_BALLS):,} ball{'s' if c != 1 else ''}"

    show = fmt_event.Show(
        question="Every escape makes a twin. How many balls?",
        draw=draw, counter=counter, hits=hits, payoff=payoff,
        answer="Doubling at every ring: a swarm from one ball.",
        answer_counter=counter(P), levels=levels)
    return fmt_event.scene(recipe, w, h, fps, show)
