"""tune_rings: "Can you name this tune?" One ball inside a tower of thousands of thin spinning
rings with one gap each; the counter in the middle shows the rings left. The ball bounces a few
times (a knock each), then rips through a whole run of rings (a click each) while a famous
public-domain tune plays. The longest run starts at 32 s, the last ring turns gold at 37 s and
the ball is out at 39.5 s. The owner's own design (brief "Escape_2048", 19 Dec 2026: "add this
to our daily uploads"). The renderer is bot/scripted/tune.py, the brief's code; this module
only picks what changes per video: the number of rings, the tune, the order of the runs and
bounces (same totals, so the timing stays), the colours and the star field.
"""

import math

from ..engines import melodies

NAME = "tune_rings"
FAMILY = "escapes"
FORMAT = "script"            # a stand-alone renderer in bot/scripted/ (not fmt / fmt_event)
SCRIPT = "tune.py"
DURATION = 41
FINGERPRINT = ["rings", "tune", "runs"]
RINGS = (1200, 2700)
RUNS = [4, 6, 3, 8, 5, 7, 4, 5]          # the brief's runs before the longest (10) and the last (0)
MISS = [3, 2, 3, 1, 3, 2, 2, 3, 2]       # the brief's bounces before each run (the last one: 5)
STEP = 2.36
TUNE_ROOT = {"fur_elise": 9, "mountain_king": -3, "canon_d": 2}   # minor / D major tunes


def _diff(x):
    return abs(math.remainder(x, 2 * math.pi))


def feasible(miss):
    """The brief's own check: no bounce may land in a gap (else the ball would fall through)."""
    ws = [k / 100 for k in range(-145, 146) if abs(k) > 34]
    for j, b in enumerate(miss):
        w = min(ws, key=lambda w: abs(w - (-1) ** j * .73)
                + 100 * sum(max(0, .88 - _diff(m * (STEP - w * .5))) for m in range(1, b + 1)))
        if min(_diff(m * (STEP - w * .5)) for m in range(1, b + 1)) <= .66:
            return False
    return True


def random_params(rng):
    while True:
        miss = [int(x) for x in rng.permutation(MISS)] + [5]
        if feasible(miss):
            break
    runs = [int(x) for x in rng.permutation(RUNS)] + [10, 0]
    tunes = sorted(melodies.TUNES)
    tune = "ode_to_joy" if rng.random() < .3 else str(rng.choice(tunes))
    return {"rings": int(rng.integers(*RINGS)), "tune": tune, "runs": runs, "miss": miss,
            "pal": int(rng.integers(0, 6)), "stars": int(rng.integers(1, 1000))}


def final_count(recipe):
    return int(recipe.get("rings", 2048))


def tune_notes(tune):
    """(notes, bass root) for a tune that is not the brief's Ode to Joy, moved into the brief's
    range (its middle on D, like Ode to Joy)."""
    seq = melodies.TUNES[tune]["notes"]
    shift = round(1 - (max(seq) + min(seq)) / 2)
    root = (TUNE_ROOT.get(tune, 0) + shift) % 12
    return [n + shift for n in seq], root - 12 if root > 6 else root


def env(recipe):
    """Environment variables for the renderer (missing keys = the brief's own values)."""
    out = {"RINGS": final_count(recipe), "PAL": recipe.get("pal", 0), "STARS": recipe.get("stars", 78)}
    if recipe.get("runs"):
        out["RUNS"] = ",".join(map(str, recipe["runs"]))
        out["MISS"] = ",".join(map(str, recipe["miss"]))
    tune = recipe.get("tune", "ode_to_joy")
    if tune != "ode_to_joy":
        notes, root = tune_notes(tune)
        out["NOTES"] = ",".join(map(str, notes))
        out["ROOT"] = root
    return out


def build(recipe, w, h, fps):
    raise SystemExit(f"{NAME} renders with bot/scripted/{SCRIPT} (make_video does this).")
