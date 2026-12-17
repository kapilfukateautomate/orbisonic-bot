"""ringfield: one ball inside hundreds of thin concentric rings, each with one gap (owner,
17 Dec 2026: "the ball breaks out of a huge number of rings, start small, zoom out").

Ring i has radius g**i (ring 0 = radius 1). The ball's speed is proportional to the ring it is
in, so on a camera that keeps the current ring the same size on screen it always moves at the
same screen speed. Each time it reaches its ring it either
  - BOUNCES (the gap is somewhere else): a mirror bounce, no energy lost, or
  - BREAKS THROUGH (it fits inside the gap): the ring shatters, the ball takes BREAK_DT to punch
    through and goes on to the next ring.
Gap angles drift slowly from ring to ring (a smooth wave) and every ring turns at the same speed,
so where neighbouring gaps line up the ball smashes dozens of rings in one streak, and where they
do not it is trapped for a few bounces. Everything is exact event-to-event geometry (no time
steps), so the same seed always gives the same run.
"""

import math
from dataclasses import dataclass

import numpy as np

BALL = 0.045            # ball radius, as a share of the ring it is in
SPEED = 4.2             # ring radii per second
MAX_EVENTS = 60000


@dataclass
class Field:
    g: float            # radius ratio between neighbouring rings
    hw: float           # half the gap's angle (radians)
    omega: float        # how fast every gap turns (rad/s)
    break_dt: float     # seconds to punch through one ring
    phase: np.ndarray   # each ring's gap angle at t = 0

    def radius(self, i):
        return np.exp(np.asarray(i, float) * math.log(self.g))

    def gap(self, i, t):
        return self.phase[np.asarray(i)] + self.omega * t


@dataclass
class Run:
    field: Field
    key_t: np.ndarray       # ball path key points: times ...
    key_p: np.ndarray       # ... and positions (the ball moves in straight lines between them)
    break_t: np.ndarray     # ring i broke at break_t[i]
    break_p: np.ndarray     # where (world)
    bounce_t: np.ndarray
    bounce_p: np.ndarray
    bounce_ring: np.ndarray

    def ring_at(self, t):
        """The ring the ball is inside at time t (= how many rings are broken)."""
        return int(np.searchsorted(self.break_t, t, side="right"))

    def ball(self, t):
        i = int(np.searchsorted(self.key_t, t, side="right")) - 1
        i = min(max(i, 0), len(self.key_t) - 2)
        t0, t1 = self.key_t[i], self.key_t[i + 1]
        s = 0.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        return self.key_p[i] + (self.key_p[i + 1] - self.key_p[i]) * s


def make_field(rng, n):
    """A random but smooth gap pattern for n rings."""
    g = float(rng.choice([1.008, 1.010, 1.012]))
    hw = float(rng.uniform(0.34, 0.46))
    omega = float(rng.choice([-1, 1]) * rng.uniform(0.45, 0.85))
    break_dt = 1.0 / float(rng.uniform(42, 68))
    i = np.arange(n)
    lam1, lam2 = rng.uniform(140, 380), rng.uniform(35, 90)
    slope = (-omega * break_dt * rng.uniform(0.75, 1.1)
             + 0.013 * np.sin(2 * np.pi * i / lam1 + rng.uniform(0, 6.3))
             + 0.006 * np.sin(2 * np.pi * i / lam2 + rng.uniform(0, 6.3))
             + rng.normal(0, 0.0015, n))
    phase = rng.uniform(0, 2 * np.pi) + np.cumsum(slope)
    return Field(g, hw, omega, break_dt, phase)


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def run(field, t_max, angle0=0.0):
    """Ball starts at the centre heading at angle0. Runs until t_max or every ring is broken."""
    n = len(field.phase)
    p = np.zeros(2)
    u = np.array([math.cos(angle0), math.sin(angle0)])
    t, k = 0.0, 0
    key_t, key_p = [0.0], [p.copy()]
    br_t, br_p, bo_t, bo_p, bo_k = [], [], [], [], []
    lg = math.log(field.g)
    for _ in range(MAX_EVENTS):
        if t >= t_max or k >= n:
            break
        Rk = math.exp(k * lg)
        R = Rk * (1 - BALL)
        v = SPEED * Rk
        d = float(p @ u)
        c = float(p @ p) - R * R
        s = -d + math.sqrt(max(0.0, d * d - c))
        if s < 1e-12 * Rk:                                   # touching already: nudge along
            s = 1e-9 * Rk
        th = t + s / v
        q = p + u * s
        ang = math.atan2(q[1], q[0])
        rel = _wrap(ang - (field.phase[k] + field.omega * th))
        key_t.append(th)
        key_p.append(q.copy())
        if abs(rel) < field.hw - BALL:                       # it fits through the gap: break it
            br_t.append(th)
            br_p.append(q.copy())
            t = th + field.break_dt
            key_t.append(t)
            key_p.append(q.copy())
            p, k = q, k + 1
        else:                                                # mirror bounce
            nrm = q / math.hypot(q[0], q[1])
            u = u - 2 * float(u @ nrm) * nrm
            bo_t.append(th)
            bo_p.append(q.copy())
            bo_k.append(k)
            p, t = q, th
    if k >= n:                                               # free: fly straight out of the picture
        far = math.exp(n * lg) * 40
        key_t.append(t + 40 / SPEED)
        key_p.append(p + u * far)
    else:
        key_t.append(t + 1e-6)
        key_p.append(p.copy())
    arr = lambda x, d=2: np.array(x, float).reshape(-1, d) if d > 1 else np.array(x, float)  # noqa: E731
    return Run(field, np.array(key_t), arr(key_p), np.array(br_t), arr(br_p), np.array(bo_t), arr(bo_p),
               np.array(bo_k, int))


def trim(r, n):
    """Keep only the first n rings: the ball breaks the last one, then flies free."""
    f = r.field
    field = Field(f.g, f.hw, f.omega, f.break_dt, f.phase[:n])
    t_last = float(r.break_t[n - 1])
    keep = r.key_t <= t_last + f.break_dt + 1e-9
    key_t, key_p = list(r.key_t[keep]), list(r.key_p[keep])
    # direction the ball was travelling when it broke the last ring
    j = int(np.searchsorted(r.key_t, t_last, side="left"))
    a = r.key_p[max(0, j - 1)]
    b = r.key_p[j]
    u = b - a
    if np.hypot(*u) < 1e-12:
        u = b
    u = u / np.hypot(*u)
    far = float(field.radius(n)) * 40
    key_t.append(key_t[-1] + 40 / SPEED)
    key_p.append(key_p[-1] + u * far)
    bk = r.bounce_t <= t_last
    return Run(field, np.array(key_t), np.array(key_p), r.break_t[:n], r.break_p[:n], r.bounce_t[bk],
               r.bounce_p[bk], r.bounce_ring[bk])
