# Satisfying Format, Phase 1 (shared parts + Gear Bloom) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One test video of the new format: a 3 s glimpse of the finished, moving Gear Bloom, then a simple-to-complex build, a moving 3D finale, calm piano music, a sharper 1440×2560 picture with the pattern higher on screen.

**Architecture:** Shared parts are built once: picture settings (render.py, make_video.py), a 3D "alive" helper (bot/sim/alive.py) that turns any finished 2D drawing into a tilted, turning, breathing, light-waved 3D object, and a "piano" music style (bot/sound.py). Gear Bloom is a new concept module (bot/sim/concepts/gear_bloom.py) that uses them. Timings are fractions of the duration so the 20 s test scenes work.

**Tech Stack:** Python 3.12, numpy, OpenCV, Pillow, ffmpeg; pytest; GitHub Actions (all tests and renders run there; nothing on the laptop).

**Spec:** docs/superpowers/specs/2026-12-06-satisfying-format-design.md

## Global Constraints

- Video 40 s, 60 fps, 1440×2560 (env VIDEO_W/VIDEO_H override); x264 crf 17.
- Timeline: hook 0–7.5 % of D (3 s), fade to 10 % (4 s), build to 75 % (30 s), alive to 92.5 % (37 s), ending to D.
- Pattern centre at 45 % of the height.
- Music: calm piano + soft pads made in code; no booms, risers or noise in the "piano" style.
- Exactly one "burst" event per scene (the finale start); music sections contiguous from 0 to D.
- Titles: short curiosity titles in our own words (never Kinetickle's wording).
- Daily uploads stay paused (UPLOAD_ENABLED=false); test videos never upload.
- No installs, renders or test runs on the owner's laptop: push, then run the "Tests" / "Make test video" workflows.

## Review Focus

- Very short test scenes (D = 20 s at 30 fps, 270×480): every timing must scale with D → covered by the generic tests in tests/test_concepts.py (they build every concept at D = 20).
- The hook→build cut must not flash: frame at 3.4 s (fade) must be darker than the hook → test in Task 4.
- The finale must start flat (amount 0 = same picture as the 2D build) so there is no jump → test in Task 2.
- Piano music with no sections (no song plan) must stay silent → test in Task 3.
- Big rings (240 teeth, gear ~170) must not make frames too slow: the stroke count stays bounded by chunking → test in Task 4 (strokes per frame ≤ 600).

---

### Task 1: Sharper, brighter picture

**Files:**
- Modify: `bot/make_video.py` (default size), `bot/render.py` (EXPOSURE, crf)
- Test: `tests/test_render_sound.py`

**Interfaces:**
- Produces: `render.EXPOSURE == 1.6`, default video size 1440×2560.

- [ ] **Step 1: Write the failing test** (append to tests/test_render_sound.py)

```python
def test_picture_defaults_are_sharp_and_bright(monkeypatch):
    from bot import make_video, render
    monkeypatch.delenv("VIDEO_W", raising=False)
    monkeypatch.delenv("VIDEO_H", raising=False)
    assert make_video.default_size() == (1440, 2560)
    assert render.EXPOSURE >= 1.6
    assert "17" in render.ENCODE_CRF
```

- [ ] **Step 2: Implement**

render.py: `EXPOSURE = 1.6`; add `ENCODE_CRF = "17"` and use it in the ffmpeg command instead of `"19"`.
make_video.py: add

```python
def default_size():
    return int(os.environ.get("VIDEO_W", 1440)), int(os.environ.get("VIDEO_H", 2560))
```

and in `main` use `w, h = default_size()`.

- [ ] **Step 3: Commit, push, run Tests workflow; expect PASS**

---

### Task 2: The "alive" 3D helper

**Files:**
- Create: `bot/sim/alive.py`
- Test: `tests/test_alive.py`

**Interfaces:**
- Produces:
  - `alive.place(paths, amount, t, cx, cy, scale) -> list[(px (N,2) float, shade (N,) float)]`. `paths` = list of (N,2) arrays in unit coords (y up). `amount` 0 = flat 2D (px = cx + x*scale, cy − y*scale), 1 = full tilt/turn/breathe.
  - `alive.strokes(paths, colors, amount, t, cx, cy, scale, width, alpha, chunk=120, wave=True) -> list[Stroke]`. `colors` = list of (N,3) arrays matching paths.

- [ ] **Step 1: Write the failing test** (tests/test_alive.py)

```python
import numpy as np

from bot.sim import alive


def _circle(n=200):
    s = np.linspace(0, 2 * np.pi, n)
    return np.stack([np.cos(s), np.sin(s)], 1)


def test_flat_when_amount_is_zero():
    out = alive.place([_circle()], 0.0, 5.0, 100, 200, 50)
    px, shade = out[0]
    assert np.allclose(px[:, 0], 100 + _circle()[:, 0] * 50, atol=1e-6)
    assert np.allclose(px[:, 1], 200 - _circle()[:, 1] * 50, atol=1e-6)
    assert np.allclose(shade, 1.0)


def test_tilted_has_depth_and_stays_finite():
    px, shade = alive.place([_circle()], 1.0, 3.0, 100, 200, 50)[0]
    assert np.isfinite(px).all()
    assert 0.35 <= shade.min() < shade.max() <= 1.0


def test_strokes_are_bounded_and_coloured():
    cols = [np.ones((200, 3)) * 0.5]
    st = alive.strokes([_circle()], cols, 1.0, 2.0, 100, 200, 50, 2.0, 0.9, chunk=40)
    assert 4 <= len(st) <= 6
    assert all(0 <= c <= 1.0 for s in st for c in s.color)
```

- [ ] **Step 2: Implement** (bot/sim/alive.py)

```python
"""Bring a finished 2D drawing to life: it lifts into 3D, tilts, turns slowly, breathes, and
a soft light wave runs along its lines. amount 0 = exactly the flat drawing (no jump when the
finale starts), 1 = fully alive."""

import numpy as np

from .scene import Stroke

DIST = 3.2          # camera distance in drawing radii


def place(paths, amount, t, cx, cy, scale):
    a = float(np.clip(amount, 0, 1))
    tilt = a * (0.75 + 0.12 * np.sin(0.5 * t))            # lean back (radians)
    turn = a * 0.35 * t                                   # slow spin in the plane
    wobble = a * 0.25 * np.sin(0.37 * t)                  # gentle side-to-side
    breathe = 1 + a * 0.04 * np.sin(1.6 * t)
    ct, st = np.cos(turn), np.sin(turn)
    out = []
    for P in paths:
        P = np.asarray(P, float) * breathe
        x = P[:, 0] * ct - P[:, 1] * st
        y = P[:, 0] * st + P[:, 1] * ct
        z = np.zeros_like(x)
        y, z = y * np.cos(tilt) - z * np.sin(tilt), y * np.sin(tilt) + z * np.cos(tilt)
        x, z = x * np.cos(wobble) + z * np.sin(wobble), -x * np.sin(wobble) + z * np.cos(wobble)
        k = DIST / (DIST - z) if a > 0 else np.ones_like(z)
        px = np.stack([cx + x * k * scale, cy - y * k * scale], 1)
        shade = np.clip(1 - a * 0.65 * (1 - (z + 1) / 2), 0.35, 1.0)
        out.append((px, shade))
    return out


def strokes(paths, colors, amount, t, cx, cy, scale, width, alpha, chunk=120, wave=True):
    res = []
    for (px, shade), cols in zip(place(paths, amount, t, cx, cy, scale), colors):
        n = len(px)
        for i in range(0, n - 1, chunk):
            j = min(n, i + chunk + 1)
            c = np.asarray(cols[i:j]).mean(0) * float(shade[i:j].mean())
            if wave and amount > 0:
                pos = (i + j) / 2 / n
                d = (pos - (0.18 * t) % 1.0 + 0.5) % 1.0 - 0.5
                c = c * (0.75 + 0.6 * float(amount) * np.exp(-(d / 0.06) ** 2))
            res.append(Stroke(px[i:j], tuple(float(v) for v in np.clip(c, 0, 1)), width, alpha))
    return res
```

- [ ] **Step 3: Commit, push, run Tests workflow; expect PASS**

---

### Task 3: Calm piano + soft pads

**Files:**
- Modify: `bot/sound.py` (style "piano", the new default)
- Test: `tests/test_render_sound.py`

**Interfaces:**
- Consumes: `Song`, `_place`, `_hz`, `_fft_conv`, `_reverb_kernel` (existing).
- Produces: `Song(music).style == "piano"` by default; `sound._piano(song, n, sr)` returns the bed (pads + melody + bass); `mix` uses it when style is piano; event notes become soft piano notes.

- [ ] **Step 1: Write the failing tests** (append)

```python
def test_piano_is_the_default_and_never_silent():
    music = {"sections": [(0, 4, 0, 0.0), (4, 8, 1, 0.5), (8, 10, 2, 1.0)], "seed": 5}
    assert sound.Song(music).style == "piano"
    out = sound.mix([Event(9.0, "burst", 0, 0.5, 1.0)], 10.0, music=music)
    rms = [np.sqrt((out[int(s * sound.SR):int((s + 1) * sound.SR)] ** 2).mean()) for s in range(1, 10)]
    assert min(rms) > 0.005 and np.abs(out).max() <= 1.0


def test_piano_without_song_plan_is_silent():
    out = sound.mix([], 2.0, music={"style": "piano"})
    assert np.abs(out).max() == 0
```

- [ ] **Step 2: Implement** in bot/sound.py

- Song: `self.style = music.get("style", "piano")`; for style "piano": `self.key = PIANO_KEYS[seed % 4]` with `PIANO_KEYS = [0, 2, 5, 7]` (G, A, C, D major, from G3) and `self.prog_id = 1` (I V vi IV); `chord_at` uses bars of `PIANO_BAR = 4.0` s like the organ style (treat `style in ("organ", "piano")` the same in `chord_at`).
- New functions:

```python
PIANO_BAR = 4.0
PIANO_KEYS = [0, 2, 5, 7]
PENTA = (0, 2, 4, 7, 9)          # major pentatonic: every note sounds calm


def _piano_tone(hz, sr=SR, length=3.0, vel=1.0):
    t = np.arange(int(sr * length)) / sr
    wav = np.zeros_like(t)
    for m, w in ((1, 1.0), (2, 0.45), (3, 0.18), (4, 0.1), (5, 0.05)):
        f = hz * m * (1 + 0.0004 * m * m)                 # slight piano stretch
        wav += w * np.sin(2 * np.pi * f * t) * np.exp(-t * (0.9 + 0.7 * m))
    return wav * np.minimum(t / 0.006, 1) * vel


def _piano(song, n, sr=SR):
    out = np.zeros(n)
    if not song.sections:
        return out
    rng = np.random.default_rng(int(song.seed))
    end = n / sr
    bar = 0
    deg = 2
    while bar * PIANO_BAR < end:
        t0 = bar * PIANO_BAR
        last = t0 >= song.ending()
        root, shape = song.chord(0, last=True) if last else song.chord(bar)
        lvl = song.level_at(t0 + 0.01)
        # pad: soft sines, slow swell
        a, b = int(t0 * sr), min(n, int((t0 + PIANO_BAR + 1.0) * sr))
        tt = np.arange(b - a) / sr
        pad = sum(np.sin(2 * np.pi * _hz(root + s - 12) * (1 + d) * tt)
                  for s in shape for d in (-0.002, 0.002))
        env = np.minimum(tt / 1.2, 1) * np.clip((b - a - np.arange(b - a)) / sr, 0, 1)
        out[a:b] += pad * env * (0.010 + 0.016 * lvl)
        # left hand: low root at the bar start
        _place(out, a, _piano_tone(_hz(root - 12), sr, 3.5, 0.10 + 0.08 * lvl))
        # right hand: a calm pentatonic line, more notes as the video builds
        step = 1.0 if lvl < 0.3 else (0.5 if lvl < 0.8 else 0.5)
        k = 0.0
        while k < PIANO_BAR - 1e-6 and t0 + k < end:
            if t0 + k >= 0.4 and rng.random() < 0.55 + 0.4 * lvl:
                deg = int(np.clip(deg + rng.choice([-2, -1, 1, 2]), 0, 9))
                semis = song.key + PENTA[deg % 5] + 12 * (deg // 5) + 12
                _place(out, int((t0 + k) * sr), _piano_tone(_hz(semis), sr, 2.5, 0.07 + 0.09 * lvl))
            k += step
        bar += 1
    return out
```

  (Song gets `self.seed = seed`.)
- In `mix`: piano notes for events use `_piano_tone(_hz(semis), sr, 2.0, 0.6)` instead of `_note_wave(...) * 0.55` when style is piano, scaled by 0.35; and when style is piano: `mono = _piano(song, n, sr)`, then `events = []` (no risers/drops/booms), like the organ branch. The final chord at `song.ending()` is handled inside `_piano` (bars at/after the ending use the home chord); also add one rolled home chord at `song.ending()`: for i, s in enumerate(shape + (12,)): `_place(out, int((song.ending() + 0.08 * i) * sr), _piano_tone(_hz(root + s), sr, 4.0, 0.16))`.

- [ ] **Step 3: Commit, push, run Tests workflow; expect PASS (old organ tests still pass: organ stays available as style "organ")**

---

### Task 4: Gear Bloom (hook → simple → complex → alive)

**Files:**
- Create: `bot/sim/concepts/gear_bloom.py`
- Modify: `bot/sim/concepts/__init__.py` (add to ALL), `bot/texts.py` (TITLES, DESCRIPTIONS, CONCEPT_TAGS, CONCEPT_HASHTAGS), `bot/youtube.py` (PLAYLISTS: "Satisfying Patterns"), `.github/workflows/make-test-video.yml` (option)
- Test: `tests/test_new_patterns.py`

**Interfaces:**
- Consumes: `alive.strokes`, `spirograph.Layer` (pen(theta), total), `theme.gradient`, `theme.wall`.
- Produces: concept NAME "gear_bloom", FAMILY "gears", FINGERPRINT ["ring", "gears", "pens"], `final_count(recipe) = ring`, music `{"sections": ..., "seed": ..., "style": "piano"}`.

- [ ] **Step 1: Write the failing tests** (append)

```python
def test_gear_bloom_hook_build_and_finale():
    from bot.sim.concepts import gear_bloom
    r = recipe_for("gear_bloom", duration=40)
    sc = gear_bloom.build(r, W, H, FPS)
    pts = lambda spec: sum(len(s.points) for s in spec.strokes)
    hook, fade, start, built = (sc.frame(int(x * FPS)) for x in (1.0, 3.4, 4.6, 29.5))
    assert pts(hook) > 0.8 * pts(built)                 # the hook shows the finished drawing
    assert pts(start) < 0.1 * pts(built)                # the build starts simple
    assert max(max(s.color) for s in fade.strokes) < max(max(s.color) for s in hook.strokes)
    for x in (1.0, 20.0, 33.0, 39.0):
        assert len(sc.frame(int(x * FPS)).strokes) <= 600
    assert sum(e.kind == "burst" for e in sc.events) == 1
    assert sc.music["style"] == "piano"
```

- [ ] **Step 2: Implement** bot/sim/concepts/gear_bloom.py

```python
"""gear_bloom: a gear rolls inside a ring and a pen on it draws. It starts with one slow petal,
speeds up until hundreds of petals fill the ring, a second gear lays a new lace on top, and the
finished bloom lifts into 3D, turns and breathes. The hook (first 3 s) shows that finale.
Real rule: when the tooth counts share no factor, the pen draws one petal per ring tooth and
closes exactly."""

import math

import numpy as np

from .. import alive, theme
from ..scene import Event, FrameSpec, Scene, Stroke, Wall
from .spirograph import Layer, random_params as _spiro_params

NAME = "gear_bloom"
FAMILY = "gears"
FINGERPRINT = ["ring", "gears", "pens"]


def random_params(rng):
    p = _spiro_params(rng)
    p["answer"] = "Two gears. Every petal lands exactly."
    return p


def final_count(recipe):
    return int(recipe["ring"])


def _grow(u, k=4.0):                       # 0..1 -> 0..1, very slow start, fast finish
    u = min(1.0, max(0.0, u))
    return (math.exp(k * u) - 1) / (math.exp(k) - 1)


def build(recipe, w, h, fps):
    D = float(recipe.get("duration_s", 40))
    ring, gears, pens = int(recipe["ring"]), list(recipe["gears"]), list(recipe["pens"])
    u = w / 1080
    t_hook, t_fade, t_alive, t_end = 0.075 * D, 0.1 * D, 0.75 * D, 0.925 * D
    t_split = t_fade + 0.55 * (t_alive - t_fade)           # second gear starts
    layers = [Layer(ring, g, p, 0, 1) for g, p in zip(gears, pens)]
    curves, cols = [], []
    for j, L in enumerate(layers):
        n = int(min(24000, max(4000, L.r * 140)))
        th = np.linspace(0, L.total, n)
        curves.append(L.pen(th))
        f = th / L.total
        cols.append(theme.gradient(0.35 + 0.65 * (f if j == 0 else 1 - f)))
    ext = max(np.abs(c).max() for c in curves)
    cx, cy = w / 2, h * 0.45
    scale = min(w * 0.44, h * 0.30)                       # the ring (radius 1) always fits
    width = 2.2 * u
    ring_pts = np.stack([np.cos(np.linspace(0, 2 * np.pi, 181)), np.sin(np.linspace(0, 2 * np.pi, 181))], 1)

    def drawn(t):
        """how much of each layer is drawn at time t (0..1)."""
        a = _grow((t - t_fade) / (t_split - t_fade))
        b = _grow((t - t_split) / (t_alive - t_split), 3.0)
        return [a, b]

    def part(j, frac):
        m = max(2, int(len(curves[j]) * frac))
        return curves[j][:m], cols[j][:m]

    # ---- sound: a soft note per new petal (rate limited); one burst at the finale ----
    events = []
    for j in range(2):
        t0 = t_fade if j == 0 else t_split
        t1 = t_split if j == 0 else t_alive
        k = 4.0 if j == 0 else 3.0
        for p in range(ring):
            frac = (p + 1) / ring
            uu = math.log(1 + frac * (math.exp(k) - 1)) / k
            tt = t0 + uu * (t1 - t0)
            if tt < D:
                events.append(Event(tt, "note", (p % 9) / 8, 0.5 + 0.3 * math.cos(2 * math.pi * p / ring), 0.6))
    events.sort()
    thin, last = [], -1.0
    for e in events:
        if e.t - last >= 0.18:
            thin.append(e)
            last = e.t
    events = thin + [Event(t_alive, "burst", 0.0, 0.5, 1.0)]
    events.sort()
    mid = (t_fade + t_split) / 2
    sections = [(0.0, t_fade, 0, 0.5), (t_fade, mid, 1, 0.0), (mid, t_split, 2, 0.35),
                (t_split, t_alive, 3, 0.7), (t_alive, t_end, 4, 1.0), (t_end, D, 5, 1.0)]

    def frame(i):
        t = i / fps
        spec = FrameSpec()
        spec.trail_dim = 0.0
        if t < t_fade:                                       # hook: the finished bloom, alive
            fade = 1.0 if t < t_hook else max(0.0, 1 - (t - t_hook) / (t_fade - t_hook))
            dim = [c * fade for c in cols]
            spec.strokes = alive.strokes(curves, dim, 1.0, t + 6.0, cx, cy, scale, width, 0.9)
            spec.question, spec.counter = "Watch how this forms…", f"{ring} petals"
            return spec
        if t < t_alive:                                      # build: simple -> complex
            fr = drawn(t)
            paths, pc = [], []
            for j in range(2):
                if fr[j] > 0:
                    p_, c_ = part(j, fr[j])
                    paths.append(p_)
                    pc.append(c_)
            spec.strokes = alive.strokes(paths, pc, 0.0, t, cx, cy, scale, width, 0.9, wave=False)
            spec.walls = [Wall(np.stack([cx + ring_pts[:, 0] * scale, cy - ring_pts[:, 1] * scale], 1),
                               theme.wall(), 2 * u, 0.35, closed=True)]
            j = 0 if t < t_split else 1
            L = layers[j]
            th = fr[j] * L.total
            c = L.centre(th)
            gear = c + L.r / L.R * ring_pts
            pen = L.pen(th)
            spec.strokes.append(Stroke(np.stack([cx + gear[:, 0] * scale, cy - gear[:, 1] * scale], 1),
                                       theme.wall(), 1.6 * u, 0.45))
            spec.balls = np.array([[cx + pen[0] * scale, cy - pen[1] * scale]])
            spec.ball_colors = theme.gradient([1.0])
            spec.ball_radius = 6 * u
            petals = int(fr[j] * ring)
            spec.question = ("One gear, one pen…" if j == 0 and petals < 3 else
                             "Petal after petal…" if j == 0 else "Now a second gear…")
            spec.counter = f"{petals} petals" if j == 0 else f"{ring} + {petals} petals"
            return spec
        amount = min(1.0, (t - t_alive) / 2.0)                # finale: lift into 3D smoothly
        amount = amount * amount * (3 - 2 * amount)
        spec.strokes = alive.strokes(curves, cols, amount, t - t_alive, cx, cy, scale, width, 0.9)
        if t < t_end:
            spec.question, spec.counter = "Every petal lands exactly.", f"{2 * ring} petals"
        else:
            spec.question, spec.counter = recipe["answer"], "it always closes"
        return spec

    return Scene(D, fps, frame, events, {"sections": sections, "seed": int(recipe.get("seed", 1)),
                                         "style": "piano"})
```

Notes for the implementer: Layer(R, r, pen, t0, t1).pen(theta) returns unit coords (divided by R); `centre(theta)` likewise; the ring is radius 1, so px = cx + x*scale.

- texts.py:
  - TITLES["gear_bloom"] = ["Two Gears Draw {final} Petals 😳", "Wait For The Last Petal…", "Watch This Flower Draw Itself", "{final} Petals And Not One Mistake"]
  - DESCRIPTIONS["gear_bloom"] = "Two gears roll inside a ring while a pen draws. It starts with one slow petal, then hundreds bloom, and the finished flower comes alive. Because the tooth counts share no common factor, every petal lands exactly and the curve always closes. Headphones on, relax and watch."
  - CONCEPT_TAGS["gear_bloom"] = ["satisfying", "oddly satisfying", "relaxing", "spirograph", "gears", "satisfying patterns", "calm", "asmr visuals"]
  - CONCEPT_HASHTAGS["gear_bloom"] = "#shorts #satisfying #relaxing #oddlysatisfying #spirograph"
- youtube.py PLAYLISTS["gear_bloom"] = "Satisfying Patterns"
- workflow options: add `gear_bloom`.

- [ ] **Step 3: Commit, push, run Tests workflow; expect PASS**

---

### Task 5: Test video for the owner

- [ ] Run "Make test video" with concept `gear_bloom`.
- [ ] Download only the preview sheet; check: hook shows a full bloom, fade, simple start, growth, 3D finale; pattern centred at ~45 % height; lines bright and crisp; text fits.
- [ ] Fix anything off and re-render.
- [ ] Send the owner the Drive link (UPLOAD_ENABLED stays false).
