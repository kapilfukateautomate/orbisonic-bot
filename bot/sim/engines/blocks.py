"""The pi blocks (G. Galperin, 2003): a small block between a wall and a big block that slides in.
Every collision is perfectly elastic. With a mass ratio of 100^k the number of collisions spells
the first k+1 digits of pi: 1 -> 3, 100 -> 31, 10,000 -> 314, 1,000,000 -> 3141, ...

Exact, event by event (no time steps), so the count is exact."""

import numpy as np


def collide(ratio, v_big=-1.0, x_small=1.0, x_big=2.5, w_small=0.25, max_hits=10 ** 7):
    """Returns times, small/big positions (left edges) and velocities just AFTER each event,
    and what each event was ("block" or "wall"). Index 0 is the start."""
    m1, m2 = 1.0, float(ratio)
    x1, x2, v1, v2, t = x_small, x_big, 0.0, v_big, 0.0
    T, X1, X2, V1, V2, kind = [0.0], [x1], [x2], [v1], [v2], ["start"]
    for _ in range(max_hits):
        tb = (x2 - x1 - w_small) / (v1 - v2) if v1 > v2 else np.inf
        tw = x1 / -v1 if v1 < 0 else np.inf
        if not np.isfinite(min(tb, tw)):
            break
        dt = max(0.0, min(tb, tw))
        t += dt
        x1 += v1 * dt
        x2 += v2 * dt
        if tb <= tw:
            v1, v2 = ((m1 - m2) * v1 + 2 * m2 * v2) / (m1 + m2), ((m2 - m1) * v2 + 2 * m1 * v1) / (m1 + m2)
            x1 = x2 - w_small
            kind.append("block")
        else:
            v1, x1 = -v1, 0.0
            kind.append("wall")
        T.append(t)
        X1.append(x1)
        X2.append(x2)
        V1.append(v1)
        V2.append(v2)
    return np.array(T), np.array(X1), np.array(X2), np.array(V1), np.array(V2), kind


def count(ratio):
    return len(collide(ratio)[5]) - 1


def positions(sim, t):
    """Both blocks' left edges at time t (between events they slide at constant speed)."""
    T, X1, X2, V1, V2, _ = sim
    i = max(0, int(np.searchsorted(T, t, side="right")) - 1)
    dt = t - T[i]
    return X1[i] + V1[i] * dt, X2[i] + V2[i] * dt


def phase_points(sim, ratio):
    """(sqrt(m1) v1, sqrt(m2) v2) after every event: all on one circle (energy is kept), and
    each step is a chord of that circle; the equal angles of those chords are where pi comes from."""
    _, _, _, V1, V2, _ = sim
    return np.stack([V1, np.sqrt(float(ratio)) * V2], 1)
