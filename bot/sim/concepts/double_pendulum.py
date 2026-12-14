"""double_pendulum: hundreds of double pendulums released at almost exactly the same angle
(each one a millionth of a degree or so apart). For a while they move as ONE pendulum...
then they split, and soon every one of them is doing something different: chaos.

Real physics: the equations of motion of a double pendulum (equal arms and masses), solved
with RK4 at 240 steps per second. Nothing is faked: the split happens when it happens.
Runs on the shared satisfying format (bot/sim/fmt.py): the outer bobs draw their paths, one
line at first, then a fan of different paths.
"""

import math

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "double_pendulum"
FAMILY = "pendulums"
FINGERPRINT = ["pendulums", "gap_deg", "start_deg"]
G = 9.81
STEPS_PER_S = 240
SLOW = 0.75                       # simulate(): physics seconds per sample second
SAMPLES_PER_S = 40                # path samples per build second
TRAILS = 16                       # pendulums whose paths are drawn (60 became a grey ball)
ARM = 0.47                        # arm length in unit coords (pivot at the middle)


def random_params(rng):
    return {
        "pendulums": int(rng.choice([300, 500, 800, 1000])),
        "gap_deg": float(rng.choice([1e-4, 1e-5, 1e-6])),
        "start_deg": int(rng.integers(105, 150)),
        "answer": "Tiny difference. Total chaos.",
    }


def final_count(recipe):
    return int(recipe["pendulums"])


def _accel(t1, t2, w1, w2):
    d = t1 - t2
    den = 3 - np.cos(2 * d)
    a1 = (-3 * G * np.sin(t1) - G * np.sin(t1 - 2 * t2) - 2 * np.sin(d) * (w2 * w2 + w1 * w1 * np.cos(d))) / den
    a2 = (2 * np.sin(d) * (2 * w1 * w1 + 2 * G * np.cos(t1) + w2 * w2 * np.cos(d))) / den
    return a1, a2


def simulate(n, start_deg, gap_deg, duration, fps):
    """Angles (frames, 2, n) sampled fps times a second for `duration` seconds (physics runs at SLOW)."""
    th1 = np.radians(start_deg + gap_deg * (np.arange(n) - (n - 1) / 2))
    th2 = np.radians(start_deg) * np.ones(n)
    w1, w2 = np.zeros(n), np.zeros(n)
    dt = 1 / STEPS_PER_S
    frames = int(round(duration * fps)) + 1
    out = np.zeros((frames, 2, n), np.float64)
    t_phys = 0.0
    for f in range(frames):
        target = f / fps * SLOW
        while t_phys < target - 1e-12:
            k1 = (w1, w2, *_accel(th1, th2, w1, w2))
            k2 = (w1 + k1[2] * dt / 2, w2 + k1[3] * dt / 2,
                  *_accel(th1 + k1[0] * dt / 2, th2 + k1[1] * dt / 2, w1 + k1[2] * dt / 2, w2 + k1[3] * dt / 2))
            k3 = (w1 + k2[2] * dt / 2, w2 + k2[3] * dt / 2,
                  *_accel(th1 + k2[0] * dt / 2, th2 + k2[1] * dt / 2, w1 + k2[2] * dt / 2, w2 + k2[3] * dt / 2))
            k4 = (w1 + k3[2] * dt, w2 + k3[3] * dt,
                  *_accel(th1 + k3[0] * dt, th2 + k3[1] * dt, w1 + k3[2] * dt, w2 + k3[3] * dt))
            th1 = th1 + dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            th2 = th2 + dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            w1 = w1 + dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
            w2 = w2 + dt / 6 * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])
            t_phys += dt
        out[f, 0], out[f, 1] = th1, th2
    return out


def _fmt(gap):
    digits = max(0, -int(math.floor(math.log10(gap))))
    return f"{gap:.{digits}f}"


def build(recipe, w, h, fps):
    n = int(recipe["pendulums"])
    gap = float(recipe["gap_deg"])
    B = fmt.build_seconds(recipe)
    # physics time = build time (1 s of physics per second of build)
    ang = simulate(n, float(recipe["start_deg"]), gap, B / SLOW, SAMPLES_PER_S * SLOW)
    S = len(ang)
    p1 = ARM * np.stack([np.sin(ang[:, 0]), -np.cos(ang[:, 0])], -1)          # (S, n, 2), pivot at 0
    p2 = p1 + ARM * np.stack([np.sin(ang[:, 1]), -np.cos(ang[:, 1])], -1)
    show = np.unique(np.linspace(0, n - 1, min(n, TRAILS)).astype(int))
    cols = theme.gradient(np.linspace(0.15, 1.0, n))
    look = fmt.Look(paths=[p2[:, k] for k in show], colors=[np.tile(cols[k], (S, 1)) for k in show],
                    width=1.1, alpha=0.65, spin=0.0)
    spread = np.ptp(p2, axis=1).max(axis=1) / ARM
    over = np.where(spread > 0.25)[0]
    s_split = int(over[0]) if len(over) else S - 1
    arms = show[:: max(1, len(show) // 16)]

    def draw(u, lay):
        f = S - 1 if u >= 1 else min(S - 1, int(u * (S - 1)))
        spec = fmt.flat(fmt.part(look, [f + 1] * len(show)), lay)
        together = f < s_split
        spec.walls = [Wall(lay.px(np.stack([[0.0, 0.0], p1[f, k], p2[f, k]])), tuple(cols[k]),
                           (2.6 if together else 1.2) * lay.u, 0.8 if together else 0.35)
                      for k in (arms[:1] if together else arms)]
        spec.balls = lay.px(p2[f])
        spec.ball_colors = cols
        spec.ball_radius = float(np.clip(7 - 0.004 * n, 3, 6)) * lay.u
        if together:
            spec.question, spec.counter = f"{n} pendulums. Each starts {_fmt(gap)}° apart.", "moving as one"
        else:
            spec.question, spec.counter = "Watch them split...", f"{n} different paths"
        return spec

    notes = []
    ears = show[:: max(1, len(show) // 24)]
    x2 = p2[:, ears, 0]
    for f in range(1, S):
        for c in np.where(np.sign(x2[f]) != np.sign(x2[f - 1]))[0]:
            notes.append((f / (S - 1), float(c / max(1, len(ears) - 1)), float(np.clip(0.5 + x2[f, c], 0, 1)), 0.6))
    notes.append((s_split / (S - 1), 0.0, 0.5, 1.0))
    words = fmt.Words(hook_counter=f"{n} pendulums", finale=f"They started {_fmt(gap)}° apart.",
                      finale_counter=f"{n} different paths", answer=recipe["answer"], end_counter="that's chaos")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
