"""caustic_cup: straight rays of light fall into a round mirror (a cup seen from above) and
bounce off its wall. Each ray alone is just a zig-zag line, but where many reflected rays crowd
together the light piles up into a bright curve: a caustic. After one bounce it is a nephroid,
the bright curve you can see in a cup of coffee or a ring in sunlight.

Owner, 11 Dec 2026: keep it, but a more complex shape and the light glowing more at the end.
Light now comes from 2-3 directions (evenly around the cup) and bounces 3-4 times, so several
caustics overlap into a symmetric flower; the rays are brighter and glow up after the last ray.
"""

import numpy as np

from .. import fmt_event, theme
from ..engines import rays
from ..scene import FrameSpec, Stroke

NAME = "caustic_cup"
FAMILY = "light"
FORMAT = "event"
DURATION = 32
FINGERPRINT = ["bounces", "rays", "sides"]
GLOW_S = 1.2             # after the last ray the light glows up over this long
STEP = 0.007             # light is drawn as dots this far apart along each ray (they add up)


def random_params(rng):
    return {"bounces": int(rng.choice([3, 4])), "rays": int(rng.choice([180, 220])),
            "sides": int(rng.choice([2, 3]))}            # always the complex flower (owner)


def final_count(recipe):
    return int(recipe["rays"]) * int(recipe.get("sides", 1))


def _sample(path):
    pts, part = [], []
    for j in range(len(path) - 1):
        a, b = path[j], path[j + 1]
        n = max(2, int(np.linalg.norm(b - a) / STEP))
        f = np.linspace(0, 1, n, endpoint=False)[:, None]
        pts.append(a + (b - a) * f)
        part.append(np.full(n, j))
    return np.vstack(pts), np.concatenate(part)


def build(recipe, w, h, fps):
    nb = int(recipe["bounces"])
    nd = int(recipe.get("sides", 1))
    P = fmt_event.play_seconds(recipe)
    base, xs0 = rays.fan(int(recipe["rays"]), nb)
    paths, xs, side = [], [], []
    for p, x in zip(base, xs0):                     # the directions fill in together
        for d in range(nd):
            a = 2 * np.pi * d / nd
            c, s_ = np.cos(a), np.sin(a)
            paths.append(p @ np.array([[c, s_], [-s_, c]]))
            xs.append(x)
            side.append(d)
    nr = len(paths)
    pts, part, owner = [], [], []
    for i, p in enumerate(paths):
        s, pa = _sample(p * 0.92)
        pts.append(s)
        part.append(pa)
        owner.append(np.full(len(s), i))
    pts, part, owner = np.vstack(pts), np.concatenate(part), np.concatenate(owner)
    ends = np.searchsorted(owner, np.arange(nr), side="right")
    shade = np.array([0.55] + [1.0 * 0.85 ** j for j in range(nb)])       # incoming light a bit dimmer
    if nd == 1:
        cols = np.array([theme.gradient(0.3 + 0.7 * j / max(1, nb)) for j in range(nb + 1)])
        colour = cols[part] * shade[part][:, None]
    else:                                                                  # one colour per direction
        dcol = np.array([theme.gradient(0.25 + 0.75 * d / (nd - 1)) for d in range(nd)])
        colour = dcol[np.asarray(side)[owner]] * shade[part][:, None]
    t0, t1 = 0.8, 0.84 * P
    times = t0 + (t1 - t0) * (np.arange(nr) / max(1, nr - 1)) ** 1.6     # slow first rays, then a flood
    cup = fmt_event.circle(0.92, 200)

    def shown(t):
        return int(np.searchsorted(times, t, side="right"))

    def draw(t, lay):
        m = shown(t)
        spec = FrameSpec()
        spec.strokes = [Stroke(lay.px(cup), theme.wall(), 3 * lay.u, 0.8)]          # the round mirror
        if m:
            e = ends[m - 1]
            spec.points = lay.px(pts[:e])
            spec.point_colors = colour[:e]
            glow = 1.0 + 1.4 * min(1.0, max(0.0, (t - times[-1]) / GLOW_S))       # the end glows up
            spec.point_alpha = float(np.clip(16.0 / m ** 0.55, 0.55, 4.0)) * glow * (lay.w / 1080)
            if t < times[-1] + 0.3:                                             # the newest ray's bounce points
                last = paths[m - 1] * 0.92
                spec.balls = lay.px(last[1:])
                spec.ball_colors = np.ones((len(last) - 1, 3)) * 0.9
                spec.ball_radius = 4 * lay.u
        return spec

    def counter(t):
        m = shown(t)
        return f"{m:,} ray{'s' if m != 1 else ''} · {m * nb:,} reflections"

    hits = [(float(tt), 0.5 + 0.45 * float(x), 0.5 + 0.45 * float(x), 0.8) for tt, x in zip(times, xs)]
    question = ("Light bounces inside a round cup. What appears?" if nd == 1 else
                f"Light from {nd} sides in a round cup. What appears?")
    answer = ("Rays pile up into bright curves: caustics." if nd == 1 else
              "Overlapping caustics: a flower of light.")
    show = fmt_event.Show(
        question=question,
        draw=draw, counter=counter, hits=hits, payoff=float(times[-1]),
        answer=answer,
        answer_counter="the bright curve in your coffee cup",
        levels=[])
    return fmt_event.scene(recipe, w, h, fps, show)
