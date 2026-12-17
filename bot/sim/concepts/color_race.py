"""color_race: three coloured balls start at the same spot inside the same spinning rings, each
thrown in a slightly different direction. No ball touches another; only luck with the gaps
decides. Which colour gets out of every ring first? Each ring a ball passes plays a note.

Owner, 11 Dec 2026: only 3 balls, and the ending must make sense: the counter shows the ring of
every ball, the race stops the moment the winner is out, and the winner stays on screen,
ringed and big, outside the rings, while the others wait where they were.
"""

import math

import numpy as np

from .. import fmt_event
from ..engines import cages as eng
from ..scene import FrameSpec
from . import _cagefx as fx

NAME = "color_race"
FAMILY = "races"
FORMAT = "event"
DURATION = 32
FINGERPRINT = ["rings", "spread"]
BALLS = 3
COLOURS = [("Pink", (1.0, 0.35, 0.75)), ("Cyan", (0.2, 0.95, 1.0)), ("Yellow", (1.0, 0.9, 0.2))]
SHOW_OUT_S = 0.02       # after the winner crosses the last ring, the race runs on this long, then stops
GAP = 0.45              # gap in each ring (radians); all gaps lined up (owner: same exit in parallel)


def random_params(rng):
    # owner, 11 Dec 2026: at least 9-10 rings
    return {"rings": int(rng.choice([10, 11])), "spread": float(rng.choice([0.3, 0.6, 1.0]))}


def final_count(recipe):
    return int(recipe["rings"])


def build(recipe, w, h, fps):
    n = int(recipe["rings"])
    seed = int(recipe.get("seed", 1))
    P = fmt_event.play_seconds(recipe)
    v0 = eng.start_speed(fx.GRAVITY, 0.45)
    rng = np.random.default_rng(seed)

    def setup(attempt):
        cages = eng.nested(n, 0.16, 0.98, 0, 0.75, GAP, seed + 101 * attempt, aligned=True)
        a0 = rng.uniform(0, 2 * math.pi)
        ang = a0 + np.linspace(-0.5, 0.5, BALLS) * float(recipe["spread"])
        return cages, np.zeros((BALLS, 2)), np.stack([v0 * np.cos(ang), v0 * np.sin(ang)], 1)
    # a race must have a winner, out of every ring near the end of the play
    cages, track, speed, t_out = fx.escape_run(recipe, setup, max_balls=BALLS)
    # ring of each ball over time (0 = innermost, n = out); a ball dropped far away counts as out
    K = np.full((len(track.t), BALLS), n)
    for j, (k, ids) in enumerate(zip(track.cage, track.ids)):
        K[j, ids] = k
    out = K.max(1) >= n
    j_win = int(np.argmax(out)) if out.any() else len(K) - 1
    winner = int(np.argmax(K[j_win])) if out.any() else int(np.argmax(K[-1]))
    t_win = float(track.t[j_win])
    t_stop = min(t_win + SHOW_OUT_S, float(track.t[-1]))
    j_stop = eng.sample(track, t_stop)
    payoff = min(P - 0.05, t_win / speed)
    cols = np.array([c for _, c in COLOURS])

    # a chime each time a ball gets through a ring; bounces are soft ticks (no music)
    chimes = [t / speed for t, c, x, y in sorted(track.escapes) if t <= t_win and t / speed < P]
    hits = [hh for hh in fx.hits_from(track, speed, P, lambda i, cage: (0.05 + 0.3 * cage / n, 0.35, None), 0.1)
             if hh[0] <= payoff]

    def frame_at(t):
        return min(eng.sample(track, t * speed), j_stop)

    cam = fx.follow_zoom(cages, track.opened, speed, P)

    def draw(t, lay):
        lay = fx.zoomed(lay, cam(min(t, payoff)))      # follow the leader (owner, 17 Dec 2026)
        j = frame_at(t)
        spec = FrameSpec()
        spec.walls = fx.cage_walls(cages, track.opened, track.t[j], lay, keep=True)
        ids = track.ids[j]
        spec.balls = lay.px(track.pos[j])
        spec.ball_colors = cols[ids]
        spec.ball_radius = fx.ball_px_radius(lay, 15)
        if t >= payoff and out.any():                         # the winner: a ring of its colour
            m = np.flatnonzero(ids == winner)
            if len(m):
                spec.walls.append(fx.winner_ring(spec.balls[m[0]], cols[winner], t - payoff, lay))
        return spec

    def counter(t):
        k = K[frame_at(t)]
        if t >= payoff and out.any():
            return f"{COLOURS[winner][0]} is out!"
        return " · ".join(f"{COLOURS[b][0]} {int(k[b])}" for b in range(BALLS))    # rings passed

    name = COLOURS[winner][0]
    show = fmt_event.Show(
        question=f"3 balls, {n} spinning rings. Who escapes first?",
        draw=draw, counter=counter, hits=hits, payoff=payoff, chimes=chimes,
        answer=f"{name} wins!" if out.any() else f"{name} got furthest!",
        answer_counter="same start, tiny differences, a new winner",
        levels=[])
    return fmt_event.scene(recipe, w, h, fps, show)
