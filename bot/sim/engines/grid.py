"""Grid automata: Langton's ant and its many-colour cousins. The ant stands on a cell, turns
right (R) or left (L) by the rule letter for that cell's colour, moves the cell on to the next
colour, and steps forward. The classic RL ant scribbles chaos for about 10,000 steps, then
suddenly builds a straight 'highway' that repeats every 104 steps, forever."""

import numpy as np

DIRS = np.array([(0, 1), (1, 0), (0, -1), (-1, 0)])     # up, right, down, left (clockwise)


def run(rule, steps):
    """Returns xs, ys (ant position BEFORE each step; one extra at the end) and cols (the colour
    the ant left on that cell)."""
    k = len(rule)
    turn = [1 if c == "R" else -1 for c in rule]
    grid = {}
    x = y = 0
    d = 0
    xs = np.empty(steps + 1, np.int64)
    ys = np.empty(steps + 1, np.int64)
    cols = np.empty(steps, np.int64)
    for s in range(steps):
        xs[s], ys[s] = x, y
        c = grid.get((x, y), 0)
        d = (d + turn[c]) % 4
        nc = (c + 1) % k
        grid[(x, y)] = nc
        cols[s] = nc
        x += int(DIRS[d][0])
        y += int(DIRS[d][1])
    xs[steps], ys[steps] = x, y
    return xs, ys, cols


def state(xs, ys, cols, s):
    """The coloured cells after s steps: (x, y, colour) rows, colour > 0 only."""
    if s <= 0:
        return np.zeros((0, 3), np.int64)
    key = (xs[:s] + 50000) * 100003 + (ys[:s] + 50000)
    rev = key[::-1]
    _, first = np.unique(rev, return_index=True)
    last = s - 1 - first
    out = np.stack([xs[last], ys[last], cols[last]], 1)
    return out[out[:, 2] > 0]


def highway_start(xs, ys, period=104, need=6):
    """First step from which the ant moves the same way every `period` steps (a highway), or None."""
    n = len(xs)
    if n <= period * (need + 1):
        return None
    dx = xs[period:] - xs[:-period]
    dy = ys[period:] - ys[:-period]
    same = (dx == dx[-1]) & (dy == dy[-1]) & ((dx[-1] != 0) | (dy[-1] != 0))
    bad = np.nonzero(~same)[0]
    start = int(bad[-1] + 1) if len(bad) else 0
    return start if n - period - start > need * period else None
