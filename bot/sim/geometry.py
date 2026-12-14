"""Exact geometry for the simulations (world units, y points UP, origin = centre).

An ellipse x²/b² + y²/a² = 1 with a > b is tall: its two foci are (0, +c) and (0, -c) with
c = sqrt(a² - b²). Any straight path that leaves one focus, bounces once off the wall and goes
to the other focus has length exactly 2a — that is why every ball "meets" at the same moment.
"""

import numpy as np


class Ellipse:
    def __init__(self, a, b):
        if not a > b > 0:
            raise ValueError("need a > b > 0 (a tall ellipse)")
        self.a, self.b = float(a), float(b)
        self.c = float(np.sqrt(a * a - b * b))

    def foci(self):
        """(top, bottom) foci as arrays."""
        return np.array([0.0, self.c]), np.array([0.0, -self.c])

    def hit(self, origin, dirs):
        """Where rays from `origin` (inside) along unit `dirs` (N,2) meet the wall.
        Returns (points (N,2), distances (N,))."""
        origin = np.asarray(origin, float)
        dirs = np.asarray(dirs, float)
        ib2, ia2 = 1.0 / self.b ** 2, 1.0 / self.a ** 2
        ux, uy = dirs[:, 0], dirs[:, 1]
        ox, oy = origin
        qa = ux * ux * ib2 + uy * uy * ia2
        qb = 2.0 * (ox * ux * ib2 + oy * uy * ia2)
        qc = ox * ox * ib2 + oy * oy * ia2 - 1.0
        t = (-qb + np.sqrt(np.maximum(qb * qb - 4 * qa * qc, 0.0))) / (2 * qa)
        return origin + dirs * t[:, None], t

    def normals(self, points):
        """Unit outward normals at wall points (N,2)."""
        n = np.stack([points[:, 0] / self.b ** 2, points[:, 1] / self.a ** 2], axis=1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)

    def reflect(self, dirs, points):
        """Mirror-bounce `dirs` at wall `points`."""
        n = self.normals(points)
        return dirs - 2.0 * np.sum(dirs * n, axis=1, keepdims=True) * n

    def polyline(self, n=360):
        """(n,2) points around the wall (closed: last == first)."""
        th = np.linspace(0, 2 * np.pi, n)
        return np.stack([self.b * np.cos(th), self.a * np.sin(th)], axis=1)


def fan(n, offset=0.5):
    """n unit vectors evenly spread around the full circle (offset in steps, 0.5 avoids
    starting exactly on the long axis)."""
    th = (np.arange(n) + offset) / n * 2 * np.pi
    return np.stack([np.cos(th), np.sin(th)], axis=1), th


def hue_colors(angles, sat=0.85, val=1.0):
    """Colours (N,3) RGB 0..1 from angles (radians), in the channel theme (ice & silver,
    see theme.py). sat/val are kept for old callers and ignored."""
    from . import theme
    return theme.cyclic(angles)
