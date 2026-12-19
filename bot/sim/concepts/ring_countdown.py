"""ring_countdown: one ball inside a stack of spinning rings, each with one gap, and a counter of
the rings left. It bounces around the inside, then tears through hundreds of rings at once when
the gaps line up, seven runs in all, until 1 ring is left at 17 s and the ball is out at 18.56 s
("ESCAPED"). The owner's own design (brief "Escape_1794", 19 Dec 2026: "add this to our daily
uploads"). The renderer is bot/scripted/countdown.py, the brief's code; this module only picks
what changes per video: the number of rings, the colours, the musical key and where the run
starts on the circle.
"""

import math

NAME = "ring_countdown"
FAMILY = "escapes"
FORMAT = "script"            # a stand-alone renderer in bot/scripted/ (not fmt / fmt_event)
SCRIPT = "countdown.py"
DURATION = 20
FINGERPRINT = ["rings", "hue", "key"]
RINGS = (1100, 2500)


def random_params(rng):
    return {"rings": int(rng.integers(*RINGS)), "hue": int(rng.integers(0, 12)) * 30,
            "key": int(rng.integers(0, 5)), "rot": round(float(rng.uniform(0, 2 * math.pi)), 2)}


def final_count(recipe):
    return int(recipe.get("rings", 1794))


def env(recipe):
    """Environment variables for the renderer (missing keys = the brief's own values)."""
    return {"RINGS": final_count(recipe), "HUE": recipe.get("hue", 0), "KEY": recipe.get("key", 1),
            "ROT": recipe.get("rot", 0)}


def build(recipe, w, h, fps):
    raise SystemExit(f"{NAME} renders with bot/scripted/{SCRIPT} (make_video does this).")
