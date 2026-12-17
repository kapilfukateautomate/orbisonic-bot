"""shape_cages: one ball inside nested spinning SHAPES (a triangle inside a square inside a
pentagon ... ), each with one gap. When the ball slips through a gap that shape fades away
(a chime); corners send the ball off at wild angles, so every run is different.

Owner, 11 Dec 2026: the ball MUST get out at the end (it then stays on screen, ringed, while the
last shape fades), at least 10 shapes, and all the gaps lined up in one direction, turning
together ("the same exit in parallel").
"""

import math

import numpy as np

from .. import fmt_event
from ..engines import cages as eng
from ..scene import FrameSpec
from . import _cagefx as fx

NAME = "shape_cages"
FAMILY = "escapes"
FORMAT = "event"
DURATION = 36
FINGERPRINT = ["first", "count"]
SHAPE_NAMES = {3: "triangle", 4: "square", 5: "pentagon", 6: "hexagon", 7: "heptagon", 8: "octagon",
               9: "nonagon", 10: "decagon", 11: "11-gon", 12: "12-gon", 13: "13-gon", 14: "14-gon"}
GAP = 0.45


def random_params(rng):
    return {"first": int(rng.choice([3, 4])), "count": int(rng.choice([10, 11])),
            "spin": float(rng.choice([0.7, 0.9, 1.1]))}


def final_count(recipe):
    return int(recipe["count"])


def build(recipe, w, h, fps):
    n = int(recipe["count"])
    first = int(recipe["first"])
    seed = int(recipe.get("seed", 1))
    sides = [first + i for i in range(n)]
    rng = np.random.default_rng(seed)
    v0 = eng.start_speed(fx.GRAVITY, 0.45)

    def setup(attempt):
        a = rng.uniform(0, 2 * math.pi)
        cages = eng.nested(n, 0.16, 0.98, 0, float(recipe.get("spin", 0.9)), GAP, seed + 101 * attempt,
                           sides_list=sides, aligned=True)
        return cages, [[0.0, 0.02]], [[v0 * math.cos(a), v0 * math.sin(a)]]
    cages, track, speed, t_out = fx.escape_run(recipe, setup, max_balls=1)
    P = fmt_event.play_seconds(recipe)
    t_stop = min(t_out + 0.02, float(track.t[-1])) if t_out < math.inf else float(track.t[-1])

    hits = fx.hits_from(track, speed, P, lambda i, cage: (0.5, 0.9, None), limit_gap=0.07)
    payoff = min(P - 0.05, (t_out if t_out < math.inf else track.done) / speed)
    hits = [hh for hh in hits if hh[0] <= payoff]
    levels = [o / speed for o in track.opened if o < math.inf]

    cam = fx.follow_zoom(cages, track.opened, speed, P)

    def draw(t, lay):
        lay = fx.zoomed(lay, cam(t))                                 # follow camera (owner, 17 Dec)
        ts = t * speed
        spec = FrameSpec()
        spec.walls = fx.cage_walls(cages, track.opened, ts, lay)    # the last shape fades away
        pos, _ = eng.at(track, min(ts, t_stop))                      # the ball stops just outside
        spec.balls = lay.px(pos)
        spec.ball_colors = np.ones((len(pos), 3))
        spec.ball_radius = fx.ball_px_radius(lay, 12)
        if t >= payoff and t_out < math.inf and len(pos):
            spec.walls.append(fx.winner_ring(spec.balls[0], (1.0, 1.0, 1.0), t - payoff, lay))
        return spec

    def counter(t):
        k = fx.opened_count(track.opened, min(t * speed, t_stop))
        if k >= n:
            return "free!"
        return f"inside the {SHAPE_NAMES.get(sides[k], str(sides[k]) + '-gon')}"

    show = fmt_event.Show(
        question=f"A ball inside {n} spinning shapes. Can it escape?",
        draw=draw, counter=counter, hits=hits, payoff=payoff, chimes=levels,
        answer="Corners scatter it: no two runs are the same.",
        answer_counter=f"{fx.opened_count(track.opened, t_stop)} of {n} shapes opened",
        levels=[0.0] + levels[:fmt_event.MAX_DOTS - 1])
    return fmt_event.scene(recipe, w, h, fps, show)
