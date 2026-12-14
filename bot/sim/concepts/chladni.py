"""chladni: sand on a vibrating plate draws the plate's still lines (Ernst Chladni, 1787).

A square metal plate rings at one of its natural tones. Some parts of the plate move a lot,
others (the "nodal lines") stay perfectly still. Sand sprinkled on it is shaken off the moving
parts and comes to rest only on the still lines, so the sound draws the figure.

Model: the classic square-plate pattern
    A(x, y) = cos(n pi x) cos(m pi y) -/+ cos(m pi x) cos(n pi y)      (x, y in 0..1)
Each step every grain jumps randomly, by an amount that grows with how much the plate moves
under it (|A|); where |A| ~ 0 it barely moves, so the sand piles up on the still lines.

Runs on the shared satisfying format (bot/sim/fmt.py): an even layer of sand, then the plate
hums and the sand dances into the figure; colour shows how still each grain is (bright = at rest).
"""

import functools
import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "chladni"
FAMILY = "waves"
FINGERPRINT = ["n", "m", "sign"]
MODES = [(1, 4), (2, 5), (1, 6), (3, 6), (2, 7), (3, 8), (4, 7), (3, 5), (1, 8), (5, 8)]
GRAINS = 16000
STEPS = 260                 # shaking steps simulated
STAGES = 120                # states the build steps through
JUMP = 0.045                # biggest jump (plate units, plate = 2 wide) where the plate moves most
REST = 0.10                 # |A| below this counts as "at rest" for the counter
HALF = 0.92                 # half the plate width in unit coords
SPRINKLE = 0.3              # build progress while the sand is still being sprinkled on


def random_params(rng):
    n, m = MODES[int(rng.integers(len(MODES)))]
    return {"n": int(n), "m": int(m), "sign": int(rng.choice([-1, 1])),
            "answer": "The sound drew it. The sand only rested."}


def amplitude(xy, n, m, sign):
    """|plate motion| (0..~1) at plate coords xy in -1..1."""
    x, y = (xy[..., 0] + 1) / 2, (xy[..., 1] + 1) / 2
    a = (np.cos(n * np.pi * x) * np.cos(m * np.pi * y)
         + sign * np.cos(m * np.pi * x) * np.cos(n * np.pi * y))
    return np.abs(a) / 2


def stage_steps():
    k = np.arange(STAGES + 1) / STAGES
    return np.round(STEPS * k ** 1.6).astype(int)


@functools.lru_cache(maxsize=8)
def shake(n, m, sign, grains=GRAINS, seed=1):
    """Grain positions (float32, plate coords -1..1) at every stage."""
    rng = np.random.default_rng(seed)
    p = rng.uniform(-1, 1, (grains, 2))
    out, done = [], 0
    for s in stage_steps():
        while done < s:
            a = amplitude(p, n, m, sign)
            p = p + rng.normal(0, 1, p.shape) * (JUMP * a)[:, None]
            p = np.where(p > 1, 2 - p, p)                      # grains bounce off the rim
            p = np.where(p < -1, -2 - p, p)
            done += 1
        out.append(p.astype(np.float32))
    return out


def final_count(recipe):
    return GRAINS


def build(recipe, w, h, fps):
    n, m, sign = int(recipe["n"]), int(recipe["m"]), int(recipe["sign"])
    frames = shake(n, m, sign)
    size = 2.4                                                  # grain radius at 1080 px wide
    rim = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float) * HALF * 1.03

    def look_of(p):
        a = amplitude(p.astype(float), n, m, sign)
        still = np.clip(1 - a / 0.35, 0, 1)
        cols = theme.gradient(0.15 + 0.85 * still) * (0.45 + 0.55 * still)[:, None]
        return fmt.Look(dots=p.astype(float) * HALF, dot_colors=cols, dot_radius=size, spin=1.0), a

    look, _ = look_of(frames[-1])

    def draw(u, lay):
        k = STAGES if u >= 1.0 else min(STAGES, int(u * STAGES))
        lk, a = (look, amplitude(frames[-1].astype(float), n, m, sign)) if k == STAGES else look_of(frames[k])
        shown = GRAINS if u >= SPRINKLE else max(1, int(GRAINS * u / SPRINKLE))
        spec = fmt.flat(lk if shown == GRAINS else fmt.part(lk, n_dots=shown), lay)
        a = a[:shown]
        spec.walls = [Wall(lay.px(rim), theme.wall(), 1.6 * lay.u, 0.35, closed=True)]
        spec.counter = f"{int((a < REST).sum()):,} grains at rest"
        spec.question = "Sand jumps where the plate moves and rests where it is still."
        return spec

    notes = []
    for k in range(1, STAGES + 1):                              # the plate's hum: a note per stage
        a = amplitude(frames[k].astype(float), n, m, sign)
        settled = float((a < REST).mean())
        notes.append((k / STAGES, min(1.0, settled * 1.2), 0.5 + 0.3 * math.sin(0.9 * k), 0.4 + 0.4 * settled))
    words = fmt.Words(hook_counter=f"{GRAINS:,} grains", finale="Only the still lines keep their sand.",
                      finale_counter=f"mode {n}-{m}", answer=recipe["answer"], end_counter="Chladni figure")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
