"""A simple 3D camera for the 3D patterns: it turns around the object and projects to pixels
with perspective; far parts are drawn dimmer so the depth is easy to read."""

import numpy as np

from .scene import Stroke


class Orbit:
    def __init__(self, w, h, radius, cy_frac=0.57, fill=0.43, distance=3.2):
        self.cx, self.cy = w / 2, h * cy_frac
        self.radius = radius
        self.d = distance * radius
        self.scale = min(w, h * 0.78) * fill / (radius * self.d / (self.d - radius))

    def rotate(self, P, yaw, pitch):
        P = np.asarray(P, float)
        cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
        x = P[..., 0] * cy + P[..., 2] * sy
        z = -P[..., 0] * sy + P[..., 2] * cy
        y = P[..., 1] * cp - z * sp
        z = P[..., 1] * sp + z * cp
        return x, y, z

    def project(self, P, yaw, pitch):
        """-> (N,2) pixels, (N,) shade 0.35 (far) .. 1.0 (near)."""
        x, y, z = self.rotate(P, yaw, pitch)
        k = self.d / (self.d - np.clip(z, -0.95 * self.d, 0.95 * self.d))
        px = np.stack([self.cx + x * k * self.scale, self.cy - y * k * self.scale], -1)
        shade = np.clip(0.35 + 0.65 * (z + self.radius) / (2 * self.radius), 0.35, 1.0)
        return px, shade


def strokes(px, shade, colors, width, alpha=1.0, chunk=60):
    """A long 3D line as Strokes in short chunks, each tinted by its colour and depth."""
    out = []
    n = len(px)
    for a in range(0, n - 1, chunk):
        b = min(n, a + chunk + 1)
        c = np.asarray(colors[a:b]).mean(0) * float(np.mean(shade[a:b]))
        out.append(Stroke(px[a:b], tuple(float(v) for v in c), width, alpha))
    return out
