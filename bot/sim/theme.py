"""The channel's colour theme: NEON on deep night (owner, 8 Dec 2026; was ice & silver).

Very dark navy-purple background (never pure black: it bands after YouTube's re-encode), lines
in saturated neon that the renderer turns white-hot in the core with a coloured halo, white
text with a neon counter.

Each video picks one neon palette (recipe["palette"]) so videos look different, and the
colour runs dark -> bright along the build (age / position), so the drawing changes colour as it
grows. concepts.build() calls use() before building a scene.
"""

import numpy as np

PALETTES = {                      # colour stops, deep -> bright (RGB 0..1)
    "cyber":    [(0.20, 0.25, 1.00), (0.00, 0.85, 1.00), (0.95, 0.20, 0.95), (1.00, 0.75, 1.00)],
    "synth":    [(0.50, 0.15, 1.00), (1.00, 0.20, 0.65), (1.00, 0.55, 0.20), (1.00, 0.90, 0.55)],
    "toxic":    [(0.00, 0.55, 0.65), (0.10, 1.00, 0.55), (0.70, 1.00, 0.15), (0.95, 1.00, 0.80)],
    "electric": [(0.45, 0.15, 1.00), (0.15, 0.45, 1.00), (0.05, 0.95, 1.00), (0.85, 1.00, 1.00)],
    "sunset":   [(0.85, 0.10, 0.55), (1.00, 0.30, 0.40), (1.00, 0.60, 0.15), (1.00, 0.85, 0.40)],
    "aurora":   [(0.05, 0.80, 0.55), (0.10, 0.95, 0.90), (0.55, 0.45, 1.00), (0.95, 0.70, 1.00)],
}
WALLS = {"cyber": (0.55, 0.85, 1.00), "synth": (0.95, 0.60, 1.00), "toxic": (0.60, 1.00, 0.80),
         "electric": (0.60, 0.80, 1.00), "sunset": (1.00, 0.70, 0.75), "aurora": (0.60, 1.00, 0.95)}
COUNTERS = {"cyber": (0, 229, 255), "synth": (255, 80, 190), "toxic": (120, 255, 90),
            "electric": (60, 200, 255), "sunset": (255, 150, 60), "aurora": (60, 255, 200)}
DEFAULT = "cyber"
BG_EDGE = (0.012, 0.010, 0.032)   # deep navy-purple, never pure black
BG_CENTRE = (0.035, 0.024, 0.080)
TEXT = (255, 255, 255)
COUNTER = COUNTERS[DEFAULT]       # (brand pictures use the default neon)

_state = {"name": DEFAULT}


def use(name):
    _state["name"] = name if name in PALETTES else DEFAULT
    return _state["name"]


def current():
    return _state["name"]


def gradient(t):
    """(N,3) colours along the palette for t in 0..1 (0 = deep end, 1 = bright end)."""
    stops = np.array(PALETTES[_state["name"]], float)
    t = np.clip(np.asarray(t, float), 0, 1) * (len(stops) - 1)
    i = np.minimum(np.floor(t).astype(int), len(stops) - 2)
    f = (t - i)[..., None]
    return stops[i] * (1 - f) + stops[i + 1] * f


def cyclic(angles):
    """Colours for angles (radians) that loop smoothly around the circle."""
    a = (np.asarray(angles, float) / (2 * np.pi)) % 1.0
    return gradient(1 - np.abs(a * 2 - 1))


def wall():
    return WALLS[_state["name"]]


def counter():
    return COUNTERS[_state["name"]]


def glow():
    return tuple(0.5 + 0.5 * c for c in PALETTES[_state["name"]][1])
