"""What a concept hands to the renderer and the sound maker.

All coordinates in a FrameSpec are PIXELS (x right, y down) of the final video frame.

- segments: new trail pieces for this frame. They are ADDED to a canvas that is never wiped,
  so "every line stays" (cheap: each frame only draws what is new).
- strokes: lines drawn fresh every frame (for things that move or zoom, e.g. arcs).
- balls: glowing dots drawn fresh every frame.
- walls: glowing outlines drawn fresh every frame.
- bursts: round glows (x, y, radius_px, strength 0..1[, (r,g,b)]) e.g. when every ball meets.
- trail_dim: multiply the trail canvas by this once (1.0 = keep; 0.0 = wipe).
- points: single dots ADDED to the trail canvas (fast, for 100,000s of dots, e.g. fractals).
"""

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Wall:
    points: np.ndarray            # (K,2) px polyline
    color: tuple                  # RGB 0..1
    width: float = 4.0
    alpha: float = 1.0
    closed: bool = False


@dataclass
class Stroke:
    points: np.ndarray            # (K,2) px polyline
    color: tuple                  # RGB 0..1
    width: float = 2.0
    alpha: float = 1.0


@dataclass
class FrameSpec:
    segments: np.ndarray = field(default_factory=lambda: np.zeros((0, 4)))
    seg_colors: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    seg_alpha: float = 1.0
    balls: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    ball_colors: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    ball_radius: float = 6.0
    walls: list = field(default_factory=list)
    strokes: list = field(default_factory=list)
    bursts: list = field(default_factory=list)
    question: str = ""
    counter: str = ""
    trail_dim: float = 1.0
    glow_cap: float = 0.0         # >0: soft ceiling on the glow, so packed drawings never turn white
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))      # dots ADDED to the trail
    point_colors: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    point_alpha: float = 1.0
    labels: list = field(default_factory=list)   # small texts in the picture: (text, x_px, y_px, size, (r,g,b) 0..255)


@dataclass(order=True)
class Event:
    """A sound cue. x_rel 0..1 = left..right (panning), pitch 0..1 = low..high."""
    t: float
    kind: str = "note"            # note | meet | burst | rush | chime (one step complete)
    pitch: float = 0.5
    x_rel: float = 0.5
    strength: float = 1.0
    chord: int = -1               # which chord of the song (-1 = the section playing at t)
    semis: float = field(default=None, compare=False)   # exact note (semitones above G3), melodies


@dataclass
class Scene:
    duration: float
    fps: int
    frame: object                 # callable: frame(i) -> FrameSpec
    events: list                  # sorted list[Event]
    music: dict = None            # {"sections": [(t0, t1, chord_index, level 0..1)], "seed": int}

    @property
    def n_frames(self):
        return int(round(self.duration * self.fps))


class Camera:
    """World (y up, origin centre) -> pixels. The drawing area sits under the text band."""

    def __init__(self, w, h, world_half_height, top=0.17, bottom=0.04):
        self.w, self.h = w, h
        area_top, area_bot = h * top, h * (1 - bottom)
        self.cy = (area_top + area_bot) / 2
        self.cx = w / 2
        self.scale = min((area_bot - area_top) / 2 / world_half_height, w * 0.46 / world_half_height)

    def fit_width(self, world_half_width):
        """Shrink so a shape of this half-width also fits (with a margin)."""
        self.scale = min(self.scale, self.w * 0.45 / world_half_width)
        return self

    def px(self, pts):
        pts = np.asarray(pts, float)
        out = np.empty_like(pts)
        out[..., 0] = self.cx + pts[..., 0] * self.scale
        out[..., 1] = self.cy - pts[..., 1] * self.scale
        return out
