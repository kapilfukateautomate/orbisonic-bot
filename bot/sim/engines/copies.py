"""Shapes that copy themselves level by level. Every function returns plain unit coordinates
(y up, about the origin) and has a `morph` form: s = 0 shows level L-1, s = 1 shows level L,
in between the step from one to the other is animated (flip, bump, fold, grow, split).
"""

import math

import numpy as np

# ---------------- polygon flips: seven hexagons always fill one (the Gosper island) ----------------
GOSPER_TURN = math.atan(math.sqrt(3) / 5)        # 19.1 degrees: the seven fit back into the old one
SHRINK = 1 / math.sqrt(7)


def hex_vertices(centres, r, rot):
    """(M,7,2) closed hexagons (circumradius r, turned by rot) around the centres."""
    a = rot + np.arange(7) * math.pi / 3
    ring = np.stack([np.cos(a), np.sin(a)], 1) * r
    return np.asarray(centres, float)[:, None, :] + ring[None]


def gosper_level(level):
    """Hexagon centres, radius and turn at this level (7^level hexagons, same outline area)."""
    c = np.zeros((1, 2))
    r, rot = 1.0, 0.0
    for _ in range(level):
        r2, rot2 = r * SHRINK, rot + GOSPER_TURN
        d = math.sqrt(3) * r2
        a = rot2 + math.pi / 6 + np.arange(6) * math.pi / 3
        offs = np.vstack([[0.0, 0.0], np.stack([np.cos(a), np.sin(a)], 1) * d])
        c = (c[:, None, :] + offs[None]).reshape(-1, 2)
        r, rot = r2, rot2
    return c, r, rot


def gosper_morph(level, s):
    """Level-1 -> level: each hexagon shrinks into its middle child (first 40 %), then six
    copies FLIP out over its six edges like cards (the rest). Returns (M,7,2) hexagons."""
    c, r, rot = gosper_level(level - 1)
    r2, rot2 = r * SHRINK, rot + GOSPER_TURN
    a = min(1.0, s / 0.4)
    a = a * a * (3 - 2 * a)
    rr = r + (r2 - r) * a
    centre = hex_vertices(c, rr, rot + GOSPER_TURN * a)
    if s <= 0.4:
        return centre
    f = min(1.0, (s - 0.4) / 0.6)
    cosf = math.cos(math.pi * f)
    kids = [centre]
    base = hex_vertices(c, r2, rot2)
    for k in range(6):
        e0, e1 = base[:, k], base[:, k + 1]
        mid = (e0 + e1) / 2
        nrm = mid - c
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        q = base - mid[:, None, :]
        along = (q * nrm[:, None, :]).sum(2, keepdims=True)
        kids.append(base - (1 - cosf) * along * nrm[:, None, :])
    return np.concatenate(kids, 0)


# ---------------- Koch snowflake ----------------
def koch(level, s=1.0):
    """Closed Koch snowflake (radius 1). s < 1: the newest bumps are only s of the way up."""
    a = math.pi / 2 + np.arange(4) * 2 * math.pi / 3
    pts = np.stack([np.cos(a), np.sin(a)], 1)         # a triangle (point up), anticlockwise, closed
    for L in range(level):
        h = 1.0 if L < level - 1 else s
        A, B = pts[:-1], pts[1:]
        d = B - A
        p1, p3 = A + d / 3, A + 2 * d / 3
        nrm = np.stack([d[:, 1], -d[:, 0]], 1)
        peak = (A + B) / 2 + nrm * (math.sqrt(3) / 6) * h
        new = np.stack([A, p1, peak, p3], 1).reshape(-1, 2)
        pts = np.vstack([new, pts[-1:]])
    return pts


# ---------------- Sierpinski carpet ----------------
def carpet_holes(level):
    """The holes (centre x, y, half size) cut up to this level: 1 + 8 + 64 + ... holes."""
    holes = []
    cells = np.zeros((1, 2))
    half = 1.0
    for _ in range(level):
        third = half / 3
        holes.append(np.column_stack([cells, np.full(len(cells), third)]))
        offs = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0)], float) * 2 * third
        cells = (cells[:, None, :] + offs[None]).reshape(-1, 2)
        half = third
    return np.vstack(holes) if holes else np.zeros((0, 3))


def squares(cx_cy_half, grow=1.0):
    """(M,5,2) closed squares from (x, y, half) rows, scaled by grow about their centres."""
    h = np.asarray(cx_cy_half, float)
    if not len(h):
        return np.zeros((0, 5, 2))
    corner = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)
    return h[:, None, :2] + corner[None] * (h[:, 2:3, None] * grow)


# ---------------- paper-fold dragon ----------------
def dragon(level, s=1.0):
    """The dragon curve after `level` folds; the last fold is s of the way open (0..1)."""
    pts = np.array([[0.0, 0.0], [1.0, 0.0]])
    for L in range(level):
        ang = (math.pi / 2) * (1.0 if L < level - 1 else s)
        pivot = pts[-1]
        c, sn = math.cos(ang), math.sin(ang)
        q = pts[-2::-1] - pivot
        rot = np.stack([c * q[:, 0] - sn * q[:, 1], sn * q[:, 0] + c * q[:, 1]], 1) + pivot
        pts = np.vstack([pts, rot])
    return pts


def fit(pts, box=1.0):
    """Centre and scale points so they fit inside [-box, box]^2 (y up)."""
    lo, hi = pts.min(0), pts.max(0)
    span = max(float((hi - lo).max()), 1e-9)
    return (pts - (lo + hi) / 2) * (2 * box / span)


# ---------------- Pythagoras tree ----------------
def pythagoras(levels, angle=math.pi / 4):
    """Per level: (M,4,2) squares [A, B, C, D] (A,B the base). Level k has 2^k squares."""
    A = np.array([[-0.5, 0.0]])
    B = np.array([[0.5, 0.0]])
    out = []
    ca, sa = math.cos(angle), math.sin(angle)
    for _ in range(levels + 1):
        n = np.stack([-(B - A)[:, 1], (B - A)[:, 0]], 1)
        D, C = A + n, B + n
        out.append(np.stack([A, B, C, D], 1))
        u = C - D
        P = D + ca * np.stack([ca * u[:, 0] - sa * u[:, 1], sa * u[:, 0] + ca * u[:, 1]], 1)
        A, B = np.vstack([D, P]), np.vstack([P, C])
    return out


def grown(sq, s):
    """Squares growing up from their base: height s (0..1) of the full square, closed (M,5,2)."""
    A, B, C, D = sq[:, 0], sq[:, 1], sq[:, 2], sq[:, 3]
    C2, D2 = B + (C - B) * s, A + (D - A) * s
    return np.stack([A, B, C2, D2, A], 1)


# ---------------- Hilbert curve ----------------
def _d2xy(order, d):
    n = 1 << order
    x = np.zeros_like(d)
    y = np.zeros_like(d)
    t = d.copy()
    s = 1
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        swap = ry == 0
        flip = swap & (rx == 1)
        x = np.where(flip, s - 1 - x, x)
        y = np.where(flip, s - 1 - y, y)
        x, y = np.where(swap, y, x), np.where(swap, x, y)
        x = x + s * rx
        y = y + s * ry
        t //= 4
        s *= 2
    return x, y


def hilbert(order):
    """The order-n Hilbert curve: 4^n cell centres in [-1,1]^2, visited in curve order. Every
    order is built the same way, so each block of 4 points sits inside its parent's cell."""
    n = 1 << order
    x, y = _d2xy(order, np.arange(n * n))
    return np.stack([(x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1], 1)


def hilbert_morph(order, s):
    """Order-1 -> order: every point splits into its four children, sliding out from the parent."""
    child = hilbert(order)
    if order == 0 or s >= 1:
        return child
    parent = np.repeat(hilbert(order - 1), 4, axis=0)
    e = s * s * (3 - 2 * s)
    return parent + (child - parent) * e
