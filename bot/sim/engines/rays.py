"""Light rays inside a round mirror (a cup seen from above). Parallel rays come in from the top,
hit the far wall and reflect again and again. Where the reflected rays crowd together a bright
curve appears: the caustic. After one reflection it is a nephroid (the curve in a coffee cup)."""

import math

import numpy as np


def ray_path(x, bounces, start_y=1.35):
    """One ray entering straight down at horizontal position x (|x| < 1): its corner points
    (start, then every reflection point on the wall)."""
    pts = [np.array([x, start_y])]
    p = np.array([x, -math.sqrt(max(0.0, 1 - x * x))])
    d = np.array([0.0, -1.0])
    pts.append(p)
    for _ in range(bounces):
        n = p                                      # the wall's normal (unit circle)
        d = d - 2 * (d @ n) * n
        t = -2 * (p @ d)
        p = p + t * d
        p = p / np.linalg.norm(p)
        pts.append(p)
    return np.array(pts)


def fan(n_rays, bounces, spread=0.985):
    """n_rays evenly across the cup, in a shuffled order that fills in evenly."""
    xs = np.linspace(-spread, spread, n_rays)
    order = np.argsort((np.arange(n_rays) * 0.6180339887) % 1.0)
    return [ray_path(float(xs[i]), bounces) for i in order], xs[order]


def nephroid(n=400):
    """The exact caustic of one reflection for parallel light coming down in a unit circle:
    a nephroid with cusps at (0, -1/2)... width 1 (radius 1/2 from the centre at its tips)."""
    t = np.linspace(0, 2 * math.pi, n)
    x = 0.25 * (3 * np.sin(t) - np.sin(3 * t))
    y = 0.25 * (3 * np.cos(t) - np.cos(3 * t))
    return np.stack([x, -y], 1)
