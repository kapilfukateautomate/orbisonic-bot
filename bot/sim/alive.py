"""Bring a finished 2D drawing to life: it lifts into 3D, tilts, turns slowly, breathes, and
a soft light wave runs along its lines. amount 0 = exactly the flat drawing (no jump when the
finale starts), 1 = fully alive."""

import numpy as np

from .scene import Stroke

DIST = 3.2          # camera distance in drawing radii


def place(paths, amount, t, cx, cy, scale, spin=1.0):
    """-> [(px (N,2), shade (N,))] for each path (unit coords, y up; an optional 3rd column is
    depth, used only as the drawing comes alive, so amount 0 is always the flat drawing)."""
    a = float(np.clip(amount, 0, 1))
    tilt = a * (0.75 + 0.12 * np.sin(0.5 * t))            # lean back (radians)
    turn = a * 0.35 * t * spin                            # slow spin in the plane (0: stays upright)
    wobble = a * 0.25 * np.sin(0.37 * t)                  # gentle side-to-side
    breathe = 1 + a * 0.04 * np.sin(1.6 * t)
    ct, st = np.cos(turn), np.sin(turn)
    out = []
    for P in paths:
        P = np.asarray(P, float) * breathe
        x = P[:, 0] * ct - P[:, 1] * st
        y = P[:, 0] * st + P[:, 1] * ct
        z = P[:, 2] * a if P.shape[1] > 2 else np.zeros_like(x)      # 3D drawings get their depth back
        y, z = y * np.cos(tilt) - z * np.sin(tilt), y * np.sin(tilt) + z * np.cos(tilt)
        x, z = x * np.cos(wobble) + z * np.sin(wobble), -x * np.sin(wobble) + z * np.cos(wobble)
        k = DIST / (DIST - z) if a > 0 else np.ones_like(z)
        px = np.stack([cx + x * k * scale, cy - y * k * scale], 1)
        shade = np.clip(1 - a * 0.65 * (1 - (z + 1) / 2), 0.35, 1.0)
        out.append((px, shade))
    return out


def strokes(paths, colors, amount, t, cx, cy, scale, width, alpha, chunk=120, wave=True, spin=1.0):
    """The paths as Strokes in short chunks, tinted by depth (and a travelling light wave)."""
    res = []
    for (px, shade), cols in zip(place(paths, amount, t, cx, cy, scale, spin), colors):
        n = len(px)
        for i in range(0, n - 1, chunk):
            j = min(n, i + chunk + 1)
            c = np.asarray(cols[i:j]).mean(0) * float(shade[i:j].mean())
            if wave and amount > 0:
                pos = (i + j) / 2 / n
                d = (pos - (0.18 * t) % 1.0 + 0.5) % 1.0 - 0.5
                c = c * (0.75 + 0.6 * float(amount) * np.exp(-(d / 0.06) ** 2))
            res.append(Stroke(px[i:j], tuple(float(v) for v in np.clip(c, 0, 1)), width, alpha))
    return res
