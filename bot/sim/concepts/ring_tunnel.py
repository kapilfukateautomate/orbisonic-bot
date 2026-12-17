"""ring_tunnel: one ball inside hundreds (often 1,000+) of thin rings packed tightly around it,
each ring with one turning gap (engine: ringfield). It starts in the tiny middle ring with the
number of rings left written inside it. Every bounce plays the next note of a public-domain tune;
every ring it breaks through shatters into sparks with a soft pop. Where the gaps line up it
smashes dozens of rings in a row, where they do not it is trapped for a few bounces.

Owner, 17 Dec 2026 (after a reference Short): start small and start moving at once, the camera
zooms OUT as rings break so the ring the ball is in always stays the same size on screen, a
sound exactly when something happens. Later that day: "more of this type with different shapes,
the ball must escape": `shape` = circles, triangles, squares, pentagons, hexagons or octagons
(slowly twisting stacks), and every video ends with the ball out of the last one. Our own look (the video's neon palette, our counter and
words), our own sounds and only public-domain tunes: never the reference's song or style.
"""

import math
from functools import lru_cache

import numpy as np

from .. import fmt_event, theme
from ..engines import melodies
from ..engines import ringfield as rf
from ..scene import FrameSpec, Stroke, Wall

NAME = "ring_tunnel"
FAMILY = "escapes"
FORMAT = "event"
DURATION = 40
FINGERPRINT = ["tune", "shape", "variant"]
SHAPES = (0, 0, 3, 4, 5, 6, 8)      # 0 = circles (twice as likely: the owner's favourite)
SHAPE_WORDS = {0: ("ring", "rings"), 3: ("triangle", "triangles"), 4: ("square", "squares"),
               5: ("pentagon", "pentagons"), 6: ("hexagon", "hexagons"), 8: ("octagon", "octagons")}
POOL = 4000             # rings simulated; the video keeps the ones broken in time
MIN_RINGS = 350
FIRST_BREAK_MAX = 3.0   # the first ring must break within the first 3 s (a lively start)
MAX_STUCK = 5.0         # never trapped longer than this
END_GAP = 0.9           # the last ring breaks this long before the play ends
CAM_TAU = 0.16          # camera smoothing (s): zooms out right behind the breaks
PUSH_IN = 0.30          # trapped: the camera eases in up to e**0.3 = 1.35x closer ...
PUSH_TAU = 1.4          # ... over about this many seconds
END_OUT = 1.6           # after the last ring: pull back this fast (log zoom per second) ...
END_OUT_MAX = 1.2       # ... up to e**1.2 = 3.3x further out
RING_K = 240            # points per ring outline
SPARK_S = 0.7           # sparks of a broken ring live this long
RIPPLE_S = 0.55         # the wave from a bounce


def random_params(rng):
    return {"tune": str(rng.choice(sorted(melodies.TUNES))), "shape": int(rng.choice(SHAPES)),
            "variant": int(rng.integers(0, 1000))}


def words(recipe):
    return SHAPE_WORDS[int(recipe.get("shape", 0))]


def text_fields(recipe):
    """Extra words for the titles: {shape} / {shapes} (capitalised)."""
    one, many = words(recipe)
    return {"shape": one.capitalize(), "shapes": many.capitalize()}


@lru_cache(maxsize=16)
def _plan(seed, variant, P, sides=0):
    """Try set-ups (fixed by the seed) until one is lively from the start, never stuck too long and
    breaks many rings. Returns the trimmed run (its last ring breaks just before the play ends)."""
    best, best_score = None, -math.inf
    for attempt in range(24):
        rng = np.random.default_rng([seed, variant, attempt])
        field = rf.make_field(rng, POOL, sides)
        r = rf.run(field, P - END_GAP, angle0=float(rng.uniform(0, 2 * np.pi)))
        n = len(r.break_t)
        if n < 2:
            continue
        times = np.concatenate([[0.0], r.break_t])
        stuck = float(np.diff(times).max())
        first = float(r.break_t[0])
        last = float(r.break_t[-1])
        ok = n >= MIN_RINGS and first <= FIRST_BREAK_MAX and stuck <= MAX_STUCK and last >= P - 2.5
        score = n / 100 - 3 * max(0, first - FIRST_BREAK_MAX) - 2 * max(0, stuck - MAX_STUCK) \
            - 2 * max(0, P - 2.5 - last) + (1000 if ok else 0)
        if score > best_score:
            best, best_score = r, score
        if ok:
            break
    n = int(np.searchsorted(best.break_t, P - END_GAP, side="right"))   # an event may overshoot t_max
    return rf.trim(best, max(1, n))


def _run(recipe):
    P = fmt_event.play_seconds(recipe)
    return _plan(int(recipe.get("seed", 1)), int(recipe.get("variant", 0)), round(P, 3),
                 int(recipe.get("shape", 0)))


def final_count(recipe):
    return len(_run(recipe).break_t)


def _camera(r, P, lay):
    """Screen scale over time: the ring the ball is in keeps (about) the same size on screen,
    starting small and slowly growing; the camera eases out right behind the breaks."""
    dt = 1 / 120
    ts = np.arange(0, P + 1.0, dt)
    k = np.searchsorted(r.break_t, ts, side="right")
    # owner, 17 Dec 2026: "improve the zoom in and zoom out": while the ball is trapped the camera
    # slowly PUSHES IN on its ring (tension); every break pulls it back out right behind the ball;
    # after the last ring it pulls far back so the ball is seen flying out of everything.
    last = np.where(k > 0, r.break_t[np.maximum(k - 1, 0)], 0.0)
    push = PUSH_IN * (1 - np.exp(-(ts - last) / PUSH_TAU))
    end = float(r.break_t[-1])
    away = np.clip(ts - end, 0, None) * END_OUT
    target = k * math.log(r.field.g) - push + np.minimum(away, END_OUT_MAX)
    smooth = np.empty_like(target)
    a = 1 - math.exp(-dt / CAM_TAU)
    acc = target[0]
    for i, x in enumerate(target):
        acc += (x - acc) * a
        smooth[i] = acc
    screen = lay.scale * (0.26 + 0.12 * np.clip(ts / P, 0, 1))        # ring size on screen (px)
    scale = screen / np.exp(smooth)

    def at(t):
        return float(np.interp(t, ts, scale))
    return at


def build(recipe, w, h, fps):
    tune = recipe["tune"]
    P = fmt_event.play_seconds(recipe)
    r = _run(recipe)
    f = r.field
    N = len(r.break_t)
    lay = fmt_event.Layout(w, h)
    cam = _camera(r, P, lay)
    cx, cy = lay.cx, lay.cy
    reach = math.hypot(max(cx, w - cx), max(cy, h - cy)) * 1.05
    lg = math.log(f.g)
    cols = np.array([theme.gradient(0.12 + 0.88 * x) for x in np.linspace(0, 1, 64)], float)
    payoff = float(r.break_t[-1])

    def px(p, s):
        p = np.asarray(p, float)
        return np.stack([cx + p[..., 0] * s, cy - p[..., 1] * s], -1)

    def rings(t, k, s):
        """Every unbroken ring that is on screen, in colour groups (one polyline call per group)."""
        if k >= N:
            return []
        last = min(N, k + int(math.log(max(1.0, reach / max(1e-9, s * math.exp(k * lg)))) / lg) + 2)
        idx = np.arange(k, last)
        rad = np.exp(idx * lg) * s
        gap = f.gap(idx, t)
        arc = np.linspace(0, 1, RING_K)[None, :] * (2 * np.pi - 2 * f.hw) + (gap + f.hw)[:, None]
        rr = f.edge_r(idx[:, None], arc) * s if f.sides else rad[:, None]
        pts = np.stack([cx + rr * np.cos(arc), cy - rr * np.sin(arc)], -1)
        out = []
        cur = s * math.exp(k * lg)
        groups = np.array_split(np.arange(len(idx)), min(len(idx), 18))
        for gi, sel in enumerate(groups):
            if not len(sel):
                continue
            mid = idx[sel].mean()
            col = cols[int(63 * mid / max(1, N - 1))]
            near = rad[sel].mean() / cur
            alpha = float(np.clip(0.95 * near ** -0.45, 0.28, 0.95))
            if gi == 0 and len(sel) > 1:                       # the ring the ball is in: bright
                out.append(Stroke(pts[sel[:1]], tuple(0.55 + 0.45 * c for c in col), 3.2 * lay.u, 1.0))
                sel = sel[1:]
            out.append(Stroke(pts[sel], tuple(col), 1.0 * lay.u, alpha))
        return out

    def sparks(t, s):
        a = int(np.searchsorted(r.break_t, t - SPARK_S, side="left"))
        b = int(np.searchsorted(r.break_t, t, side="right"))
        if b <= a:
            return [], []
        segs, bursts = [], []
        for i in range(max(a, b - 240), b):
            age = t - r.break_t[i]
            Ri = math.exp(i * lg)
            rng = np.random.default_rng(i)
            out_dir = math.atan2(r.break_p[i][1], r.break_p[i][0])
            ang = out_dir + rng.normal(0, 0.9, 5)
            sp = rng.uniform(0.25, 0.9, 5) * Ri
            d = np.stack([np.cos(ang), np.sin(ang)], 1) * sp[:, None]
            head = r.break_p[i] + d * age * (1 - 0.5 * age / SPARK_S)
            tail = head - d * 0.04
            fade = (1 - age / SPARK_S) ** 1.5
            segs.append((np.stack([px(tail, s), px(head, s)], 1), fade))
            if age < 0.22 and i >= b - 6:
                q = px(r.break_p[i], s)
                bursts.append((float(q[0]), float(q[1]), 60 * lay.u, 0.22 * (1 - age / 0.22),
                               tuple(float(c) for c in cols[int(63 * i / max(1, N - 1))])))
        strokes = []
        for lo, hi in ((0.66, 1.01), (0.33, 0.66), (0.0, 0.33)):
            part = [sg for sg, fd in segs if lo <= fd < hi]
            if part:
                strokes.append(Stroke(np.concatenate(part), (1.0, 0.96, 0.85), 2.0 * lay.u, (lo + hi) / 2 + 0.1))
        return strokes, bursts

    def ripples(t, s, cur_px):
        a = int(np.searchsorted(r.bounce_t, t - RIPPLE_S, side="left"))
        b = int(np.searchsorted(r.bounce_t, t, side="right"))
        out = []
        ang = np.linspace(0, 2 * np.pi, 72)
        for i in range(max(a, b - 2), b):
            age = (t - r.bounce_t[i]) / RIPPLE_S
            q = px(r.bounce_p[i], s)
            rad = cur_px * (0.1 + 0.9 * age)
            ring = np.stack([q[0] + rad * np.cos(ang), q[1] + rad * np.sin(ang)], 1)
            out.append(Wall(ring, (0.8, 0.95, 1.0), 1.6 * lay.u, 0.5 * (1 - age) ** 2, True))
        return out

    def draw(t, lay_):
        s = cam(t)
        k = r.ring_at(t)
        cur_px = s * math.exp(min(k, N) * lg)
        spec = FrameSpec()
        spec.strokes = rings(t, k, s)
        sp, bursts = sparks(t, s)
        spec.strokes += sp
        spec.bursts = bursts
        spec.walls = ripples(t, s, cur_px)
        # the ball and a short comet tail behind it
        ball = px(r.ball(t), s)
        tail = px(np.array([r.ball(t - d) for d in np.linspace(0.16, 0, 9)]), s)
        for j in range(len(tail) - 1):
            spec.strokes.append(Stroke(tail[j:j + 2], (0.75, 0.95, 1.0), 6 * lay.u * (j + 1) / 8,
                                       0.12 + 0.6 * j / 8))
        spec.balls = ball[None, :]
        spec.ball_colors = np.ones((1, 3))
        spec.ball_radius = max(5 * lay.u, rf.BALL * cur_px) if k < N else 8 * lay.u
        if k < N:                                          # rings left, big, inside the ring
            size = float(np.clip(0.52 * cur_px / lay.u, 40, 230))
            spec.labels = [(f"{N - k:,}", cx, cy, size, (245, 245, 250))]
        return spec

    def counter(t):
        k = r.ring_at(t)
        return f"all {words(recipe)[1]} broken!" if k >= N else f"{k:,} broken · {N - k:,} to go"

    hits = []
    for i, tb in enumerate(r.bounce_t):
        if tb > payoff:
            break
        x_rel = float(np.clip(0.5 + 0.5 * r.bounce_p[i][0] / math.exp(r.bounce_ring[i] * lg), 0, 1))
        hits.append((float(tb), melodies.pitch01(tune, i), x_rel, 1.0,
                     melodies.semis_g3(melodies.note(tune, i))))
    many = words(recipe)[1]
    show = fmt_event.Show(
        question=f"{N:,} {many}. Every bounce is one note. The tune?",
        draw=draw, counter=counter, hits=hits, payoff=payoff,
        chimes=[float(x) for x in r.break_t],               # a soft pop at every ring it breaks
        answer=f"Out of all {N:,}! The tune: {melodies.TUNES[tune]['name']}",
        answer_counter=melodies.TUNES[tune]["by"], levels=[], pad=False, music=True)
    return fmt_event.scene(recipe, w, h, fps, show)
