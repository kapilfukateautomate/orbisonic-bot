"""recaman: Recamán's sequence. Start at 0. On step n, jump BACK n if that lands on a new
number above 0; otherwise jump FORWARD n. Each jump is drawn as a half circle, alternating
right and left of the number line (it runs up the screen). One simple rule, and the arcs grow
into a big, layered pattern.

The first jumps are slow and the working is written out ("6 is taken -> 13 + 7 = 20") so the
viewer learns the rule; then the same rule runs faster while the view zooms out. Runs on the
shared satisfying format (bot/sim/fmt.py).

Fact used at the end (checked: OEIS A005132, Sloane 2023 arXiv:2301.03149): even after 10^230
steps (B. Chaffin, 2018) the number 852,655 has never appeared, and nobody knows if it ever will.
"""

import numpy as np

from .. import fmt, theme
from ..scene import Wall

NAME = "recaman"
FAMILY = "numbers"
FINGERPRINT = ["steps", "first_up"]
SLOW = 12                         # jumps shown one by one with the sum written out
ARC_PTS = 120
HALF = 0.96                       # the number line runs from -HALF (0) to +HALF (the top number)


def random_params(rng):
    return {
        "steps": int(rng.choice([180, 210, 240, 270, 300])),
        "first_up": bool(rng.integers(0, 2)),
        "answer": "852,655 has never appeared, even after 10²³⁰ steps.",
    }


def final_count(recipe):
    return int(recipe["steps"])


def sequence(n):
    """a[0..n] and, for each step, why it went where it went: 'back' | 'taken' | 'low'."""
    a, why, seen = [0], [""], {0}
    for k in range(1, n + 1):
        cur = a[-1]
        if cur - k > 0 and cur - k not in seen:
            nxt, r = cur - k, "back"
        else:
            nxt, r = cur + k, ("taken" if cur - k > 0 else "low")
        a.append(nxt)
        why.append(r)
        seen.add(nxt)
    return a, why


def working(k, a, why):
    cur, nxt = a[k - 1], a[k]
    if why[k] == "back":
        return f"{cur} − {k} = {nxt}"
    if why[k] == "taken":
        return f"{cur - k} is taken → {cur} + {k} = {nxt}"
    return f"{cur} − {k} is below 1 → {cur} + {k} = {nxt}"


def _schedule(n, total):
    """Start and slot length of every jump (1..n), in build seconds: the first SLOW jumps slow,
    the rest faster and faster, the last one finishing a little before `total`."""
    starts, slots = [0.0] * (n + 1), [0.0] * (n + 1)
    t, slow = 0.0, min(1.0, total / 27.0)       # shorter videos: a shorter slow start
    for k in range(1, min(SLOW, n) + 1):
        d = (1.15 - 0.45 * (k - 1) / max(1, SLOW - 1)) * slow
        starts[k], slots[k] = t, d
        t += d
    rest = n - SLOW
    if rest > 0:
        span, d0 = total - 0.5 - t, 0.5 * slow
        lo, hi = 0.5, 1.0                       # geometric slots: d0 * q^j must fill the span
        for _ in range(60):
            q = (lo + hi) / 2
            got = d0 * (1 - q ** rest) / (1 - q)
            lo, hi = (q, hi) if got < span else (lo, q)
        for j in range(rest):
            d = d0 * q ** j
            starts[SLOW + 1 + j], slots[SLOW + 1 + j] = t, d
            t += d
    return starts, slots


def build(recipe, w, h, fps):
    n = int(recipe["steps"])
    up_first = bool(recipe.get("first_up", True))
    a, why = sequence(n)
    B = fmt.build_seconds(recipe)
    starts, slots = _schedule(n, B)
    t_fast = starts[SLOW + 1] if n > SLOW else B
    top = max(a)
    cols = theme.gradient(0.3 + 0.6 * np.arange(n + 1) / n)
    s = np.linspace(0, 1, ARC_PTS)
    along, out = (1 - np.cos(np.pi * s)) / 2, np.sin(np.pi * s)       # half circle: 0 -> 1 along, height

    def arc(k, span):
        """jump k as a half circle in unit coords, for a view where `span` fills the line."""
        sign = 1 if ((k % 2 == 1) == up_first) else -1
        x0, x1 = a[k - 1], a[k]
        y = -HALF + 2 * HALF * (x0 + (x1 - x0) * along) / span
        x = sign * abs(x1 - x0) / 2 * out * 2 * HALF / span
        return np.stack([x, y], 1)

    look = fmt.Look(paths=[arc(k, top) for k in range(1, n + 1)],
                    colors=[np.tile(cols[k], (ARC_PTS, 1)) for k in range(1, n + 1)], width=1.4, alpha=0.6, spin=0.0)

    # the view zooms out (only) so every number and arc fits; it reaches the full view at the end
    grid = np.linspace(0, B, 2001)
    run_max = np.maximum.accumulate(np.array(a, float))
    target = np.array([min(top, max(12.0, 1.06 * run_max[int(np.searchsorted(starts[1:], t + 0.7, side="right"))]))
                       for t in grid])
    span = target.copy()
    keep = np.exp(-(grid[1] - grid[0]) / 0.35)
    for i in range(1, len(grid)):
        span[i] = max(span[i - 1], target[i] + (span[i - 1] - target[i]) * keep)
    span[-1] = top

    def view(t):
        sp = float(np.interp(t, grid, span))
        e = min(1.0, max(0.0, (t - 0.94 * B) / (0.06 * B)))
        return sp + (top - sp) * e * e * (3 - 2 * e)

    def progress(k, t):
        if t < starts[k]:
            return 0.0
        p = min(1.0, (t - starts[k]) / max(1e-6, min(0.85 * slots[k], 0.9)))
        return p * p * (3 - 2 * p)

    def draw(u, lay):
        t = u * B
        sp = top if u >= 1 else view(t)
        paths, pc, last, live = [], [], 0, None
        for k in range(1, n + 1):
            p = progress(k, t)
            if p <= 0:
                break
            last = k
            m = max(2, int(round(p * (ARC_PTS - 1))) + 1)
            P = arc(k, sp)[:m]
            if p < 1:
                live = P
            paths.append(P)
            pc.append(np.tile(cols[k], (m, 1)))
        spec = fmt.flat(fmt.Look(paths=paths, colors=pc, width=look.width, alpha=look.alpha, spin=0.0), lay)
        line = np.array([[0, -HALF - 0.02], [0, HALF + 0.02]])
        spec.walls = [Wall(lay.px(line), theme.wall(), 2 * lay.u, 0.35)]
        if live is not None:                                         # the jump being made, bright
            spec.walls.append(Wall(lay.px(live), tuple(np.clip(cols[last] * 1.2, 0, 1)), 2.6 * lay.u, 0.95))
        scale = 2 * HALF * lay.scale / sp                            # px per number
        if scale >= 5:
            tick = 7 * lay.u * min(1.0, scale / 25)
            for v in sorted(set(a[: last + 1])):
                y = lay.px([[0, -HALF + 2 * HALF * v / sp]])[0, 1]
                spec.walls.append(Wall(np.array([[lay.cx - tick, y], [lay.cx + tick, y]]), theme.wall(), 1.6 * lay.u, 0.8))
        dot = live[-1] if live is not None else (arc(last, sp)[-1] if last else np.array([0.0, -HALF]))
        spec.balls = lay.px(dot[None, :])
        spec.ball_colors = np.array([theme.wall()])
        spec.ball_radius = 6 * lay.u
        if t < t_fast:
            spec.question = "Step n: jump back n if the number is new. If not, jump forward."
            spec.counter = working(last, a, why) if last else "start at 0"
        else:
            spec.question = "Same rule, every step. Back if new, else forward."
            spec.counter = f"step {last}: at {a[last]}"
        return spec

    notes = [(starts[k] / B, a[k] / top, 0.15 + 0.7 * a[k] / top, 0.9 if k <= SLOW else 0.55)
             for k in range(1, n + 1)]
    words = fmt.Words(hook_counter=f"{n} steps, one rule", finale=f"{n} steps of Recamán's sequence.",
                      finale_counter="one rule drew all of this", answer=recipe["answer"],
                      end_counter="nobody knows if it ever will")
    return fmt.scene(recipe, w, h, fps, look, draw, words, notes)
