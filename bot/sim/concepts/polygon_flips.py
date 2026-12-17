"""polygon_flips: one hexagon shrinks, then six copies FLIP out over its six edges like cards.
Seven hexagons, and together they cover the same area as the one before. Do it again to every
hexagon: 49, 343, 2,401 ... 823,543. The outline stops being a hexagon and becomes a fractal
coastline: the Gosper island.

Owner, 11 Dec 2026: a chime when each level is done, no music, and a big, complex, beautiful
shape at the end. Every hexagon is coloured by which of the first seven it came from (and
shaded by which of the next seven), so the final island shows seven islands, each made of seven
islands: the self-similar structure is visible. 7 levels (823,543 hexagons), bright to the end.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import copies
from ..scene import FrameSpec, Stroke

NAME = "polygon_flips"
FAMILY = "fractals"
FORMAT = "event"
DURATION = 28
FINGERPRINT = ["levels", "tilt"]
FLIP_LEVELS = 5          # flips are drawn as hexagons up to here; deeper levels as glowing dust


def random_params(rng):
    return {"levels": 7, "tilt": float(rng.choice([0.0, 0.26, 0.52]))}


def final_count(recipe):
    return 7 ** int(recipe["levels"])


def _turn(p, a):
    c, s = np.cos(a), np.sin(a)
    q = p.copy()
    q[..., 0], q[..., 1] = c * p[..., 0] - s * p[..., 1], s * p[..., 0] + c * p[..., 1]
    return q


def build(recipe, w, h, fps):
    L = int(recipe["levels"])
    tilt = float(recipe["tilt"])
    P = fmt_event.play_seconds(recipe)
    edges, at = fmt_event.level_clock(L, P, end=0.86, speedup=0.45)
    dust = {k: copies.gosper_level(k)[0] for k in range(FLIP_LEVELS + 1, L + 1)}
    R = 1.0
    hues = np.array([theme.gradient(0.1 + 0.9 * i / 6) for i in range(7)], float)
    shade = 0.62 + 0.38 * np.arange(7) / 6

    def flip_colors(k):
        """Colour of every hexagon of gosper_morph(k) (children listed kid by kid)."""
        if k <= 1:
            return hues
        M = 7 ** (k - 1)
        parent = np.arange(7 * M) % M
        top = parent // 7 ** (k - 2)
        sec = (parent // 7 ** (k - 3)) % 7 if k >= 3 else np.arange(7 * M) // M
        return hues[top] * shade[sec][:, None]

    def dust_colors(k):
        i = np.arange(7 ** k)
        return hues[i // 7 ** (k - 1)] * shade[(i // 7 ** (k - 2)) % 7][:, None]
    dust_cols = {k: dust_colors(k) for k in dust}

    def level_colors(j):
        """Colours of the hexagons of gosper_level(j) (while they shrink, before the flips)."""
        if j == 0:
            return hues[3:4]
        if j == 1:
            return hues
        return dust_colors(j)

    def hexes(k, s):
        return _turn(copies.gosper_morph(k, s), tilt) * R

    def draw(t, lay):
        k, s = at(t)
        spec = FrameSpec()
        if k <= FLIP_LEVELS:
            if k > 1:                                   # the level before, faint underneath
                old = _turn(copies.hex_vertices(*copies.gosper_level(k - 1)), tilt) * R
                spec.strokes.append(Stroke(lay.px(old), fmt_event.level_color(k - 2, L), 1.2 * lay.u, 0.25))
            width = max(1.0, 3.2 - 0.45 * k) * lay.u
            if t < edges[0]:
                hx = _turn(copies.hex_vertices(*copies.gosper_level(0)), tilt) * R
                spec.strokes.append(Stroke(lay.px(hx), tuple(hues[3]), width, 0.95))
            else:
                hx = hexes(k, s)
                cols = flip_colors(k) if len(hx) == 7 ** k else level_colors(k - 1)
                for key in np.unique(np.round(cols, 4), axis=0):    # one stroke per colour
                    m = np.all(np.isclose(cols, key, atol=1e-4), 1)
                    spec.strokes.append(Stroke(lay.px(hx[m]), tuple(float(c) for c in key), width, 0.95))
        else:
            last = _turn(copies.hex_vertices(*copies.gosper_level(FLIP_LEVELS)), tilt) * R
            spec.strokes.append(Stroke(lay.px(last), tuple(hues[3]), 1.0 * lay.u, 0.5 * (1 - s) + 0.15))
            c = _turn(dust[k], tilt) * R
            m = max(1, int(len(c) * min(1.0, s * 1.3)))
            order = np.argsort(np.hypot(c[:, 0], c[:, 1]), kind="stable")[:m]
            spec.points = lay.px(c[order])
            spec.point_colors = dust_cols[k][order]
            spec.point_alpha = float(np.clip(30000 / len(c), 0.2, 1.2)) * (lay.w / 1080) ** 2 * 2
        return spec

    def count(t):
        k, s = at(t)
        return 7 ** (k if s >= 0.5 else k - 1)

    def counter(t):
        c = count(t)
        return f"{c:,} hexagon{'s' if c != 1 else ''}"

    show = fmt_event.Show(
        question="Every flip leaves a copy. What shape grows?",
        draw=draw, counter=counter, payoff=at.done(L),
        chimes=[at.start(k) for k in range(1, L + 1)], music=False,
        answer="Seven always fit in one: the Gosper island.",
        answer_counter=f"{7 ** L:,} hexagons, one fractal coast",
        levels=[0.0] + [at.done(k) for k in range(1, L + 1)])
    return fmt_event.scene(recipe, w, h, fps, show)
