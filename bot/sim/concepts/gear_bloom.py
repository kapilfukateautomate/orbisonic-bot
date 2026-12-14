"""gear_bloom: a gear rolls inside a ring and a pen on it draws. It starts with one slow petal,
speeds up until hundreds of petals fill the ring, a second gear lays a new lace on top, and the
finished bloom lifts into 3D, turns and breathes. The hook (first 3 s) shows that finale.
Real rule: when the tooth counts share no factor, the pen draws one petal per ring tooth and
closes exactly.

Runs on the shared satisfying format (bot/sim/fmt.py): this file only says what the finished
bloom looks like and how it is drawn step by step."""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall
from .spirograph import Layer, inside_params as _spiro_params

NAME = "gear_bloom"
FAMILY = "gears"
FINGERPRINT = ["ring", "gears", "pens"]
SPLIT = 0.55                     # build progress where the second gear starts


def random_params(rng):
    p = _spiro_params(rng)
    p["answer"] = "Two gears. Every petal lands exactly."
    return p


def final_count(recipe):
    """Petals in the finished bloom: one per ring tooth for each of the two gears."""
    return 2 * int(recipe["ring"])


def _grow(u, k=4.0):                       # 0..1 -> 0..1, very slow start, fast finish
    u = min(1.0, max(0.0, u))
    return (math.exp(k * u) - 1) / (math.exp(k) - 1)


def _ungrow(v, k):                         # inverse of _grow
    return math.log(1 + v * (math.exp(k) - 1)) / k


def build(recipe, w, h, fps):
    ring, gears, pens = int(recipe["ring"]), list(recipe["gears"]), list(recipe["pens"])
    total_petals = final_count(recipe)
    layers = [Layer(ring, g, p, 0, 1) for g, p in zip(gears, pens)]
    curves, cols = [], []
    for j, L in enumerate(layers):
        n = int(min(24000, max(4000, L.r * 140)))
        th = np.linspace(0, L.total, n)
        curves.append(L.pen(th))
        f = th / L.total
        cols.append(theme.gradient(0.35 + 0.65 * (f if j == 0 else 1 - f)))
    look = fmt.Look(paths=curves, colors=cols, width=2.2)
    circle = np.linspace(0, 2 * np.pi, 181)
    ring_pts = np.stack([np.cos(circle), np.sin(circle)], 1)

    def drawn(u):
        """how much of each gear's curve is drawn at build progress u (0..1)."""
        return [_grow(u / SPLIT), _grow((u - SPLIT) / (1 - SPLIT), 3.0)]

    def draw(u, lay):
        fr = drawn(u)
        paths, pc = [], []
        for j in range(2):
            if fr[j] > 0:
                m = max(2, int(len(curves[j]) * fr[j]))
                paths.append(curves[j][:m])
                pc.append(cols[j][:m])
        spec = fmt.look_spec(fmt.Look(paths=paths, colors=pc, width=look.width), 0.0, 0.0, lay)
        j = 0 if u < SPLIT else 1
        L = layers[j]
        th = fr[j] * L.total
        gear = L.centre(th) + L.r / L.R * ring_pts
        pen = L.pen(th)
        spec.walls = [Wall(lay.px(ring_pts), theme.wall(), 2 * lay.u, 0.35, closed=True),
                      Wall(lay.px(gear), theme.wall(), 1.6 * lay.u, 0.45, closed=False)]
        spec.balls = lay.px(pen[None, :])
        spec.ball_colors = theme.gradient([1.0])
        spec.ball_radius = 6 * lay.u
        petals = int(fr[j] * ring)
        spec.question = ("One gear, one pen…" if j == 0 and petals < 3 else
                         "Petal after petal…" if j == 0 else "Now a second gear…")
        spec.counter = f"{petals} petals" if j == 0 else f"{ring} + {petals} petals"
        return spec

    # a soft note as each new petal closes (the format thins them to a calm pace)
    notes = []
    for u0, span, k in ((0.0, SPLIT, 4.0), (SPLIT, 1 - SPLIT, 3.0)):
        for p in range(ring):
            u = u0 + span * _ungrow((p + 1) / ring, k)
            notes.append((u, (p % 9) / 8, 0.5 + 0.3 * math.cos(2 * math.pi * p / ring), 0.6))

    words = fmt.Words(hook_counter=f"{total_petals} petals", finale="Every petal lands exactly.",
                      finale_counter=f"{total_petals} petals", answer=recipe["answer"],
                      end_counter="it always closes")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
