"""The satisfying format v3, shared by every pattern (owner, 8 Dec 2026, from the research in
docs/research/2026-12-08-satisfying-research.md):

  0 - 2.5 s    a QUESTION on screen while the build already starts from almost nothing
               (no glimpse of the finished picture any more: the ending stays a surprise)
  build        simple -> complex at a calm pace ...
  rush         ... then a speed burst (about 2x) after 62 % of the build: the surprise moment
  complete     the drawing completes -> a soft neon flash + a resolving chord
  hold         the finished drawing stays FLAT and still for 3.5 s while the helpers fade out
               (owner, 11 Dec 2026: no 3D turn at the end any more, in any video)
  end - D      the answer (the real rule behind it); the last 0.8 s fade to the empty start
               frame, so the Short loops seamlessly

A pattern only supplies:
  look   Look: the finished drawing (paths and/or dots in unit coords, y up, inside radius 1)
  build  build(u, lay) -> FrameSpec for build progress u in 0..1. Its strokes/points are the
         drawing; its walls and balls are HELPERS (ring, gear, pen) that fade out at the finale.
         build(1.0) must show exactly `look` flat, so the finale starts without a jump.
  words  Words: the hook question / finale / ending texts (the build texts come from build()).
  notes  [(u, pitch 0..1, x_rel 0..1, strength)] sounds during the build, in build progress:
         every move makes a sound.
"""

import math
from dataclasses import dataclass, field

import numpy as np

from . import alive
from .scene import Event, FrameSpec, Scene, Stroke, Wall

GLOW_CAP = 0.7          # soft ceiling on the glow: neon halo, packed drawings keep their detail
LINE_ALPHA = 0.95
T_LET_GO = 1.2          # seconds for the build helpers to fade out at the finale
QUESTION_S = 2.5        # the hook question stays this long (the build runs under it)
FINALE_S = 6.0          # 3.5 s flat hold + 2.5 s answer
ANSWER_S = 2.5
LOOP_S = 0.8            # the last 0.8 s fade to the empty start frame: a seamless loop
SLOW_UNTIL, U_AT_RUSH, DONE_AT = 0.62, 0.45, 0.92   # 45 % of the build in 62 % of the time, then ~2x
FLASH_S = 0.9           # the completion flash
MIN_NOTE_GAP = 0.11     # every move makes a sound, but never more than ~9 notes a second
CHIME_STEPS = 8         # the build is cut into 8 steps: a chime as each one finishes
ZOOM_MAX = 3.0          # camera (owner, 8 Dec 2026): start zoomed in on the small seed ...
ZOOM_POWER = 0.8        # ... and pull back step by step as it grows (<1: it still visibly grows)
ZOOM_SAMPLES = 40       # build states measured to plan the camera
ZOOM_LEAD = (0.4, 1.2)  # the camera looks this far ahead (s), so growth never leaves the frame
DEFAULT_HOOK = "One simple rule. What will it make?"
HOOKS = {                                          # the question in second one, per pattern
    "snowflake": "One freezing rule. What will it grow?",
    "chladni": "Sand on a humming metal plate. Where will it go?",
    "sunflower": "One angle, repeated. What appears?",
    "billiards": "Same start, a tiny difference. Watch.",
    "lorenz": "Three simple equations. What shape?",
    "harmonograph": "Two swinging pendulums. What will they draw?",
    "times_table": "Multiply around a circle. What appears?",
    "torus_knot": "One line, around and through. What knot?",
    "double_pendulum": "Almost the same start. How far apart?",
    "recaman": "Go back if you can, else forward. What appears?",
    "planet_orbits": "Join two planets every few days. What appears?",
    "chaos_game": "Only random jumps. Can order appear?",
    "pendulum_wave": "Pendulums of different lengths. Watch.",
    "fourier_draw": "Only spinning circles. What will they draw?",
    "spirograph": "A gear rolls around a ring. What appears?",
    "gear_bloom": "A gear rolls inside a ring. What appears?",
}


@dataclass
class Layout:
    w: int
    h: int

    @property
    def u(self):                       # text/line size unit (1.0 at 1080 px wide)
        return self.w / 1080

    @property
    def cx(self):
        return self.w / 2

    @property
    def cy(self):                      # a little above the middle (owner: "make it little up")
        return self.h * 0.45

    @property
    def scale(self):                   # pixels per unit: radius 1 always fits
        return min(self.w * 0.44, self.h * 0.30)

    def px(self, pts):
        """unit coords (y up) -> pixel coords."""
        pts = np.asarray(pts, float)
        return np.stack([self.cx + pts[..., 0] * self.scale, self.cy - pts[..., 1] * self.scale], -1)


@dataclass
class Timeline:
    D: float

    @property
    def alive(self):                   # the 3D finale starts
        return self.D - FINALE_S

    @property
    def end(self):                     # the answer
        return self.D - ANSWER_S

    @property
    def rush(self):                    # the speed burst (the surprise)
        return SLOW_UNTIL * self.alive

    @property
    def complete(self):                # the drawing is complete: flash + chord
        return DONE_AT * self.alive

    def build_t(self, u):
        """build progress u (0..1) -> time in seconds (calm, then a ~2x rush, then a short hold)."""
        u = min(1.0, max(0.0, float(u)))
        if u <= U_AT_RUSH:
            s = u / U_AT_RUSH * SLOW_UNTIL
        else:
            s = SLOW_UNTIL + (u - U_AT_RUSH) / (1 - U_AT_RUSH) * (DONE_AT - SLOW_UNTIL)
        return s * self.alive

    def build_u(self, t):
        s = min(1.0, max(0.0, float(t) / self.alive))
        if s <= SLOW_UNTIL:
            return s / SLOW_UNTIL * U_AT_RUSH
        return min(1.0, U_AT_RUSH + (s - SLOW_UNTIL) / (DONE_AT - SLOW_UNTIL) * (1 - U_AT_RUSH))


@dataclass
class Look:
    paths: list = field(default_factory=list)           # [(N,2)] unit coords, y up
    colors: list = field(default_factory=list)          # [(N,3)] one colour per point
    dots: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    dot_colors: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))
    width: float = 2.2                                  # line width at 1080 px wide
    dot_alpha: float = 0.9
    alpha: float = LINE_ALPHA                           # line strength
    dot_radius: float = 0.0                             # >0: dots are round seeds/balls (px at 1080 wide)
    spin: float = 1.0                                   # 0: the finale tilts and breathes but stays upright


@dataclass
class Words:
    hook: str = ""                      # "" = the pattern's question from HOOKS
    hook_counter: str = ""
    finale: str = ""
    finale_counter: str = ""
    answer: str = ""
    end_counter: str = ""


def look_spec(look, amount, t, lay, fade=1.0):
    """The finished drawing as a frame: amount 0 = flat, 1 = fully alive in 3D."""
    spec = FrameSpec()
    spec.trail_dim = 0.0
    spec.glow_cap = GLOW_CAP
    if look.paths:
        cols = [np.asarray(c) * fade for c in look.colors]
        spec.strokes = alive.strokes(look.paths, cols, amount, t, lay.cx, lay.cy, lay.scale,
                                     look.width * lay.u, look.alpha, spin=look.spin)
    if len(look.dots):
        px, shade = alive.place([look.dots], amount, t, lay.cx, lay.cy, lay.scale, look.spin)[0]
        cols = np.asarray(look.dot_colors) * shade[:, None] * fade
        if look.dot_radius > 0:
            spec.balls, spec.ball_colors, spec.ball_radius = px, cols, look.dot_radius * lay.u
        else:
            spec.points, spec.point_colors, spec.point_alpha = px, cols, look.dot_alpha
    return spec


def flat(look, lay):
    """The drawing flat, exactly as the finale's first frame shows it."""
    return look_spec(look, 0.0, 0.0, lay)


def part(look, upto=None, n_dots=None, dim=None):
    """A copy of `look` with only the first upto[j] points of path j (fewer than 2 = hidden), the
    first n_dots dots, and path j's colours times dim[j]. Full counts give back `look` exactly."""
    upto = [len(p) for p in look.paths] if upto is None else upto
    dim = [1.0] * len(look.paths) if dim is None else dim
    paths, cols = [], []
    for P, C, m, d in zip(look.paths, look.colors, upto, dim):
        m = int(min(len(P), m))
        if m >= 2:
            paths.append(P[:m])
            cols.append(C[:m] if d == 1.0 else np.asarray(C[:m]) * d)
    k = len(look.dots) if n_dots is None else int(n_dots)
    return Look(paths, cols, look.dots[:k], look.dot_colors[:k], look.width, look.dot_alpha, look.alpha,
                look.dot_radius, look.spin)


def _extent(spec, cx, cy):
    """How far the drawing reaches from the centre (px), helpers included."""
    parts = [s.points for s in spec.strokes] + [wl.points for wl in spec.walls]
    parts += [spec.balls, spec.points, np.asarray(spec.segments).reshape(-1, 2)]
    far = 0.0
    for p in parts:
        p = np.asarray(p, float).reshape(-1, 2)
        if len(p):
            far = max(far, float(np.hypot(p[:, 0] - cx, p[:, 1] - cy).max()))
    return far


def zoomed(spec, z, cx, cy):
    """The frame seen through the camera: scaled by z about (cx, cy); lines and dots grow a bit."""
    if abs(z - 1.0) < 1e-6:
        return spec

    def sc(p):
        p = np.asarray(p, float)
        if not p.size:
            return p
        q = p.reshape(-1, 2).copy()
        q[:, 0] = cx + (q[:, 0] - cx) * z
        q[:, 1] = cy + (q[:, 1] - cy) * z
        return q.reshape(p.shape)
    thick = z ** 0.6
    spec.strokes = [Stroke(sc(s.points), s.color, s.width * thick, s.alpha) for s in spec.strokes]
    spec.walls = [Wall(sc(wl.points), wl.color, wl.width * thick, wl.alpha, wl.closed) for wl in spec.walls]
    spec.balls, spec.points = sc(spec.balls), sc(spec.points)
    spec.segments = sc(spec.segments)
    spec.ball_radius = spec.ball_radius * z ** 0.75
    spec.bursts = [(cx + (b[0] - cx) * z, cy + (b[1] - cy) * z, b[2] * z, *b[3:]) for b in spec.bursts]
    return spec


def camera(build, tl, lay):
    """zoom(t): close in on the small start, pulling back as the drawing grows; 1.0 by completion.
    It looks ahead (the mean over ZOOM_LEAD) and the drawing's reach only grows, so the zoom
    only ever goes down and the drawing never runs off the frame."""
    us = np.linspace(0.0, 1.0, ZOOM_SAMPLES)
    reach = np.maximum.accumulate([_extent(build(float(u), lay), lay.cx, lay.cy) for u in us])
    if reach[-1] <= 0:
        return lambda t: 1.0
    raw = np.clip((reach[-1] / np.maximum(reach, 1e-9)) ** ZOOM_POWER, 1.0, ZOOM_MAX)
    ts = np.array([tl.build_t(u) for u in us])

    def at(t):
        return float(np.interp(t, ts, raw, right=1.0))

    def zoom(t):
        if t >= tl.complete:
            return 1.0
        a, b = ZOOM_LEAD
        return float(np.mean([at(t + a + (b - a) * k / 8) for k in range(9)]))
    return zoom


SOUND_KITS = ("drop", "bubble", "felt", "pluck", "hum")     # the soft kits in bot/sound.py
FUNNY_KITS = ("boing", "cartoon", "toy", "jelly")           # the funny kits (owner, 17 Dec 2026)
ALL_KITS = SOUND_KITS + FUNNY_KITS


def sound_kit(recipe):
    """Owner, 17 Dec 2026: different sound effects for different videos and shapes. A recipe can
    name its kit ("sound_kit"); otherwise it comes from the pattern + seed (always the same for
    one video, different from video to video).
    Later that day: "use funny sound effects for these videos": the escape videos (a ball breaking
    out of rings / shapes) always get a funny kit; every other video gets a funny kit half the
    time and a soft one otherwise."""
    if recipe.get("sound_kit") in ALL_KITS:
        return recipe["sound_kit"]
    import zlib
    from . import concepts
    key = f"{recipe.get('concept', '')}:{int(recipe.get('seed', 1))}".encode()
    h = zlib.crc32(key)
    mod = concepts.ALL.get(recipe.get("concept"))
    if (mod is not None and getattr(mod, "FAMILY", "") == "escapes") or (h >> 8) % 2 == 0:
        return FUNNY_KITS[h % len(FUNNY_KITS)]
    return SOUND_KITS[h % len(SOUND_KITS)]


def build_seconds(recipe):
    """How many seconds the build lasts in this recipe's video."""
    return Timeline(float(recipe.get("duration_s", 32))).alive


def grow(u, k=3.0):
    """0..1 -> 0..1: a slow, simple start that speeds up (k = how strongly)."""
    u = min(1.0, max(0.0, float(u)))
    return (math.exp(k * u) - 1) / (math.exp(k) - 1)


def ungrow(v, k=3.0):
    """inverse of grow."""
    v = min(1.0, max(0.0, float(v)))
    return math.log(1 + v * (math.exp(k) - 1)) / k


def sections(tl):
    """Music plan: quiet start, growing build, the rush, full finale, home ending."""
    a = tl.rush / 2
    return [(0.0, a, 1, 0.0), (a, tl.rush, 2, 0.35), (tl.rush, tl.complete, 3, 0.8),
            (tl.complete, tl.end, 4, 1.0), (tl.end, tl.D, 5, 1.0)]


def events(tl, notes):
    """Build notes (in build progress) -> timed, thinned soft ticks + a chime at every build step
    + the one finale burst. Owner, 12 Dec 2026: the series-2 sound for every daily video (no
    music: each move is a soft tick, each finished step a chime, pitch climbing)."""
    timed = sorted((tl.build_t(min(1.0, max(0.0, u))), p, x, s) for u, p, x, s in notes
                   if -1e-9 <= u <= 1.0 + 1e-9)
    out, last = [], -1.0
    for t, p, x, s in timed:
        if t - last >= MIN_NOTE_GAP:
            out.append(Event(t, "tick", 0.5, float(min(1.0, max(0.0, x))), float(min(1.0, max(0.0, s)))))
            last = t
    for k in range(1, CHIME_STEPS):                            # the last step is the finale burst
        out.append(Event(tl.build_t(k / CHIME_STEPS), "chime", (k - 1) / max(1, CHIME_STEPS - 2), 0.5, 1.0))
    out.append(Event(tl.rush, "rush", 0.0, 0.5, 1.0))
    out.append(Event(tl.complete, "burst", 0.0, 0.5, 1.0))
    return sorted(out, key=lambda e: e.t)


def scene(recipe, w, h, fps, look, build, words, notes=()):
    """A whole video in the satisfying format."""
    from . import theme
    D = float(recipe.get("duration_s", 32))
    tl, lay = Timeline(D), Layout(w, h)
    hook = words.hook or HOOKS.get(recipe.get("concept"), DEFAULT_HOOK)
    flash_col = tuple(float(c) for c in theme.gradient(0.7))
    done = {}

    def cam(t):
        if "zoom" not in done:
            done["zoom"] = camera(build, tl, lay)
        return done["zoom"](t)

    def helpers():
        if "spec" not in done:
            done["spec"] = build(1.0, lay)
        return done["spec"]

    def frame(i):
        t = i / fps
        if t < tl.alive:                                        # build: simple -> complex
            z = cam(t)                                          # the camera: zoom out as it grows
            spec = zoomed(build(tl.build_u(t), lay), z, lay.cx, lay.cy)
            spec.trail_dim = 0.0
            spec.glow_cap = GLOW_CAP
            if t < QUESTION_S:                                  # the question in second one
                spec.question = hook
            f = (t - tl.complete) / FLASH_S
            if 0 <= f < 1:                                      # completion: one soft neon flash
                spec.bursts = list(spec.bursts) + [(lay.cx, lay.cy, lay.scale * 1.6,
                                                    0.55 * (1 - f) ** 2, flash_col)]
            return spec
        fade = min(1.0, max(0.0, (D - t) / LOOP_S))             # the loop: fade to the empty start
        spec = look_spec(look, 0.0, 0.0, lay, fade)             # finale: the drawing stays flat (no 3D)
        let_go = (t - tl.alive) / T_LET_GO
        if let_go < 1:                                          # ring, gear, pen fade out
            h_ = helpers()
            spec.walls = [Wall(wl.points, wl.color, wl.width, wl.alpha * (1 - let_go), wl.closed)
                          for wl in h_.walls]
            if len(h_.balls) and not look.dot_radius:        # (round-dot drawings own the balls)
                spec.balls = np.asarray(h_.balls)
                spec.ball_colors = np.asarray(h_.ball_colors) * (1 - let_go)
                spec.ball_radius = h_.ball_radius
        if t < tl.end:
            spec.question, spec.counter = words.finale, words.finale_counter
        elif D - t > LOOP_S / 2:
            spec.question, spec.counter = words.answer, words.end_counter
        return spec

    music = {"sections": sections(tl), "seed": int(recipe.get("seed", 1)), "style": "neon",
             "rush": tl.rush, "complete": tl.complete, "pad": False, "kit": sound_kit(recipe)}
    return Scene(D, fps, frame, events(tl, notes), music)
