"""pi_blocks: a small block rests between a wall and a much heavier block that slides in. Every
collision is perfectly elastic (no energy lost). Count every hit, block-block and block-wall:
if the big block is 100^k times heavier, the count is the first k+1 digits of pi
(G. Galperin, 2003). Underneath, each hit is drawn as one step around a circle (the speeds kept
in energy units), which is exactly why pi appears.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import blocks
from ..scene import FrameSpec, Stroke, Wall

NAME = "pi_blocks"
FAMILY = "bouncing"
FORMAT = "event"
DURATION = 36
FINGERPRINT = ["power"]
XMAX = 3.2               # simulation lengths shown across the screen
W_SMALL = 0.25


def random_params(rng):
    return {"power": int(rng.choice([2, 3, 4]))}


def final_count(recipe):
    return blocks.count(100 ** int(recipe["power"]))


def build(recipe, w, h, fps):
    k = int(recipe["power"])
    ratio = 100 ** k
    sim = blocks.collide(ratio, w_small=W_SMALL)
    T, kinds = sim[0], sim[5]
    n_hits = len(T) - 1
    P = fmt_event.play_seconds(recipe)
    to_play, to_sim = fmt_event.warp(T[1:], P, start=1.6, end=0.86, k=0.35)
    t_end_play = float(to_play(T[-1]))
    t_first_play = float(to_play(T[1]))
    phase = blocks.phase_points(sim, ratio) / np.sqrt(ratio)        # on the unit circle
    w_big = W_SMALL * (1.0 + 0.35 * k)
    sc = 1.84 / XMAX
    floor_y = 0.25
    ring_c, ring_r = np.array([0.0, -0.48]), 0.4
    ring = fmt_event.circle(ring_r, 160, *ring_c)
    small_col = tuple(float(c) for c in theme.gradient(0.95))
    big_col = tuple(float(c) for c in theme.gradient(0.45))

    def sim_time(t):
        if t <= t_first_play:                              # the approach: real speed
            return T[1] * t / t_first_play
        if t >= t_end_play:                                # after the last hit: real speed again
            return T[-1] + (t - t_end_play) * 0.6
        return to_sim(t)

    def box(x_left, size):
        x0 = -0.92 + x_left * sc
        return np.array([[x0, floor_y], [x0 + size * sc, floor_y], [x0 + size * sc, floor_y + size * sc],
                         [x0, floor_y + size * sc], [x0, floor_y]])

    def hits_so_far(ts):
        return int(np.searchsorted(T, ts, side="right")) - 1

    def draw(t, lay):
        ts = sim_time(t)
        x1, x2 = blocks.positions(sim, ts)
        spec = FrameSpec()
        spec.walls = [Wall(lay.px(np.array([[-0.92, floor_y], [0.98, floor_y]])), theme.wall(), 2.5 * lay.u, 0.8),
                      Wall(lay.px(np.array([[-0.92, floor_y], [-0.92, floor_y + 0.7]])), theme.wall(), 4 * lay.u, 0.9)]
        spec.strokes = [Stroke(lay.px(box(x1, W_SMALL)), small_col, 3.5 * lay.u, 1.0)]
        if -0.92 + x2 * sc < 1.2:
            spec.strokes.append(Stroke(lay.px(box(x2, w_big)), big_col, 4 * lay.u, 1.0))
        m = hits_so_far(ts)
        spec.walls.append(Wall(lay.px(ring), theme.wall(), 1.4 * lay.u, 0.3, True))
        if m > 0:
            path = ring_c + phase[:m + 1] * ring_r
            spec.strokes += fmt_event.rainbow(lay.px(path), 1.6 * lay.u, 0.85, n=24)
            spec.balls = lay.px(path[-1:])
            spec.ball_colors = np.ones((1, 3))
            spec.ball_radius = 6 * lay.u
        return spec

    def counter(t):
        m = hits_so_far(sim_time(t))
        return f"{m:,} hit{'s' if m != 1 else ''}"

    hits = []
    play_t = to_play(T[1:])
    for i, (tp, kd) in enumerate(zip(play_t, kinds[1:])):
        hits.append((float(tp), 0.85 if kd == "block" else 0.25, 0.3 if kd == "wall" else 0.55, 0.9))
    digits = str(n_hits)
    show = fmt_event.Show(
        question=f"The big block is {ratio:,}× heavier. How many hits?",
        draw=draw, counter=counter, hits=hits, payoff=t_end_play,
        answer=f"{n_hits:,} hits: the digits of π!",
        answer_counter=f"π = {digits[0]}.{digits[1:]}...",
        levels=[])
    return fmt_event.scene(recipe, w, h, fps, show)
