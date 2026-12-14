# Orbisonic Bot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A GitHub Actions bot that renders one ~40 s physics-simulation Short a day (neon walls, rainbow trails that stay, doubling ball counter, a note per bounce) and uploads it to the Orbisonic channel.

**Architecture:** Each *concept* (`bot/sim/concepts/*.py`) turns a recipe into a `Scene` (duration, `frame(i) -> FrameSpec`, sound `events`). One shared renderer draws any FrameSpec (trail accumulator + glow + text) and pipes frames to ffmpeg; one shared sound maker turns events into a WAV. Upload, schedule, quota, Drive and cleanup are trimmed copies of the sister channel modules.

**Tech Stack:** Python 3.12, numpy, opencv-python-headless, Pillow, ffmpeg (apt), google-api-python-client, pytest. GitHub Actions on `ubuntu-latest`.

**Spec:** `docs/superpowers/specs/2026-12-03-orbisonic-bot-design.md`

## Global Constraints

- Repo `this repo`, private; never touch `the sister channel's bot (separate repo)`.
- Nothing runs or is stored on the owner's laptop; heavy runs and renders happen in Actions.
- Video 1080×1920, 30 fps, ~40 s, H.264 yuv420p + AAC 48 kHz, loudness ≈ −14 LUFS.
- Uploads only when repo variable `UPLOAD_ENABLED` is `true` (off until the owner approves test videos).
- YouTube quota is shared with the sister channel through Drive "the sister channel/quota-log.json": Orbisonic only appends unit entries, never changes `bot_videos` / `owner_videos`, and never creates that folder.
- Category 28 (Science & Technology), `containsSyntheticMedia: false`, titles ≤ 100 chars incl. `#shorts`.
- No text copied from other channels; Orbisonic's own title patterns.
- Commits as `the bot account` with the GitHub noreply email.

## Review Focus

- Very large ball counts (8,192+) must not slow a frame past ~0.3 s or blow memory → renderer draws segments in one batch and the trail canvas is a fixed-size accumulator (test: frame time with 8,192 balls on a small canvas).
- Thousands of bounces in the same frame must not clip the audio → sound mixer groups per frame and limits (test: peak ≤ 1.0, no NaN, with 8,192 simultaneous events).
- Missing secrets (Drive/YouTube not set up yet) must not fail a test render → video still saved as a run artifact with a clear note (test: `make_video` with `upload=False` and no Drive env).
- "the sister channel" Drive folder or quota log missing/unreadable → no upload, clear message, recipe stays queued (test: quota guard with no log).
- Rays exactly along the oval's long axis (angle 0 / π) must still meet at the other focus at the same time (test in geometry).

---

### Task 1: Repo skeleton + CI
**Files:** `.gitignore`, `.gitattributes`, `requirements.txt`, `README.md`, `AGENTS.md`, `bot/__init__.py`, `tests/__init__.py`, `.github/workflows/tests.yml`, `.github/actions/setup-bot/action.yml`
- [ ] Pin requirements; CI runs `pytest -q` on push/PR. Commit.

### Task 2: Geometry (exact reflection in an ellipse)
**Files:** `bot/sim/geometry.py`, `tests/test_geometry.py`
**Produces:** `Ellipse(a, b)` with `.c`, `.foci()`, `.hit(origin, dirs) -> (points, t)`, `.reflect(dirs, points) -> dirs`, `.polyline(n) -> (n,2)`; `fan(n, offset) -> (n,2)` unit vectors.
- [ ] Tests: every ray from the top focus reflects through the bottom focus; total path = 2a for all rays incl. axis rays; polyline points satisfy the ellipse equation. Implement. Commit.

### Task 3: Scene interface + `oval_meet` concept
**Files:** `bot/sim/scene.py`, `bot/sim/concepts/__init__.py`, `bot/sim/concepts/oval_meet.py`, `tests/test_oval_meet.py`
**Produces:** `FrameSpec` dataclass (segments `(N,4)` px, seg_colors `(N,3)` float 0–1, balls `(M,2)`, ball_colors, walls `[Wall(points, color, alpha)]`, question, counter, flash, trail_dim); `Event(t, x, y, kind, strength)`; `Scene(duration, fps, frame(i), events)`; `concepts.build(recipe, w, h, fps) -> Scene`; each concept module has `NAME`, `random_params(rng)`, `build(...)`.
- [ ] Tests: rounds double the count; all balls of a round reach the far focus in the same frame; events are sorted and one wall event per ball per round; frame(0) and last frame valid. Implement. Commit.

### Task 4: Renderer
**Files:** `bot/render.py`, `tests/test_render.py`
**Produces:** `render_video(scene, wav_path, out_mp4, w, h)`; `Painter(w, h).draw(spec) -> uint8 HxWx3`.
- [ ] Tests: Painter output shape/dtype; trails persist across frames; 8,192-ball frame under 0.3 s at 270×480. Implement (float trail accumulator + tone map, ¼-res blur glow, cached Pillow text). Commit.

### Task 5: Sound
**Files:** `bot/sound.py`, `tests/test_sound.py`
**Produces:** `make_wav(events, duration, path, sr=48000)`.
- [ ] Tests: correct length, stereo, peak ≤ 1, no NaN with 8,192 simultaneous events; silence when no events. Implement. Commit.

### Task 6: `breaking_walls` and `arc_spiral` concepts
**Files:** `bot/sim/concepts/breaking_walls.py`, `bot/sim/concepts/arc_spiral.py`, tests.
- [ ] Tests per concept: valid frames, sorted events, counts grow, confocal rooms keep the meeting exact. Implement. Commit.

### Task 7: Recipes + texts
**Files:** `bot/recipes.py`, `bot/texts.py`, `recipes/queue/.gitkeep`, `recipes/done/.gitkeep`, tests.
**Produces:** `recipes.new(rng, recent_concepts) -> dict`, `recipes.top_up(target=7)`, `recipes.pick() -> path|None`, `recipes.done(path, video_id)`; `texts.package(recipe) -> {title, description, tags}`.
- [ ] Tests: never the same concept 3× in a row; titles ≤ 100 with #shorts; description has no other channel's name. Commit.

### Task 8: Upload side (copied + trimmed)
**Files:** `bot/drive.py`, `bot/quota.py`, `bot/youtube.py`, `bot/schedule.py`, `bot/uploadlog.py`, `bot/cleanup.py`, tests for quota + schedule.
- [ ] Quota guard reads/appends the shared CB log; schedule = one slot 18:30 IST, day-ahead. Commit.

### Task 9: make_video + daily + workflows
**Files:** `bot/make_video.py`, `bot/daily.py`, `.github/workflows/daily-short.yml`, `.github/workflows/make-test-video.yml`.
- [ ] Test-video workflow renders a chosen concept, uploads the MP4 as a run artifact (and to Drive if secrets exist), never to YouTube. Daily Short does nothing unless `UPLOAD_ENABLED == 'true'`. Commit, push, run the test workflow for each concept, inspect frames.

### Task 10: Owner setup guide
**Files:** `SETUP.md`
- [ ] Click-by-click: add secrets, make the two Google tokens, approve test videos, flip `UPLOAD_ENABLED`. Commit.
