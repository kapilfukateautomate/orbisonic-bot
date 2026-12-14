"""langtons_ant: an ant on a grid of tiles. On a dark tile it turns right, on a lit tile left;
it flips the tile and steps forward. That is the whole rule (Chris Langton, 1986). For about
10,000 steps it scribbles chaos, then suddenly it builds a straight 'highway' that repeats
every 104 steps, forever. Cousins with more colours (rules like LLRR) grow other shapes.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import grid
from ..scene import FrameSpec

NAME = "langtons_ant"
FAMILY = "numbers"
FORMAT = "event"
DURATION = 34
FINGERPRINT = ["rule"]
RULES = {"RL": 11_400, "LLRR": 26_000, "RLLR": 30_000, "LRRL": 26_000}


def random_params(rng):
    return {"rule": str(rng.choice(["RL", "RL", "LLRR", "RLLR", "LRRL"]))}


def final_count(recipe):
    return RULES[recipe["rule"]]


def build(recipe, w, h, fps):
    rule = recipe["rule"]
    S = RULES[rule]
    xs, ys, cols = grid.run(rule, S)
    hw = grid.highway_start(xs, ys) if rule == "RL" else None
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    span = max(xs.max() - xs.min(), ys.max() - ys.min()) + 2
    cell = 1.84 / span
    k = len(rule)
    palette = np.array([theme.gradient(0.3 + 0.7 * c / max(1, k - 1)) for c in range(k)])
    P = fmt_event.play_seconds(recipe)
    t0, t1 = 0.6, 0.88 * P

    def steps(t):
        f = np.clip((t - t0) / (t1 - t0), 0, 1)
        return int(S * f ** 2.0)

    def unit(x, y):
        return np.stack([(x - cx) * cell, (y - cy) * cell], -1)

    def draw(t, lay):
        s = steps(t)
        spec = FrameSpec()
        st = grid.state(xs, ys, cols, s)
        if len(st):
            spec.balls = lay.px(unit(st[:, 0], st[:, 1]))
            spec.ball_colors = palette[st[:, 2]] * 0.85
            spec.ball_radius = max(1.0, 0.42 * cell * lay.scale)
        ant = lay.px(unit(np.array([xs[s]]), np.array([ys[s]])))
        spec.balls = np.vstack([spec.balls, ant]) if len(spec.balls) else ant
        spec.ball_colors = np.vstack([spec.ball_colors, [[1.0, 1.0, 1.0]]]) if len(spec.ball_colors) else np.ones((1, 3))
        if not len(st):
            spec.ball_radius = max(1.0, 0.42 * cell * lay.scale)
        spec.bursts = [(float(ant[0, 0]), float(ant[0, 1]), 30 * lay.u, 0.4, (1.0, 1.0, 1.0))]
        return spec

    def counter(t):
        s = steps(t)
        tag = " · highway!" if hw is not None and s >= hw else ""
        return f"step {s:,}{tag}"

    hits = []
    for tt in np.arange(t0, t1, 0.09):
        s = steps(tt)
        hits.append((float(tt), float(cols[min(s, S - 1)] / max(1, k - 1)) * 0.6 + 0.2,
                     float(np.clip(0.5 + (xs[s] - cx) * cell * 0.45, 0, 1)), 0.5))
    if hw is not None:
        t_hw = t0 + (t1 - t0) * (hw / S) ** 0.5
        payoff = float(t_hw)
        answer = "Chaos for ~10,000 steps, then a highway. Always."
    else:
        payoff = t1
        answer = f"Rule {rule}: one tiny rule, a whole shape."
    show = fmt_event.Show(
        question="An ant flips tiles and turns. Chaos or order?",
        draw=draw, counter=counter, hits=hits, payoff=payoff,
        answer=answer, answer_counter="Langton's ant (1986)", levels=[])
    return fmt_event.scene(recipe, w, h, fps, show)
