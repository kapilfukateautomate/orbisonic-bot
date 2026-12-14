"""Shared pieces for the cage videos (melody_escape, shape_cages, escape_clone, color_race):
run the cages engine, fit it to the play time, draw the cages and the balls."""

import math

import numpy as np

from .. import fmt_event, theme
from ..engines import cages as eng
from ..scene import Wall

GRAVITY = 1.8
FADE_S = 0.35           # an opened cage fades out this fast (it does not shatter)


def simulate(recipe, cage_list, pos, vel, mode="escape", max_balls=1024, keep_cages=False):
    """Run the cages until they are all open (or time runs out) and pick a playback speed so the
    whole story fits the play. Returns (track, speed): play time t shows simulation time t*speed."""
    P = fmt_event.play_seconds(recipe)
    track = eng.run(cage_list, pos, vel, t_max=P * 3.0, gravity=GRAVITY, mode=mode,
                    max_balls=max_balls, seed=int(recipe.get("seed", 1)), extra=0.8)
    speed = float(np.clip(track.done / (0.86 * P), 0.7, 3.0))
    return track, speed


ESCAPE_AT = 0.92        # the final escape lands at this share of the play
MAX_SPEED = 2.6         # fastest playback of a simulation


def escape_run(recipe, setup, mode="escape", max_balls=64, tries=16):
    """Owner, 11 Dec 2026: the ball MUST get out of every ring at the end. Try set-ups
    setup(attempt) -> (cages, pos, vel) (fixed by the seed) until one opens every cage, not too
    early and within what the play can show. Returns (cages, track, speed, t_out): t_out = the
    simulation time the last cage opened (inf if no set-up managed it)."""
    P = fmt_event.play_seconds(recipe)
    target = ESCAPE_AT * P                  # sim seconds that play at normal speed
    best, best_score = None, -math.inf
    for attempt in range(tries):
        cage_list, pos, vel = setup(attempt)
        track = eng.run(cage_list, pos, vel, t_max=MAX_SPEED * target, gravity=GRAVITY, mode=mode,
                        max_balls=max_balls, seed=int(recipe.get("seed", 1)) + attempt, extra=0.5)
        if all(o < math.inf for o in track.opened):
            t_out = max(track.opened)
            if 0.6 * target <= t_out <= MAX_SPEED * target:      # plays at a natural speed: take it
                best = (cage_list, track)
                break
            score = t_out                                          # else: the latest escape so far
        else:
            score = -1e9 + sum(o < math.inf for o in track.opened)  # no escape: least bad as a fallback
        if score > best_score:
            best, best_score = (cage_list, track), score
    cage_list, track = best
    t_out = max(track.opened) if all(o < math.inf for o in track.opened) else math.inf
    end = t_out if t_out < math.inf else float(track.t[-1])
    speed = float(np.clip(end / (ESCAPE_AT * P), 0.5, MAX_SPEED))
    return cage_list, track, speed, t_out


def winner_ring(center_px, color, t_since, lay):
    """A ring of the winner's colour that grows around it after the escape."""
    f = min(1.0, max(0.0, t_since) / 0.4)
    a = np.linspace(0, 2 * np.pi, 33)
    ring = np.stack([np.cos(a), np.sin(a)], 1) * (26 + 14 * f) * lay.u
    return Wall(ring + center_px, tuple(float(c) for c in color), 4 * lay.u, 0.95, True)


def cage_walls(cage_list, opened, ts, lay, width=3.2, keep=False):
    """The cages at simulation time ts: each in its level colour; opened ones fade away."""
    n = len(cage_list)
    out = []
    for i, c in enumerate(cage_list):
        a = 1.0
        if not keep and opened[i] < math.inf and ts > opened[i]:
            a = 1.0 - (ts - opened[i]) / FADE_S
            if a <= 0:
                continue
        out.append(Wall(lay.px(eng.outline(c, ts)), fmt_event.level_color(i, n), width * lay.u, 0.95 * a))
    return out


def opened_count(opened, ts):
    return sum(1 for o in opened if o <= ts)


def hits_from(track, speed, P, pitch_of, limit_gap=0.06):
    """Bounces -> sounds in play time. pitch_of(i, cage) -> (pitch 0..1, strength, exact note or None)
    for the i-th sound."""
    out, last = [], -1.0
    for j, (t, _ball, cage, x) in enumerate(track.bounces):
        tp = t / speed
        if tp >= P:
            break
        if tp - last < limit_gap:
            continue
        pitch, strength, semis = pitch_of(len(out), cage)
        out.append((tp, pitch, float(np.clip(0.5 + x * 0.45, 0, 1)), strength, semis))
        last = tp
    return out


def ball_colors(n, palette_cols=None):
    if palette_cols is not None:
        return np.asarray(palette_cols, float)
    return np.tile(np.array(theme.gradient(0.95))[None], (n, 1))
