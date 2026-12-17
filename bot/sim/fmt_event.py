"""The EVENT format (series 2, owner 11 Dec 2026): videos where something HAPPENS again and again
(balls multiply, escape rings, blocks collide, shapes copy themselves) instead of one drawing
slowly being built.

  0 - P        the play: the QUESTION stays on screen the whole time, a big counter under it,
               level dots (one per level, lit in the level's colour) and a sound for every event
  P - D-R      hold on the result: the answer replaces the question
  D-R - D      a fast REWIND back to the very first frame, so the Short loops seamlessly
               (or a fade to the empty start, for patterns that cannot run backwards)

No 3D part at all (owner, 11 Dec 2026). Lengths 25-45 s (recipe["duration_s"]).

A pattern supplies a Show:
  question   the question (whole play)
  draw       draw(t, lay) -> FrameSpec for play time t in 0..P (its own pictures; no texts)
  counter    counter(t) -> str
  hits       [(t, pitch 0..1, x_rel 0..1, strength)] or [(..., semis)] with an exact note
             (semitones above G3) for melodies
  payoff     the big moment (s): one burst + bell chord
  answer, answer_counter   the texts while holding on the result
  levels     [t0, t1, ...] when each level starts (level dots), or []
  ending     "rewind" | "fade"
  pad        False = no held pad chord (melodies keep their own key)
  chimes     [t, ...] a bright chime each time one step is complete (pitch climbs step by step);
             empty = one chime per level (the `levels` times after 0)
  music      owner, 11 Dec 2026, for EVERY series-2 video: no music. False (default) = no notes
             and no pad: the hits become soft ticks (sound effects, all the same pitch), plus the
             chimes, the payoff bells and the loop sweep. True only where the notes ARE the idea
             (melody_escape: every bounce plays the next note of the song).
"""

import math
from dataclasses import dataclass, field

import numpy as np

from . import fmt, theme
from .scene import Event, FrameSpec, Scene, Wall

HOLD_S = 2.6            # the answer holds this long
REWIND_S = 1.4          # then the fast rewind to the first frame
GLOW_CAP = 0.7
BURST_A = 0.16          # the payoff flash: soft (at 0.5 it showed as a solid disc over the picture)
MIN_GAP = 0.035         # never more than ~28 sounds a second (mix shares the loudness)
TICK_GAP = 0.07         # soft ticks (no-music videos): at most ~14 a second
CHIME_GAP = 0.12        # chimes: at most ~8 a second
DOT_Y = 0.158           # level dots row (fraction of the height), under the counter
MAX_DOTS = 12


class Layout(fmt.Layout):
    """Like the drawing format, but lower and bigger: the text band + level dots sit on top."""

    @property
    def cy(self):
        return self.h * 0.565

    @property
    def scale(self):
        return min(self.w * 0.45, self.h * 0.36)


@dataclass
class Show:
    question: str
    draw: object
    counter: object
    hits: list = field(default_factory=list)
    payoff: float = 0.0
    answer: str = ""
    answer_counter: str = ""
    levels: list = field(default_factory=list)
    ending: str = "rewind"
    pad: bool = True
    chimes: list = field(default_factory=list)
    music: bool = False


def play_seconds(recipe):
    """How long the play lasts in this recipe's video."""
    return float(recipe.get("duration_s", 35)) - HOLD_S - REWIND_S


def level_color(k, n):
    """Level k of n: the palette from deep to bright (each level its own colour)."""
    return tuple(float(c) for c in theme.gradient(0.15 + 0.85 * k / max(1, n - 1)))


def level_dots(levels, t, lay):
    """Small dots in a row under the counter: lit (in the level's colour) once a level starts."""
    n = min(len(levels), MAX_DOTS)
    if n < 2:
        return []
    gap = 34 * lay.u
    r = 7 * lay.u
    x0 = lay.cx - gap * (n - 1) / 2
    y = lay.h * DOT_Y
    ang = np.linspace(0, 2 * np.pi, 13)
    ring = np.stack([np.cos(ang), np.sin(ang)], 1)
    out = []
    for k in range(n):
        on = t >= levels[k]
        col = level_color(k, n) if on else (0.35, 0.35, 0.45)
        rad = r if on else r * 0.55
        out.append(Wall(ring * rad * 0.5 + [x0 + gap * k, y], col, rad, 1.0 if on else 0.5, True))
    return out


def _smooth(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def events(show, P, D):
    """Hits -> thinned sound events + one payoff burst + a riser into the loop."""
    out, last = [], -1.0
    gap = MIN_GAP if show.music else TICK_GAP
    for h in sorted(show.hits, key=lambda h: h[0]):
        t = float(h[0])
        if not 0 <= t < P or t - last < gap:
            continue
        if show.music:
            semis = float(h[4]) if len(h) > 4 and h[4] is not None else None
            out.append(Event(t, "note", float(np.clip(h[1], 0, 1)), float(np.clip(h[2], 0, 1)),
                             float(h[3]), semis=semis))
        else:
            out.append(Event(t, "tick", 0.5, float(np.clip(h[2], 0, 1)), float(np.clip(h[3], 0, 1))))
        last = t
    chimes = sorted(show.chimes) if show.chimes else sorted(float(x) for x in show.levels if x > 0)
    chimes = [t for t in chimes if 0 <= t < P]
    kept, last = [], -1.0
    for t in chimes:
        if t - last >= CHIME_GAP:
            kept.append(t)
            last = t
    n = len(kept)
    for i, t in enumerate(kept):
        out.append(Event(float(t), "chime", i / max(1, n - 1), 0.5, 1.0))
    out.append(Event(min(max(0.0, show.payoff), P - 1e-3), "burst", 0.0, 0.5, 1.0))
    if show.ending == "rewind":
        out.append(Event(D - 0.05, "rush", 0.0, 0.5, 1.0))
    return sorted(out, key=lambda e: e.t)


def sections(show, P, D):
    a = max(0.01, min(show.payoff, P) * 0.5)
    b = max(a + 0.01, min(show.payoff, P))
    return [(0.0, a, 1, 0.2), (a, b, 2, 0.6), (b, P, 3, 1.0), (P, D, 4, 1.0)]


def scene(recipe, w, h, fps, show):
    D = float(recipe.get("duration_s", 35))
    P = play_seconds(recipe)
    lay = Layout(w, h)
    flash = tuple(float(c) for c in theme.gradient(0.75))

    def frame(i):
        t = i / fps
        if t < P:
            tp, phase = t, "play"
        elif t < D - REWIND_S:
            tp, phase = P, "hold"
        else:
            s = (t - (D - REWIND_S)) / REWIND_S
            tp, phase = (P * (1 - _smooth(s)), "rewind") if show.ending == "rewind" else (P, "fade")
        spec = show.draw(tp, lay)
        spec.trail_dim = 0.0
        spec.glow_cap = GLOW_CAP
        spec.walls = list(spec.walls) + level_dots(show.levels, tp, lay)
        f = (t - show.payoff) / 0.9
        if 0 <= f < 1:
            spec.bursts = list(spec.bursts) + [(lay.cx, lay.cy, lay.scale * 1.5, BURST_A * (1 - f) ** 2, flash)]
        if phase == "hold":
            spec.question, spec.counter = show.answer or show.question, show.answer_counter or show.counter(P)
        else:
            spec.question, spec.counter = show.question, show.counter(tp)
        if phase == "fade":
            k = max(0.0, (D - t) / REWIND_S)
            _dim(spec, k)
            if D - t < fmt.LOOP_S / 2:
                spec.question = spec.counter = ""
        return spec

    music = {"sections": sections(show, P, D), "seed": int(recipe.get("seed", 1)), "style": "neon",
             "rush": 0.0, "complete": 0.0, "pad": show.pad and show.music, "kit": fmt.sound_kit(recipe)}
    return Scene(D, fps, frame, events(show, P, D), music)


def _dim(spec, k):
    spec.strokes = [type(s)(s.points, tuple(c * k for c in s.color), s.width, s.alpha) for s in spec.strokes]
    spec.walls = [Wall(wl.points, tuple(c * k for c in wl.color), wl.width, wl.alpha, wl.closed) for wl in spec.walls]
    spec.ball_colors = np.asarray(spec.ball_colors) * k
    spec.point_colors = np.asarray(spec.point_colors) * k


# ---------- small helpers the patterns share ----------

def circle(r, n=96, cx=0.0, cy=0.0, a0=0.0, a1=2 * math.pi):
    a = np.linspace(a0, a1, n)
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def warp(times, P, start=0.6, end=0.92, k=0.5):
    """Map simulation event times onto the play: the k share of the play follows the clock and
    the rest follows the event count, so dense bursts slow down and quiet parts speed up.
    Returns (sim_to_play(t_sim), play_to_sim(t_play)). Events run from `start` s to end*P."""
    times = np.sort(np.asarray(times, float))
    T = float(times[-1]) if len(times) else 1.0
    grid = np.linspace(0, T, 2000)
    count = np.searchsorted(times, grid, side="right") / max(1, len(times))
    f = start + (end * P - start) * (k * grid / max(T, 1e-9) + (1 - k) * count)
    f = np.maximum.accumulate(f + np.linspace(0, 1e-6, len(f)))

    def to_play(ts):
        return np.interp(ts, grid, f, left=start, right=end * P)

    def to_sim(tp):
        return float(np.interp(tp, f, grid, left=0.0, right=T))
    return to_play, to_sim


def fmt_count(n):
    return f"{int(n):,}"


def level_clock(n, P, start=0.8, end=0.86, morph=0.7, ease=1.0, speedup=None):
    """Times for n level-ups across the play. Returns (edges, at): at(t) -> (k, s) = the level
    being formed (1..n) and how far (0..1); level k is complete at s = 1.
    speedup=r: every step a little faster than the one before; the last takes r x the first."""
    if speedup:
        q = float(speedup) ** (1 / max(1, n - 1))
        steps = q ** np.arange(n)
        edges = start + (end * P - start) * np.concatenate([[0.0], np.cumsum(steps)]) / steps.sum()
    else:
        edges = start + (end * P - start) * (np.arange(n + 1) / n) ** ease

    def at(t):
        i = int(np.searchsorted(edges, t, side="right")) - 1
        if i < 0:
            return 1, 0.0
        if i >= n:
            return n, 1.0
        return i + 1, float(np.clip((t - edges[i]) / ((edges[i + 1] - edges[i]) * morph), 0, 1))

    def done(k):                     # when level k is complete
        return float(edges[k - 1] + (edges[k] - edges[k - 1]) * morph)

    def mid(k):                      # the middle of level k's change
        return float(edges[k - 1] + (edges[k] - edges[k - 1]) * morph * 0.5)

    def start(k):                    # owner, 17 Dec 2026: the sound goes as the shape STARTS changing
        return float(edges[k - 1] + (edges[k] - edges[k - 1]) * morph * 0.06)
    at.done = done
    at.mid = mid
    at.start = start
    return edges, at


def rainbow(pts, width, alpha=1.0, n=32, lo=0.15, hi=1.0):
    """One long polyline (px) as n strokes coloured along the palette, end to end."""
    from .scene import Stroke
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        return []
    cuts = np.linspace(0, len(pts) - 1, min(n, len(pts) - 1) + 1).astype(int)
    out = []
    for i in range(len(cuts) - 1):
        seg = pts[cuts[i]:cuts[i + 1] + 1]
        if len(seg) >= 2:
            col = tuple(float(c) for c in theme.gradient(lo + (hi - lo) * i / max(1, len(cuts) - 2)))
            out.append(Stroke(seg, col, width, alpha))
    return out
