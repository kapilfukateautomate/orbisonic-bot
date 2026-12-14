"""Number walks: the Collatz coral and the Ulam prime spiral."""

import math

import numpy as np


def collatz_next(n):
    return n // 2 if n % 2 == 0 else 3 * n + 1


def collatz_steps(n):
    """How many steps n takes to reach 1."""
    k = 0
    while n != 1:
        n = collatz_next(n)
        k += 1
    return k


def coral(N, even_turn=0.15, odd_turn=-0.3, step=1.0):
    """The Collatz tree drawn as coral. Every number's path to 1 is walked BACKWARDS from 1:
    a small turn one way for an even number, the other way for an odd one, one step each.
    Paths share their ends, so it grows like a plant. Returns, for n = 2..N in order, the new
    branch it adds (polyline from where it joins the tree out to n, or None) and the node count."""
    pos = {1: (0.0, 0.0)}
    head = {1: math.pi / 2}
    branches = []
    for n in range(2, N + 1):
        chain = []
        m = n
        while m not in pos:
            chain.append(m)
            m = collatz_next(m)
        if not chain:
            branches.append(None)
            continue
        line = [pos[m]]
        for k in reversed(chain):
            prev = collatz_next(k)
            h = head[prev] + (even_turn if k % 2 == 0 else odd_turn)
            x, y = pos[prev]
            pos[k] = (x + step * math.cos(h), y + step * math.sin(h))
            head[k] = h
            line.append(pos[k])
        branches.append(np.array(line))
    return branches, len(pos)


def primes_upto(n):
    sieve = np.ones(n + 1, bool)
    sieve[:2] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    return sieve


def ulam(N):
    """Grid positions (x, y) of 1..N on the square spiral (1 in the centre, then right, up, ...).
    Row n is the number n (row 0 copies row 1)."""
    xy = np.zeros((N + 1, 2), int)
    x = y = 0
    dx, dy = 1, 0
    n, run, turns = 1, 1, 0
    while n < N:
        for _ in range(run):
            if n >= N:
                break
            x, y = x + dx, y + dy
            n += 1
            xy[n] = (x, y)
        dx, dy = -dy, dx
        turns += 1
        if turns % 2 == 0:
            run += 1
    xy[0] = xy[1]
    return xy
