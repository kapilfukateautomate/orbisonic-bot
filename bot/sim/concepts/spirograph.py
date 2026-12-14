"""spirograph: a gear rolls around the OUTSIDE of a ring; a pen on the gear draws. The tooth
counts share no common factor, so after exactly `gear` trips around the ring the pen is back
where it started and the lace closes perfectly, with one wave per ring tooth. A second gear
lays a second lace on top. (Gear Bloom rolls INSIDE the ring: a different picture.)

Runs on the shared satisfying format (bot/sim/fmt.py). `Layer` (inside rolling) stays here
because gear_bloom uses it.
"""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "spirograph"
FAMILY = "gears"
FINGERPRINT = ["ring", "gears", "pens"]
RINGS = [96, 120, 144, 150, 180, 200, 210, 240]
OUTER_RINGS = [48, 56, 60, 64, 72, 80, 84, 90]   # rings for gears rolling outside
SPLIT = 0.55                       # build progress where the second gear starts


def random_params(rng):
    """Gears 30-60 % of the ring rolling OUTSIDE it: few trips around, so the lace stays open
    and crisp, and wide enough to fill the screen (tiny gears on a big ring gave a thin band)."""
    ring = int(rng.choice(OUTER_RINGS))
    options = [g for g in range(int(ring * 0.3), int(ring * 0.6) + 1) if math.gcd(g, ring) == 1]
    gears = sorted(int(g) for g in rng.choice(options, size=2, replace=False))
    pens = [round(float(rng.uniform(0.6, 0.95)), 2) for _ in gears]      # pen hole inside the gear
    return {
        "ring": ring, "gears": gears, "pens": pens,
        "answer": "It always closes. Exactly.",
    }


def inside_params(rng):
    """Big gears rolling INSIDE the ring (Gear Bloom uses these)."""
    ring = int(rng.choice(RINGS))
    options = [g for g in range(int(ring * 0.3), int(ring * 0.75)) if math.gcd(g, ring) == 1]
    gears = sorted(int(g) for g in rng.choice(options, size=2, replace=False))
    pens = [round(float(rng.uniform(0.6, 0.95)), 2) for _ in gears]      # pen hole inside the gear
    return {
        "ring": ring, "gears": gears, "pens": pens,
        "answer": "It always closes. Exactly.",
    }


def final_count(recipe):
    return int(recipe["ring"])


def _ease(p):
    return 0.35 * p + 0.65 * p * p


def _uneased(x):
    return (-0.35 + np.sqrt(0.35 ** 2 + 4 * 0.65 * x)) / (2 * 0.65)


class Layer:
    def __init__(self, ring, gear, pen, t0, t1):
        self.R, self.r, self.d = ring, gear, pen * gear
        self.t0, self.t1 = t0, t1
        self.total = 2 * np.pi * gear                    # carrier angle until it closes

    def angle(self, t):
        p = np.clip((t - self.t0) / (self.t1 - self.t0), 0, 1)
        return self.total * _ease(p)

    def time_of(self, theta):
        return self.t0 + (self.t1 - self.t0) * _uneased(np.asarray(theta) / self.total)

    def pen(self, theta):
        theta = np.asarray(theta, float)
        k = (self.R - self.r) / self.r
        cx, cy = (self.R - self.r) * np.cos(theta), (self.R - self.r) * np.sin(theta)
        return np.stack([cx + self.d * np.cos(k * theta), cy - self.d * np.sin(k * theta)], -1) / self.R

    def centre(self, theta):
        return (self.R - self.r) / self.R * np.array([math.cos(theta), math.sin(theta)])


class Outer:
    """A gear of `gear` teeth rolling around the outside of a ring of `ring` teeth."""

    def __init__(self, ring, gear, pen):
        self.R, self.r, self.d = ring, gear, pen * gear
        self.total = 2 * np.pi * gear / math.gcd(ring, gear)

    def pen(self, theta):
        theta = np.asarray(theta, float)
        c = self.R + self.r
        return np.stack([c * np.cos(theta) - self.d * np.cos(c / self.r * theta),
                         c * np.sin(theta) - self.d * np.sin(c / self.r * theta)], -1) / self.R

    def centre(self, theta):
        return (self.R + self.r) / self.R * np.array([math.cos(theta), math.sin(theta)])


def article(n):
    """'a' or 'an' before a number said aloud (an 8, an 11, an 18, an 81, an 800...)."""
    s = str(int(n))
    return "an" if s.startswith("8") or s in ("11", "18") or (len(s) == 5 and s[:2] in ("11", "18")) else "a"


def build(recipe, w, h, fps):
    ring, gears, pens = int(recipe["ring"]), list(recipe["gears"]), list(recipe["pens"])
    teeth = int(recipe.get("teeth", 1))
    layers = [Outer(ring, g, p) for g, p in zip(gears, pens)][:2]
    extent = max((L.R + L.r + L.d) / L.R for L in layers) / 0.97
    curves, cols = [], []
    for j, L in enumerate(layers):
        n = int(min(24000, max(4000, L.r * 140)))
        th = np.linspace(0, L.total, n)
        curves.append(L.pen(th) / extent)
        f = th / L.total
        cols.append(theme.gradient(0.35 + 0.65 * (f if j == 0 else 1 - f)))
    look = fmt.Look(paths=curves, colors=cols, width=2.0)
    circle = np.linspace(0, 2 * np.pi, 181)
    unit = np.stack([np.cos(circle), np.sin(circle)], 1)
    ring_pts = unit / extent

    def drawn(u):
        return [fmt.grow(u / SPLIT, 4.0), fmt.grow((u - SPLIT) / (1 - SPLIT), 3.0)][:len(layers)]

    def draw(u, lay):
        fr = drawn(u)
        spec = fmt.flat(fmt.part(look, [len(c) * f if f > 0 else 0 for c, f in zip(curves, fr)]), lay)
        j = 0 if (u < SPLIT or len(layers) == 1) else 1
        L = layers[j]
        th = fr[j] * L.total
        gear = (L.centre(th) + L.r / L.R * unit) / extent
        pen = L.pen(th) / extent
        spec.walls = [Wall(lay.px(ring_pts), theme.wall(), 2 * lay.u, 0.4, closed=True),
                      Wall(lay.px(gear), theme.wall(), 1.6 * lay.u, 0.45, closed=False),
                      Wall(lay.px(np.stack([L.centre(th) / extent, pen])), theme.wall(), 1.2 * lay.u, 0.4)]
        spec.balls = lay.px(pen[None, :])
        spec.ball_colors = theme.gradient([1.0])
        spec.ball_radius = 6 * lay.u
        waves = int(fr[j] * ring)
        g_teeth = L.r * teeth
        if j == 0:
            spec.question = (f"{article(g_teeth).capitalize()} {g_teeth}-tooth gear rolls around "
                             f"{article(ring * teeth)} {ring * teeth}-tooth ring.")
            spec.counter = f"{waves} waves"
        else:
            spec.question = f"Now {article(g_teeth)} {g_teeth}-tooth gear."
            spec.counter = f"{ring} + {waves} waves"
        return spec

    notes = []
    for j, (u0, span, k) in enumerate(((0.0, SPLIT, 4.0), (SPLIT, 1 - SPLIT, 3.0))[:len(layers)]):
        for p in range(ring):
            u = u0 + span * fmt.ungrow((p + 1) / ring, k)
            notes.append((u, (p % 9) / 8, 0.5 + 0.3 * math.cos(2 * math.pi * p / ring), 0.6 if j == 0 else 0.5))

    total = ring * len(layers)
    words = fmt.Words(hook_counter=f"{total} waves", finale="Every wave lands exactly.",
                      finale_counter=f"{len(layers)} gears, {total} waves", answer=recipe["answer"],
                      end_counter="whole numbers always close")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
