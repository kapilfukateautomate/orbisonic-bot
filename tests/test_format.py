"""The shared satisfying format (bot/sim/fmt.py), tested with a tiny practice pattern: a circle
that draws itself, with a ring helper and a pen dot, plus a cloud of dots."""

import numpy as np
import pytest

from bot.sim import fmt
from bot.sim.scene import FrameSpec, Stroke, Wall

W, H, FPS, D = 270, 480, 30, 32.0


def _practice_build(u, lay):
    s = np.linspace(0, 2 * np.pi, 600)
    circle = np.stack([0.8 * np.cos(s), 0.8 * np.sin(s)], 1)
    spec = FrameSpec()
    m = max(2, int(600 * u))
    spec.strokes = [Stroke(lay.px(circle[:m]), (0.8, 0.8, 0.8), 2.0, 0.9)]
    return spec


def _practice(with_dots=False):
    s = np.linspace(0, 2 * np.pi, 600)
    circle = np.stack([0.8 * np.cos(s), 0.8 * np.sin(s)], 1)
    cols = np.ones((600, 3)) * 0.8
    dots = np.random.default_rng(1).uniform(-0.5, 0.5, (300, 2)) if with_dots else np.zeros((0, 2))
    look = fmt.Look(paths=[circle], colors=[cols], dots=dots, dot_colors=np.ones((len(dots), 3)) * 0.7)
    calls = []

    def build(u, lay):
        calls.append(u)
        spec = FrameSpec()
        m = max(2, int(600 * u))
        spec.strokes = [Stroke(lay.px(circle[:m]), (0.8, 0.8, 0.8), 2.0, 0.9)]
        spec.walls = [Wall(lay.px(circle * 1.2), (0.7, 0.9, 1.0), 2.0, 0.35, closed=True)]
        spec.balls = lay.px(circle[m - 1:m])
        spec.ball_colors = np.array([[1.0, 1.0, 1.0]])
        spec.question, spec.counter = "Building…", f"{m} points"
        return spec

    words = fmt.Words(hook_counter="600 points", finale="It closes.", finale_counter="600 points",
                      answer="One rule.", end_counter="always")
    notes = [(k / 50, (k % 9) / 8, 0.5, 0.6) for k in range(51)]
    sc = fmt.scene({"duration_s": D, "seed": 3}, W, H, FPS, look, build, words, notes)
    return sc, calls


def _f(sc, t):
    return sc.frame(int(round(t * FPS)))


TL = fmt.Timeline(D)


def test_timeline_and_layout():
    tl, lay = fmt.Timeline(32), fmt.Layout(1440, 2560)
    assert (tl.alive, tl.end) == (26.0, 29.5)
    assert abs(tl.rush - 0.62 * 26) < 1e-9 and abs(tl.complete - 0.92 * 26) < 1e-9
    assert tl.build_t(0) == 0.0 and abs(tl.build_t(1) - tl.complete) < 1e-9
    assert abs(tl.build_u(tl.rush) - fmt.U_AT_RUSH) < 1e-9 and tl.build_u(tl.alive - 0.1) == 1.0
    for u in (0.1, 0.3, 0.45, 0.6, 0.9):
        assert abs(tl.build_u(tl.build_t(u)) - u) < 1e-9
    slow = tl.build_u(5.0) - tl.build_u(4.0)
    fast = tl.build_u(tl.rush + 2.0) - tl.build_u(tl.rush + 1.0)
    assert fast > 1.8 * slow                                   # the rush: about twice as fast
    assert lay.cy == 0.45 * 2560 and lay.scale <= 0.44 * 1440
    assert np.allclose(lay.px([[0, 1]]), [[720, 0.45 * 2560 - lay.scale]])


def test_opens_on_a_question_while_the_build_starts_never_the_finished_picture():
    sc, calls = _practice()
    hook = _f(sc, 1.0)
    assert calls and calls[-1] < 0.05                         # the build is already running
    assert sum(len(s.points) for s in hook.strokes) < 0.1 * 600
    assert hook.question == fmt.DEFAULT_HOOK and hook.counter.endswith("points")
    assert _f(sc, 3.0).question == "Building…"               # then the build's own words


def test_build_runs_from_simple_to_complete_with_a_rush():
    sc, calls = _practice()
    _f(sc, 0.0)
    assert calls[-1] == 0.0
    _f(sc, TL.rush)
    assert abs(calls[-1] - fmt.U_AT_RUSH) < 0.01
    _f(sc, TL.complete + 0.1)
    assert calls[-1] == 1.0


def test_completion_flash_then_finale_starts_flat_exactly_where_the_build_ended():
    sc, _ = _practice()
    flash = _f(sc, TL.complete + 0.1)
    assert len(flash.bursts) == 1 and not _f(sc, TL.complete + 1.5).bursts
    built, start = _f(sc, TL.alive - 0.03), _f(sc, TL.alive)
    a = np.concatenate([s.points for s in built.strokes])
    b = np.concatenate([s.points for s in start.strokes])
    assert np.abs(a.min(0) - b.min(0)).max() < 1.0 and np.abs(a.max(0) - b.max(0)).max() < 1.0
    later = np.concatenate([s.points for s in _f(sc, TL.alive + 2.0).strokes])
    assert np.abs(later.min(0) - b.min(0)).max() < 1.0 and np.abs(later.max(0) - b.max(0)).max() < 1.0


def test_no_3d_turn_at_the_end_the_drawing_stays_flat_and_still():
    sc, _ = _practice()                                          # owner, 11 Dec 2026
    first = np.concatenate([s.points for s in _f(sc, TL.alive).strokes])
    for t in (TL.alive + 1.0, TL.alive + 3.0, TL.end + 1.0):
        later = np.concatenate([s.points for s in _f(sc, t).strokes])
        assert np.allclose(later, first, atol=1e-6)


def test_helpers_fade_out_at_the_finale_then_are_gone():
    sc, _ = _practice()
    before, during, after = _f(sc, TL.alive - 0.1), _f(sc, TL.alive + 0.6), _f(sc, TL.alive + 1.5)
    assert before.walls and during.walls and not after.walls
    assert 0 < during.walls[0].alpha < before.walls[0].alpha
    assert len(during.balls) == 1 and np.asarray(during.ball_colors).max() < 1.0
    assert not len(after.balls)


def test_texts_follow_the_phases_and_the_end_loops_to_an_empty_frame():
    sc, _ = _practice()
    assert (_f(sc, TL.alive + 2).question, _f(sc, TL.alive + 2).counter) == ("It closes.", "600 points")
    assert (_f(sc, D - 1.5).question, _f(sc, D - 1.5).counter) == ("One rule.", "always")
    last = sc.frame(sc.n_frames - 1)
    assert last.question == "" and max(max(s.color) for s in last.strokes) < 0.1


def test_every_frame_is_clean_and_glow_capped():
    sc, _ = _practice()
    for t in (1.0, 2.5, 10.0, 20.0, 25.9, 26.5, 28.0, 31.9):
        spec = _f(sc, t)
        assert spec.trail_dim == 0.0 and spec.glow_cap == fmt.GLOW_CAP


def test_every_move_ticks_and_every_step_chimes_no_music():
    # owner, 12 Dec 2026: the daily videos get the series-2 sound (soft ticks + a chime per step,
    # no music)
    sc, _ = _practice()
    kinds = [e.kind for e in sc.events]
    assert "note" not in kinds and sc.music["pad"] is False
    ticks = [e for e in sc.events if e.kind == "tick"]
    assert len(ticks) >= 40
    assert all(b.t - a.t >= fmt.MIN_NOTE_GAP - 1e-9 for a, b in zip(ticks, ticks[1:]))
    assert all(0.0 <= e.t <= TL.complete + 1e-9 for e in ticks)
    chimes = [e for e in sc.events if e.kind == "chime"]
    assert len(chimes) == fmt.CHIME_STEPS - 1
    assert all(a.t < b.t and a.pitch < b.pitch for a, b in zip(chimes, chimes[1:]))
    assert chimes[-1].t < TL.complete
    assert [e.t for e in sc.events if e.kind == "rush"] == [TL.rush]
    assert [e.t for e in sc.events if e.kind == "burst"] == [TL.complete]
    assert sc.music["style"] == "neon" and sc.music["sections"][-1] == (29.5, 32.0, 5, 1.0)


def test_dot_patterns_work_too():
    sc, _ = _practice(with_dots=True)
    final = _f(sc, TL.alive + 3)
    assert len(final.points) == 300
    assert np.asarray(final.point_colors).max() <= 1.0


def test_camera_starts_zoomed_in_and_pulls_back_as_it_grows():
    sc, _ = _practice()                     # (a circle reaches full size at once and its ring
    # helper is full size too: the camera must keep all of it in view)
    lay = fmt.Layout(W, H)

    def reach(spec):
        return fmt._extent(spec, lay.cx, lay.cy)
    zs = [fmt.camera(lambda u, l: _practice_build(u, l), TL, lay)(t) for t in (0.5, 8.0, 14.0, 20.0)]
    assert all(a >= b for a, b in zip(zs, zs[1:]))
    full = reach(_f(sc, TL.complete + 0.1))
    for t in np.arange(0.0, TL.alive, 0.5):
        assert reach(_f(sc, t)) <= full * 1.02, t               # never runs off the frame
    assert reach(_f(sc, TL.complete)) == pytest.approx(full)     # 1.0 by completion


def test_camera_zooms_in_on_a_small_growing_seed():
    lay = fmt.Layout(W, H)

    def build(u, lay_):
        spec = FrameSpec()
        r = 0.05 + 0.95 * u                                   # a seed that grows outward
        spec.balls = lay_.px([[r, 0.0], [-r, 0.0]])
        spec.ball_colors = np.ones((2, 3))
        return spec
    zoom = fmt.camera(build, TL, lay)
    assert zoom(0.0) > 2.0 and zoom(TL.complete) == 1.0
    assert zoom(TL.rush) < zoom(2.0)
