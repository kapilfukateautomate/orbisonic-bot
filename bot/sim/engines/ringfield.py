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

Shapes (owner, 17 Dec 2026: "more of this type with different shapes, the ball must escape"):
sides = 0 is a circle; sides >= 3 makes every ring a regular polygon (circumradius g**i), each one
turned `twist` more than the one inside it, so the stack forms a slow spiral. The ball bounces
off the flat sides exactly (mirror on the side's normal); the gap is the same turning angle
sector as for circles. twist is kept small enough that every polygon sits inside the next one.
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
    sides: int = 0      # 0 = circles, else regular polygons
    twist: float = 0.0  # polygon i is turned twist * i

    def rot(self, i):
        return np.asarray(i, float) * self.twist

    def edge_r(self, i, ang):
        """Distance from the centre to ring i's outline in direction ang (world units)."""
        R = self.radius(i)
        ang = np.asarray(ang, float)
        if not self.sides:
            return R * np.ones_like(ang)
        sec = 2 * np.pi / self.sides
        rel = (ang - self.rot(i) - sec / 2) % sec - sec / 2
        return R * math.cos(math.pi / self.sides) / np.cos(rel)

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


SAFE_TWIST = 0.6       # share of the largest twist that still keeps polygon i inside i+1


def max_twist(g, sides):
    """Largest turn between neighbouring polygons so that polygon i stays inside polygon i+1."""
    if not sides:
        return 0.0
    h = math.pi / sides
    # inner vertex is h - twist off the outer's side normal: needs g cos h / cos(h - twist) >= 1
    return max(0.0, h - math.acos(min(1.0, g * math.cos(h))))


def make_field(rng, n, sides=0):
    """A random but smooth gap pattern for n rings (circles, or polygons with `sides`)."""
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
    twist = float(rng.choice([-1, 1]) * SAFE_TWIST * max_twist(g, sides)) if sides else 0.0
    return Field(g, hw, omega, break_dt, phase, int(sides), twist)


def _hit(field, k, p, u):
    """Where the ball (centre p, heading u) next touches ring k's inside: (distance, wall normal)."""
    Rk = math.exp(k * math.log(field.g))
    if not field.sides:
        R = Rk * (1 - BALL)
        d = float(p @ u)
        c = float(p @ p) - R * R
        s = -d + math.sqrt(max(0.0, d * d - c))
        q = p + u * s
        return s, q / math.hypot(q[0], q[1])
    m = field.sides
    A = Rk * (math.cos(math.pi / m) - BALL)              # the sides, moved in by the ball's radius
    phi = float(field.rot(k)) + (2 * np.arange(m) + 1) * math.pi / m
    nrm = np.stack([np.cos(phi), np.sin(phi)], 1)
    un = nrm @ u
    pn = nrm @ p
    safe = np.where(un > 1e-12, un, 1.0)
    dist = np.where(un > 1e-12, (A - pn) / safe, np.inf)
    j = int(np.argmin(dist))
    return max(0.0, float(dist[j])), nrm[j]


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
        v = SPEED * Rk
        s, nrm = _hit(field, k, p, u)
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
    field = Field(f.g, f.hw, f.omega, f.break_dt, f.phase[:n], f.sides, f.twist)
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
