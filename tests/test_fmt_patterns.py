"""Every pattern runs on the shared satisfying format (bot/sim/fmt.py) and keeps its promise:
a question while the build starts (never the finished picture), a build from simple to complex that ends EXACTLY on the
finished drawing (so the 3D finale starts without a jump), words for every phase, calm notes."""

import numpy as np
import pytest

from bot.sim import concepts, fmt, theme

W, H, FPS = 270, 480, 30
NAMES = sorted(n for n, m in concepts.ALL.items() if getattr(m, "FORMAT", "build") not in ("event", "script"))


def recipe_for(name, seed=7, duration=40):
    r = {"concept": name, "seed": seed, "duration_s": duration}
    r.update(concepts.get(name).random_params(np.random.default_rng(seed)))
    return r


def parts(name, seed=7, monkeypatch=None):
    """Build the pattern and catch what it hands to fmt.scene."""
    got = {}
    real = fmt.scene

    def spy(recipe, w, h, fps, look, build, words, notes=()):
        got.update(look=look, build=build, words=words, notes=list(notes))
        got["scene"] = real(recipe, w, h, fps, look, build, words, notes)
        return got["scene"]
    monkeypatch.setattr(fmt, "scene", spy)
    theme.use("glacier")
    concepts.get(name).build(recipe_for(name, seed), W, H, FPS)
    assert "look" in got, f"{name} does not use the shared format"
    return got


def amount(spec, look):
    n = sum(len(s.points) for s in spec.strokes) + len(spec.points)
    return n + (len(spec.balls) if look.dot_radius else 0)


@pytest.mark.parametrize("name", NAMES)
def test_build_ends_exactly_on_the_finished_drawing(name, monkeypatch):
    for seed in (7, 3):
        g = parts(name, seed, monkeypatch)
        lay = fmt.Layout(W, H)
        end, flat = g["build"](1.0, lay), fmt.flat(g["look"], lay)
        assert len(end.strokes) == len(flat.strokes), name
        for a, b in zip(end.strokes, flat.strokes):
            assert np.allclose(a.points, b.points, atol=0.01) and np.allclose(a.color, b.color, atol=1e-6)
            assert a.width == b.width and a.alpha == b.alpha
        assert np.allclose(end.points, flat.points) and np.allclose(end.point_colors, flat.point_colors)
        assert end.point_alpha == flat.point_alpha or not len(flat.points)
        if g["look"].dot_radius:
            assert np.allclose(end.balls, flat.balls) and end.ball_radius == flat.ball_radius


@pytest.mark.parametrize("name", NAMES)
def test_build_starts_simple_and_grows(name, monkeypatch):
    g = parts(name, 7, monkeypatch)
    lay, look = fmt.Layout(W, H), g["look"]
    sizes = [amount(g["build"](u, lay), look) for u in (0.01, 0.5, 1.0)]
    assert sizes[0] < 0.25 * sizes[2] and sizes[2] > 0, (name, sizes)
    assert amount(fmt.flat(look, lay), look) > 300, name                  # complex, not 15 petals


@pytest.mark.parametrize("name", NAMES)
def test_drawing_fits_the_screen(name, monkeypatch):
    g = parts(name, 7, monkeypatch)
    look = g["look"]
    pts = [np.asarray(p)[:, :2] for p in look.paths] + ([np.asarray(look.dots)[:, :2]] if len(look.dots) else [])
    allp = np.concatenate(pts)
    assert np.isfinite(allp).all()
    assert np.abs(allp[:, 0]).max() <= 1.02 and np.abs(allp[:, 1]).max() <= 1.12, name
    for P, C in zip(look.paths, look.colors):
        assert len(P) == len(C) and np.asarray(C).max() <= 1.0


@pytest.mark.parametrize("name", NAMES)
def test_words_and_notes(name, monkeypatch):
    g = parts(name, 7, monkeypatch)
    wd = g["words"]
    assert fmt.HOOKS[name] and wd.hook_counter and wd.finale and wd.finale_counter and wd.answer and wd.end_counter
    notes = g["notes"]
    assert len(notes) >= 10
    for u, p, x, s in notes:
        assert -1e-9 <= u <= 1 + 1e-9 and 0 <= p <= 1 and 0 <= x <= 1 and 0 < s <= 1
    lay = fmt.Layout(W, H)
    for u in (0.0, 0.3, 0.7, 1.0):
        spec = g["build"](u, lay)
        assert spec.question and spec.counter, (name, u)


@pytest.mark.parametrize("name", NAMES)
def test_question_first_then_build_never_the_finished_picture(name, monkeypatch):
    g = parts(name, 7, monkeypatch)
    sc, look = g["scene"], g["look"]
    full = amount(fmt.flat(look, fmt.Layout(W, H)), look)
    hook = sc.frame(int(1.0 * FPS))
    assert hook.question == fmt.HOOKS[name] and amount(hook, look) < 0.25 * full
    final = sc.frame(int((fmt.Timeline(40).alive + 2) * FPS))
    assert amount(final, look) >= 0.9 * full


@pytest.mark.parametrize("name", NAMES)
def test_real_finale_frame_is_bright_and_not_washed_out(name, monkeypatch):
    from bot import render
    w, h = 720, 1280
    got = {}
    real = fmt.scene

    def spy(recipe, w_, h_, fps, look, build, words, notes=()):
        got["sc"] = real(recipe, w_, h_, fps, look, build, words, notes)
        return got["sc"]
    monkeypatch.setattr(fmt, "scene", spy)
    concepts.get(name).build(recipe_for(name), w, h, 30)
    img = render.Painter(w, h, 30).draw(got["sc"].frame(int((fmt.Timeline(40).alive + 1) * 30)))
    cx, cy, rad = w // 2, int(h * 0.45), int(min(w * 0.44, h * 0.30))
    box = img[cy - rad:cy + rad, cx - rad:cx + rad].max(axis=2).astype(int)
    lit = box[box > 60]                  # (neon keeps its colour, so cores are less white than ice)
    assert len(lit) > 2000, name
    assert (lit >= 250).mean() < 0.08 and np.percentile(lit, 90) > 125, \
        (name, round((lit >= 250).mean(), 3), int(np.percentile(lit, 90)))


def test_chaos_game_middle_of_the_build_is_clearly_visible(monkeypatch):
    """1,000 - 10,000 dots must not be a near-black screen (seen in the 7 Dec test video)."""
    from bot import render
    w, h = 720, 1280
    got = {}
    real = fmt.scene

    def spy(recipe, w_, h_, fps, look, build, words, notes=()):
        got.update(build=build, sc=real(recipe, w_, h_, fps, look, build, words, notes))
        return got["sc"]
    monkeypatch.setattr(fmt, "scene", spy)
    concepts.get("chaos_game").build(recipe_for("chaos_game"), w, h, 30)
    lay = fmt.Layout(w, h)
    for u in (0.4, 0.5, 0.6, 0.7):
        spec = got["build"](u, lay)
        dots = len(spec.points)
        img = render.Painter(w, h, 30).draw(spec)
        cx, cy, rad = w // 2, int(h * 0.45), int(min(w * 0.44, h * 0.30))
        box = img[cy - rad:cy + rad, cx - rad:cx + rad].max(axis=2)
        lit = int((box > 110).sum())                         # clearly bright pixels
        assert lit >= 0.5 * min(dots, 40_000), (u, spec.counter, lit)
