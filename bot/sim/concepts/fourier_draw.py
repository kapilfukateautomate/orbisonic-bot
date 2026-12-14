"""fourier_draw: a chain of spinning circles, each one riding on the last, draws a shape.
With 3 circles the drawing is a rough blob; every round adds more circles and the shape gets
sharper, until with dozens of circles it is (almost) perfect. This is a Fourier series: any
closed drawing can be made from circles spinning at whole-number speeds.

Runs on the shared satisfying format (bot/sim/fmt.py): each round draws over the faded tries
before it, so the finished picture shows the shape getting sharper.
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "fourier_draw"
FAMILY = "gears"
FINGERPRINT = ["shape", "rounds"]
SAMPLES = 1024
SHAPES = ["heart", "star", "infinity", "trefoil"]          # square dropped: it looked plain
NAMES = {"heart": "a heart", "star": "a star", "square": "a square", "infinity": "infinity",
         "trefoil": "a three-leaf knot"}
PEN_PTS = 900                     # points along each round's drawing
GHOST = 0.3                       # earlier tries stay, dimmed
SIZE = 0.82


def random_params(rng):
    rounds = [[2, 5, 15, 60], [3, 8, 25, 80], [1, 4, 12, 40, 120], [2, 6, 20, 100]][int(rng.integers(4))]
    return {
        "shape": str(rng.choice(SHAPES)),
        "rounds": rounds,
        "answer": "Any drawing is just circles spinning.",
    }


def final_count(recipe):
    return int(recipe["rounds"][-1])


def target(shape, n=SAMPLES):
    """The shape as n complex points (one closed loop, roughly within radius 1)."""
    s = np.linspace(0, 2 * np.pi, n, endpoint=False)
    if shape == "heart":
        z = 16 * np.sin(s) ** 3 + 1j * (13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s))
        z = z / 17
    elif shape == "star":
        k = np.arange(10)
        r = np.where(k % 2 == 0, 1.0, 0.42)
        corners = r * np.exp(1j * (np.pi / 2 + k * np.pi / 5))
        z = _polygon(np.append(corners, corners[0]), n)
    elif shape == "square":
        c = np.array([1 + 1j, -1 + 1j, -1 - 1j, 1 - 1j, 1 + 1j]) * 0.8
        z = _polygon(c, n)
    elif shape == "infinity":
        z = (np.cos(s) + 1j * np.sin(s) * np.cos(s)) / (1 + np.sin(s) ** 2) * 1.1
    else:                                                   # trefoil
        z = (np.sin(s) + 2 * np.sin(2 * s)) - 1j * (np.cos(s) - 2 * np.cos(2 * s))
        z = z / 3
    return z - z.mean()


def _polygon(corners, n):
    return _resample(np.concatenate([np.linspace(a, b, 200, endpoint=False) for a, b in zip(corners, corners[1:])]), n)


def _resample(path, n):
    d = np.concatenate([[0], np.cumsum(np.abs(np.diff(path)))])
    s = np.linspace(0, d[-1], n, endpoint=False)
    return np.interp(s, d, path.real) + 1j * np.interp(s, d, path.imag)


def series(z):
    """Fourier coefficients sorted biggest first: (frequency, coefficient)."""
    n = len(z)
    c = np.fft.fft(z) / n
    k = np.fft.fftfreq(n, 1 / n).astype(int)
    order = np.argsort(-np.abs(c))
    return k[order], c[order]


def build(recipe, w, h, fps):
    shape = recipe["shape"]
    rounds = list(recipe["rounds"])
    freqs, coefs = series(target(shape))
    zmax = np.abs(target(shape)).max()
    scale = SIZE / max(1.0, zmax)
    s = np.linspace(0, 1, PEN_PTS)
    E = np.exp(2j * np.pi * np.outer(s, freqs[:max(rounds)]))            # (PEN_PTS, K)

    def pen(K):
        z = (E[:, :K] * coefs[:K]).sum(1) * scale
        return np.stack([z.real, z.imag], 1)

    curves = [pen(K) for K in rounds]
    cols = theme.gradient(0.3 + 0.7 * s)
    last = len(rounds) - 1
    ghost = cols * GHOST
    look = fmt.Look(paths=curves, colors=[ghost] * last + [cols], width=1.8, alpha=0.9, spin=0.0)
    weights = np.array([0.75 + 0.15 * j for j in range(len(rounds))])
    ends = np.cumsum(weights / weights.sum())
    starts = np.concatenate([[0.0], ends[:-1]])
    circle = np.linspace(0, 2 * np.pi, 49)

    def draw(u, lay):
        j = last if u >= 1 else min(last, int(np.searchsorted(ends, u, side="right")))
        p = 1.0 if u >= 1 else (u - starts[j]) / (ends[j] - starts[j])
        p = 0.15 * p * p * (3 - 2 * p) + 0.85 * p                          # gentle start, steady finish
        m = PEN_PTS if u >= 1 else max(0, int(p * (PEN_PTS - 1)) + 1)
        paths = curves[:j] + ([curves[j][:m]] if m >= 2 else [])
        pc = [ghost] * j + ([cols[:m]] if m >= 2 else [])
        spec = fmt.flat(fmt.Look(paths=paths, colors=pc, width=look.width, alpha=look.alpha, spin=0.0), lay)
        K = rounds[j]
        terms = coefs[:K] * np.exp(2j * np.pi * freqs[:K] * p) * scale
        chain = np.concatenate([[0], np.cumsum(terms)])
        centres = np.stack([chain.real, chain.imag], 1)
        shown = min(K, 40)
        walls = []
        for k in range(shown):
            r = abs(coefs[k]) * scale
            if r * lay.scale < 1.2 * lay.u:
                continue
            ring = centres[k] + r * np.stack([np.cos(circle), np.sin(circle)], 1)
            walls.append(Wall(lay.px(ring), theme.wall(), 1.3 * lay.u, 0.28 if k else 0.45, closed=True))
        walls.append(Wall(lay.px(centres[:shown + 1]), theme.gradient([0.6])[0], 1.5 * lay.u, 0.55))
        spec.walls = walls
        spec.balls = lay.px(centres[-1:])
        spec.ball_colors = theme.gradient([1.0])
        spec.ball_radius = 6 * lay.u
        spec.question = "Spinning circles. What will they draw?" if j == 0 else "Now with more circles..."
        spec.counter = f"{K} circle{'s' if K > 1 else ''}"
        return spec

    notes = []
    for j in range(len(rounds)):
        for m in range(1, 24):
            z = curves[j][int(m / 24 * (PEN_PTS - 1))]
            notes.append((starts[j] + (ends[j] - starts[j]) * m / 24, float((np.arctan2(z[1], z[0]) / (2 * np.pi)) % 1),
                          float(np.clip(0.5 + z[0] * 0.4, 0, 1)), 0.6))
        notes.append((float(ends[j]), 0.0, 0.5, 1.0))
    words = fmt.Words(hook_counter=f"{rounds[-1]} circles", finale=f"{rounds[-1]} spinning circles: {NAMES[shape]}.",
                      finale_counter=" → ".join(str(K) for K in rounds) + " circles", answer=recipe["answer"],
                      end_counter="a Fourier series")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
