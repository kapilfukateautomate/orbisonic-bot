"""snowflake: a real model of snow crystal growth (Clifford Reiter's cellular model, 2005).

Water vapour sits on a hexagonal grid (ice's own lattice is hexagonal). Each step the vapour
drifts (averages with its 6 neighbours), and a cell freezes only where it touches ice that is
already there. Nothing tells the crystal to grow six arms: the vapour runs out in the gaps
between the tips, so the tips race ahead and branch, the same in all six directions.

Runs on the shared satisfying format (bot/sim/fmt.py): one frozen seed, then the crystal grows
cell by cell in the order the model froze them; the finished flake lifts into 3D.
"""

import functools
import math

import numpy as np

from .. import fmt, theme

NAME = "snowflake"
FAMILY = "growth"
FINGERPRINT = ["form", "size"]
# (beta = vapour in the air, gamma = vapour added where ice touches), alpha = 1 (drift strength)
FORMS = {
    "stellar": (0.40, 0.001),
    "fern": (0.40, 0.0001),
    "sector": (0.50, 0.003),
    "dendrite": (0.35, 0.0005),
}
ALPHA = 1.0
MAX_STEPS = 20000
R = 0.96                       # flake radius in unit coords
SEED_U = 0.06                  # build progress spent on the first tiny hexagon


def random_params(rng):
    return {
        "form": str(rng.choice(sorted(FORMS))),
        "size": int(rng.choice([48, 56, 64])),
        "answer": "One freezing rule. Six arms.",
    }


def _neighbours(a):
    return (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
            + np.roll(np.roll(a, 1, 0), -1, 1) + np.roll(np.roll(a, -1, 0), 1, 1))


@functools.lru_cache(maxsize=16)
def grow_crystal(beta, gamma, n):
    """Run Reiter's model on a hexagon of radius n (axial coords). Returns the frozen cells as
    (q, r) offsets from the centre, sorted by the step they froze, and those steps."""
    size = 2 * n + 7
    c = size // 2
    q, r = np.meshgrid(np.arange(size) - c, np.arange(size) - c, indexing="ij")
    dist = np.maximum(np.maximum(np.abs(q), np.abs(r)), np.abs(q + r))
    edge = dist >= n + 2                          # outside air: always fresh vapour
    s = np.full((size, size), float(beta))
    s[c, c] = 1.0
    when = np.full((size, size), -1, dtype=np.int64)
    when[c, c] = 0
    step = 0
    while step < MAX_STEPS:
        step += 1
        frozen = s >= 1.0
        recept = frozen | (_neighbours(frozen.astype(np.int8)) > 0)
        u = np.where(recept, 0.0, s)
        v = np.where(recept, s + gamma, 0.0)
        u = u + ALPHA / 2 * (_neighbours(u) / 6 - u)
        s = u + v
        s[edge] = beta
        new = (s >= 1.0) & (when < 0)
        if new.any():
            when[new] = step
            if dist[new].max() >= n:
                break
    cells = np.argwhere(when >= 0)
    steps = when[when >= 0]
    order = np.lexsort((dist[when >= 0], steps))
    return (cells[order] - c), steps[order], step


def final_count(recipe):
    beta, gamma = FORMS[recipe["form"]]
    return len(grow_crystal(beta, gamma, int(recipe["size"]))[0])


def build(recipe, w, h, fps):
    n = int(recipe["size"])
    beta, gamma = FORMS[recipe["form"]]
    cells, steps, total = grow_crystal(beta, gamma, n)
    q, r = cells[:, 0].astype(float), cells[:, 1].astype(float)
    xy = np.stack([q + r / 2, r * math.sqrt(3) / 2], 1) * (R / n)
    m_all = len(xy)
    age = steps / max(1, steps.max())
    cols = theme.gradient(0.12 + 0.88 * age ** 0.8) * 0.9
    size = float(np.clip(0.62 * R / n * 475, 1.6, 9))         # cell radius at 1080 px wide
    look = fmt.Look(dots=xy, dot_colors=cols, dot_radius=size)
    last = steps.max()

    def shown(u):
        if u >= 1.0:
            return m_all
        if u < SEED_U:                                         # the first tiny hexagon
            return max(1, min(m_all, int(1 + 6 * u / SEED_U)))
        t = last * (u - SEED_U) / (1 - SEED_U)
        return max(7, int(np.searchsorted(steps, t, side="right")))

    def draw(u, lay):
        if u >= 1.0:
            spec = fmt.flat(look, lay)
        else:
            spec = fmt.flat(fmt.part(look, n_dots=min(m_all, shown(u))), lay)
        m = shown(u)
        spec.counter = f"{m:,} ice cells"
        spec.question = "Vapour freezes only where it touches ice."
        return spec

    notes = []
    k = max(1, m_all // 220)
    for j in range(0, m_all, k):
        u = SEED_U + (1 - SEED_U) * steps[j] / max(1, last)
        d = math.hypot(*xy[j]) / R
        notes.append((u, min(1.0, d), 0.5 + 0.4 * xy[j][0] / R, 0.45 + 0.4 * (1 - d)))
    words = fmt.Words(hook_counter=f"{m_all:,} ice cells", finale="Six arms. Nobody planned them.",
                      finale_counter=f"{m_all:,} ice cells", answer=recipe["answer"],
                      end_counter="hexagonal ice")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
