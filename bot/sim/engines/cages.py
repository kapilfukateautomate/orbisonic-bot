"""Balls bouncing under gravity inside nested CAGES: circles or regular polygons, each turning at
its own speed with one gap. A ball bounces off the inside of its cage (perfectly elastic: no
energy is lost) until it meets the gap and slips out into the next cage.

mode "escape": every ball just moves on to the next cage.
mode "clone":  every time a ball escapes a cage it becomes TWO balls (mirror-image paths),
               so N cages can end with up to 2^N balls.

Units: cages sit around the origin inside radius 1; gravity points down (-y).
"""

import math
from dataclasses import dataclass

import numpy as np

SAMPLE_HZ = 60          # stored positions per simulated second
SUB = 10                # physics steps per stored sample
OUT_R = 2.6             # balls this far away are gone


@dataclass
class Cage:
    radius: float              # circumradius
    sides: int = 0             # 0 = circle, else a regular polygon
    spin: float = 0.6          # turning speed (rad/s), sign = direction
    gap: float = 0.55          # gap width (rad, seen from the centre)
    gap_at: float = -math.pi / 2   # gap direction at t = 0 (cage frame)
    angle0: float = 0.0

    def rot(self, t):
        return self.angle0 + self.spin * t


@dataclass
class Track:
    t: np.ndarray              # sample times (s)
    pos: list                  # per sample: (N_i,2) float32 positions
    cage: list                 # per sample: (N_i,) cage index of each ball (len(cages) = free)
    bounces: list              # [(t, ball id, cage index, x)]
    escapes: list              # [(t, cage index, x, y)]
    opened: list               # per cage: time its first ball got out (inf = never)
    done: float                # time the last cage opened (or the end)
    ids: list = None           # per sample: (N_i,) id of each ball (ids never change)


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def run(cages, pos, vel, t_max, gravity=1.8, mode="escape", ball_r=0.018, max_balls=2048, seed=1,
        jitter=0.015, stop_when_open=True, extra=1.0):
    """Simulate until every cage is open (+extra seconds) or t_max. Returns a Track."""
    rng = np.random.default_rng(seed)
    n_c = len(cages)
    R = np.array([c.radius for c in cages] + [9.0])
    S = np.array([c.sides for c in cages] + [0])
    SP = np.array([c.spin for c in cages] + [0.0])
    A0 = np.array([c.angle0 for c in cages] + [0.0])
    GA = np.array([c.gap_at for c in cages] + [0.0])
    GW = np.array([c.gap for c in cages] + [7.0])
    APO = np.where(S > 0, R * np.cos(np.pi / np.maximum(S, 3)), R)
    p = np.array(pos, float).reshape(-1, 2)
    v = np.array(vel, float).reshape(-1, 2)
    k = np.zeros(len(p), int)
    ids = np.arange(len(p))
    next_id = len(p)
    dt = 1.0 / (SAMPLE_HZ * SUB)
    ts, P, K, I, bounces, escapes = [], [], [], [], [], []
    opened = [math.inf] * n_c
    t, step, end = 0.0, 0, t_max
    while t <= end and len(p):
        if step % SUB == 0:
            ts.append(t)
            P.append(p.astype(np.float32).copy())
            K.append(k.copy())
            I.append(ids.copy())
        v[:, 1] -= gravity * dt
        p += v * dt
        t += dt
        step += 1
        rot = A0[k] + SP[k] * t
        ang = np.arctan2(p[:, 1], p[:, 0])
        rel = (ang - rot) % (2 * np.pi)
        poly = S[k] > 0
        n_s = np.maximum(S[k], 3)
        sector = np.floor(rel / (2 * np.pi / n_s))
        nang = np.where(poly, (sector + 0.5) * 2 * np.pi / n_s + rot, ang)
        nrm = np.stack([np.cos(nang), np.sin(nang)], 1)
        dist = (p * nrm).sum(1)
        in_gap = np.abs(_wrap(rel - GA[k])) < GW[k] / 2
        vn = (v * nrm).sum(1)
        hit = (dist > APO[k] - ball_r) & ~in_gap & (vn > 0) & (k < n_c)
        if hit.any():
            idx = np.nonzero(hit)[0]
            v[idx] -= 2 * vn[idx, None] * nrm[idx]
            p[idx] -= (dist[idx] - APO[k[idx]] + ball_r)[:, None] * nrm[idx]
            if jitter:
                th = rng.normal(0, jitter, len(idx))
                c, s = np.cos(th), np.sin(th)
                vx, vy = v[idx, 0].copy(), v[idx, 1].copy()
                v[idx, 0], v[idx, 1] = c * vx - s * vy, s * vx + c * vy
            for i in idx[:64]:
                bounces.append((t, int(ids[i]), int(k[i]), float(p[i, 0])))
        r = np.hypot(p[:, 0], p[:, 1])
        out = (k < n_c) & (r > R[k] + ball_r)
        if out.any():
            idx = np.nonzero(out)[0]
            for i in idx:
                c = int(k[i])
                escapes.append((t, c, float(p[i, 0]), float(p[i, 1])))
                if opened[c] == math.inf:
                    opened[c] = t
            k[idx] += 1
            if mode == "clone" and len(p) + len(idx) <= max_balls:
                twin_v = v[idx] * [-1.0, 1.0]                 # the mirror-image twin
                p = np.vstack([p, p[idx]])
                v = np.vstack([v, twin_v])
                k = np.concatenate([k, k[idx]])
                ids = np.concatenate([ids, np.arange(next_id, next_id + len(idx))])
                next_id += len(idx)
            if stop_when_open and all(o < math.inf for o in opened) and end == t_max:
                end = min(t_max, t + extra)
        keep = r < OUT_R
        if not keep.all():
            p, v, k, ids = p[keep], v[keep], k[keep], ids[keep]
    done = max([o for o in opened if o < math.inf], default=t)
    if any(o == math.inf for o in opened):
        done = t
    return Track(np.array(ts), P, K, bounces, escapes, opened, done, I)


def sample(track, t):
    return int(np.clip(round(t * SAMPLE_HZ), 0, len(track.t) - 1))


def at(track, t):
    """The stored sample nearest to time t: positions and cage index of every ball."""
    i = sample(track, t)
    return track.pos[i], track.cage[i]


def outline(cage, t, n=120):
    """The cage at time t as polylines (unit coords) with its gap left open."""
    rot = cage.rot(t)
    g0 = cage.gap_at + cage.gap / 2
    span = 2 * math.pi - cage.gap
    a = g0 + np.linspace(0, span, n)
    if cage.sides == 0:
        rr = np.full(n, cage.radius)
    else:
        sec = 2 * math.pi / cage.sides
        corners = np.arange(math.ceil(g0 / sec), math.floor((g0 + span) / sec) + 1) * sec
        a = np.sort(np.concatenate([a, corners]))
        rr = cage.radius * math.cos(math.pi / cage.sides) / np.cos(a % sec - sec / 2)
    a = a + rot
    return np.stack([rr * np.cos(a), rr * np.sin(a)], 1)


def nested(n, r_in=0.16, r_out=0.98, sides=0, spin=0.9, gap=0.6, seed=1, alternate=True, sides_list=None,
           aligned=False):
    """n cages from small to big, turning in alternating directions, gaps at random angles.
    aligned=True (owner, 11 Dec 2026: "the same exit in parallel"): every gap points the same way
    and all cages turn together, so the gaps form one straight exit lane."""
    rng = np.random.default_rng(seed)
    out = []
    if aligned:
        sp, a0 = spin * (0.75 + 0.5 * rng.random()) * rng.choice([-1, 1]), float(rng.uniform(0, 2 * math.pi))
        for i in range(n):
            rad = r_in + (r_out - r_in) * i / max(1, n - 1)
            s = sides_list[i % len(sides_list)] if sides_list else sides
            out.append(Cage(rad, s, float(sp), gap, -math.pi / 2, a0))
        return out
    for i in range(n):
        rad = r_in + (r_out - r_in) * i / max(1, n - 1)
        sp = spin * (0.75 + 0.5 * rng.random()) * (-1 if alternate and i % 2 else 1)
        s = sides_list[i % len(sides_list)] if sides_list else sides
        out.append(Cage(rad, s, sp, gap, float(rng.uniform(-math.pi, math.pi)), float(rng.uniform(0, 2 * math.pi))))
    return out


def start_speed(gravity, height=1.0):
    """A launch speed that can always reach `height` above the centre from the centre."""
    return math.sqrt(2 * gravity * height) * 1.08
