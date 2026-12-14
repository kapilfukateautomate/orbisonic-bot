"""lorenz (3D): the Lorenz system, Edward Lorenz's 1963 simplified model of air rising and
falling (convection). Thousands of points start almost at the same spot (0.00001 apart). For
a while they fly as one; then they spread out... yet they never leave the same 3D "butterfly"
shape: chaos with a shape.

Real equations: dx/dt = 10(y - x), dy/dt = x(28 - z) - y, dz/dt = xy - 8z/3 (RK4).
Runs on the shared satisfying format (bot/sim/fmt.py): some points draw their paths, one line
at first, then a fan that fills the butterfly; the 3rd dimension comes back in the finale.
"""

import numpy as np

from .. import fmt, theme

NAME = "lorenz"
FAMILY = "space"
FINGERPRINT = ["points", "gap_exp", "speed"]
SIGMA, RHO, BETA = 10.0, 28.0, 8.0 / 3.0
DT = 0.004
SAMPLES_PER_S = 60               # path samples per build second
TRAILS = 40
SIZE = 26.0                      # Lorenz units per unit radius


def random_params(rng):
    return {
        "points": int(rng.choice([1000, 1500, 2000])),
        "gap_exp": int(rng.choice([-4, -5, -6])),
        "speed": round(float(rng.choice([0.75, 0.85, 0.95])), 2),
        "answer": "Chaos, but it keeps its shape.",
    }


def final_count(recipe):
    return int(recipe["points"])


def _f(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    return np.stack([SIGMA * (y - x), x * (RHO - z) - y, x * y - BETA * z], 1)


def simulate(n, gap, speed, duration, fps, seed):
    """Positions (frames, n, 3) sampled fps times a second, plus one long path (the butterfly)."""
    rng = np.random.default_rng(seed)
    p = np.array([[1.0, 1.0, 20.0]])
    for _ in range(int(12 / DT)):                       # settle onto the butterfly first
        p = p + DT * _f(p)
    P = p + gap * rng.normal(size=(n, 3))
    frames = int(round(duration * fps)) + 1
    out = np.zeros((frames, n, 3), np.float32)
    ghost = [p[0].copy()]
    g = p.copy()
    for _ in range(int(30 / DT) // 3):
        for _ in range(3):
            k1 = _f(g)
            k2 = _f(g + DT / 2 * k1)
            k3 = _f(g + DT / 2 * k2)
            k4 = _f(g + DT * k3)
            g = g + DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        ghost.append(g[0].copy())
    t_sim = 0.0
    for f in range(frames):
        target = f / fps * speed
        while t_sim < target - 1e-12:
            k1 = _f(P)
            k2 = _f(P + DT / 2 * k1)
            k3 = _f(P + DT / 2 * k2)
            k4 = _f(P + DT * k3)
            P = P + DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t_sim += DT
        out[f] = P
    return out, np.array(ghost)


def build(recipe, w, h, fps):
    n = int(recipe["points"])
    gap = 10.0 ** int(recipe["gap_exp"])
    B = fmt.build_seconds(recipe)
    pos, _ = simulate(n, gap, float(recipe["speed"]), B, SAMPLES_PER_S, int(recipe.get("seed", 1)))
    # front view of the butterfly: x across, z up; y is the depth used in the finale
    world = np.stack([pos[..., 0], pos[..., 2] - 25.0, pos[..., 1]], -1) / SIZE
    frames = len(world)
    show = np.unique(np.linspace(0, n - 1, min(n, TRAILS)).astype(int))
    cols = theme.gradient(np.linspace(0.15, 1.0, n))
    look = fmt.Look(paths=[world[:, k] for k in show], colors=[np.tile(cols[k], (frames, 1)) for k in show],
                    width=1.2, alpha=0.6, spin=0.0)
    spread = np.ptp(pos, axis=1).max(axis=1)
    over = np.where(spread > 3.0)[0]
    f_split = int(over[0]) if len(over) else frames - 1
    digits = -int(recipe["gap_exp"])

    def draw(u, lay):
        f = frames - 1 if u >= 1 else min(frames - 1, int(u * (frames - 1)))
        spec = fmt.flat(fmt.part(look, [f + 1] * len(show)), lay)
        spec.balls = lay.px(world[f, :, :2])
        spec.ball_colors = cols
        spec.ball_radius = 2.4 * lay.u
        if f < f_split:
            spec.question, spec.counter = f"{n:,} points start {gap:.{digits}f} apart.", "flying as one"
        else:
            spec.question, spec.counter = "They split up...", "chaos"
        return spec

    notes = []
    ears = show[:: max(1, len(show) // 24)]
    side = np.sign(pos[:, ears, 0])
    for f in range(1, frames):
        for j in np.where(side[f] != side[f - 1])[0]:          # a note when a point switches wings
            notes.append((f / (frames - 1), float(j / max(1, len(ears) - 1)), 0.25 if side[f, j] < 0 else 0.75, 0.55))
    notes.append((f_split / (frames - 1), 0.0, 0.5, 1.0))
    words = fmt.Words(hook_counter="the Lorenz butterfly", finale="They never leave the butterfly.",
                      finale_counter=f"{n:,} points, {n:,} paths", answer=recipe["answer"],
                      end_counter="Lorenz, 1963")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
