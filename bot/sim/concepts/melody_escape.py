"""melody_escape: one ball inside many spinning rings, each with one gap. Gravity pulls it, it
bounces (no energy lost), and EVERY BOUNCE PLAYS THE NEXT NOTE of a public-domain tune. When it
finds a gap it slips into the next ring and the old ring fades away. The tune's name is
revealed at the end.

Owner, 11 Dec 2026: the ball MUST get out of the last ring at the end (it then stays on screen,
ringed, while the last ring fades), at least 9-10 rings, and all the gaps lined up in one
direction, turning together ("the same exit in parallel").
"""

import math

import numpy as np

from .. import fmt_event
from ..engines import cages as eng
from ..engines import melodies
from ..scene import FrameSpec
from . import _cagefx as fx

NAME = "melody_escape"
FAMILY = "escapes"
FORMAT = "event"
DURATION = 40
FINGERPRINT = ["tune", "rings"]


def random_params(rng):
    return {"tune": str(rng.choice(sorted(melodies.TUNES))), "rings": int(rng.choice([10, 12, 14])),
            "gap": float(rng.choice([0.35, 0.45]))}


def final_count(recipe):
    return int(recipe["rings"])


def build(recipe, w, h, fps):
    n = int(recipe["rings"])
    tune = recipe["tune"]
    seed = int(recipe.get("seed", 1))
    rng = np.random.default_rng(seed)
    v0 = eng.start_speed(fx.GRAVITY, 0.4)

    def setup(attempt):
        a = rng.uniform(0, 2 * math.pi)
        cages = eng.nested(n, 0.14, 0.98, 0, 0.8, float(recipe.get("gap", 0.45)), seed + 101 * attempt,
                           aligned=True)                     # owner: all exits lined up
        return cages, [[0.0, 0.0]], [[v0 * math.cos(a), v0 * math.sin(a)]]
    cages, track, speed, t_out = fx.escape_run(recipe, setup, max_balls=1)
    P = fmt_event.play_seconds(recipe)
    t_stop = min(t_out + 0.02, float(track.t[-1])) if t_out < math.inf else float(track.t[-1])

    def pitch_of(i, cage):
        return melodies.pitch01(tune, i), 1.0, melodies.semis_g3(melodies.note(tune, i))
    hits = fx.hits_from(track, speed, P, pitch_of, limit_gap=0.09)
    payoff = min(P - 0.05, (t_out if t_out < math.inf else track.done) / speed)
    hits = [hh for hh in hits if hh[0] <= payoff]

    cam = fx.follow_zoom(cages, track.opened, speed, P)

    def draw(t, lay):
        lay = fx.zoomed(lay, cam(t))                                 # follow camera (owner, 17 Dec)
        ts = t * speed
        spec = FrameSpec()
        spec.walls = fx.cage_walls(cages, track.opened, ts, lay)    # the last ring fades away
        pos, _ = eng.at(track, min(ts, t_stop))                      # the ball stops just outside
        spec.balls = lay.px(pos)
        spec.ball_colors = np.ones((len(pos), 3))
        spec.ball_radius = fx.ball_px_radius(lay, 13)
        if t >= payoff and t_out < math.inf and len(pos):
            spec.walls.append(fx.winner_ring(spec.balls[0], (1.0, 1.0, 1.0), t - payoff, lay))
        return spec

    def counter(t):
        left = n - fx.opened_count(track.opened, t * speed)
        if left == 0:
            return "it got out!"
        return f"{left} ring{'s' if left != 1 else ''} left"

    show = fmt_event.Show(
        question="Every bounce plays one note. Name the song?",
        draw=draw, counter=counter, hits=hits, payoff=payoff,
        answer=f"It was {melodies.TUNES[tune]['name']}!",
        answer_counter=melodies.TUNES[tune]["by"], levels=[], pad=False,
        music=True)                     # the notes ARE the idea here (name the song); no pad
    return fmt_event.scene(recipe, w, h, fps, show)
