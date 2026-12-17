import json
import random

import numpy as np
import pytest

from bot import recipes
from bot.sim import fmt, concepts, theme
from bot.sim.concepts import pendulum_wave, spirograph, times_table

W, H, FPS = 270, 480, 30


def recipe_for(name, seed=7, duration=40):
    r = {"concept": name, "seed": seed, "duration_s": duration}
    r.update(concepts.get(name).random_params(np.random.default_rng(seed)))
    return r


def test_every_concept_has_family_and_fingerprint():
    for mod in concepts.ALL.values():
        assert mod.FAMILY in FAMS
        assert mod.FINGERPRINT
    assert set(concepts.FAMILIES) == set(FAMS)


FAMS = ("pendulums", "gears", "numbers", "bouncing", "space", "growth", "waves",
        "races", "escapes", "fractals", "light")


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_pendulums_line_up_again(seed):
    r = recipe_for("pendulum_wave", seed)
    n, base = r["pendulums"], r["base_swings"]
    end, half, mid = (pendulum_wave.bobs(n, base, tau) for tau in (1.0, 0.5, 0.37))
    cross = end[:, 0] * end[0, 1] - end[:, 1] * end[0, 0]
    assert np.abs(cross).max() < 1e-9 and np.all(end[:, 1] > 0)          # all on one line again
    r_end = np.hypot(end[:, 0], end[:, 1])
    assert np.allclose(np.diff(r_end), pendulum_wave.SPREAD / (n - 1))
    r_half = np.hypot(half[:, 0], half[:, 1]) - np.hypot(end[:, 0], end[:, 1])
    assert np.allclose(r_half[(base + np.arange(n)) % 2 == 1], -2 * pendulum_wave.AMP)   # two rows at half time
    r_mid = np.hypot(mid[:, 0], mid[:, 1]) - r_end
    assert np.ptp(r_mid) > pendulum_wave.AMP                               # but not in between


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_spirograph_closes_exactly(seed):
    r = recipe_for("spirograph", seed)
    assert all(np.gcd(g, r["ring"]) == 1 for g in r["gears"])
    layer = spirograph.Layer(r["ring"], r["gears"][0], r["pens"][0], 0, 10)
    assert np.allclose(layer.pen(0.0), layer.pen(layer.total), atol=1e-9)
    assert not np.allclose(layer.pen(0.0), layer.pen(layer.total * 0.5), atol=1e-3)
    outer = spirograph.Outer(r["ring"], r["gears"][0], r["pens"][0])          # rolling outside
    assert np.allclose(outer.pen(0.0), outer.pen(outer.total), atol=1e-9)
    assert not np.allclose(outer.pen(0.0), outer.pen(outer.total * 0.5), atol=1e-3)


def test_spirograph_says_an_before_eight():
    assert spirograph.article(81) == "an" and spirograph.article(8) == "an" and spirograph.article(11) == "an"
    assert spirograph.article(18) == "an" and spirograph.article(800) == "an"
    assert spirograph.article(71) == "a" and spirograph.article(100) == "a" and spirograph.article(1) == "a"


def test_times_table_rests_on_whole_numbers():
    r = recipe_for("times_table")
    stops, arrive, step = times_table.stops_and_times(r)
    for s, ua in zip(stops, arrive):
        assert times_table.multiplier(ua + 0.001, stops, arrive, step) == s
    assert arrive[-1] < 1.0
    assert times_table.shape_name(2) == "a heart" and times_table.shape_name(5) == "4 petals"


def test_fingerprints_never_repeat_and_families_rotate(tmp_path, monkeypatch):
    monkeypatch.setattr(recipes, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(recipes, "DONE", str(tmp_path / "done"))
    made = recipes.top_up(40, random.Random(11))
    rs = [json.load(open(p)) for p in sorted(made)]
    prints = [recipes.fingerprint(r) for r in rs]
    assert len(set(prints)) == len(prints)
    fams = [concepts.ALL[r["concept"]].FAMILY for r in rs]
    assert all(a != b for a, b in zip(fams, fams[1:]))
    assert all(r["palette"] in theme.PALETTES for r in rs)


def test_theme_is_neon_on_deep_night_never_pure_black():
    for name in theme.PALETTES:
        theme.use(name)
        top = theme.gradient(1.0)
        assert max(top) >= 0.85                                   # a bright neon end
        cols = theme.gradient(np.linspace(0, 1, 20))
        assert (cols.max(1) - cols.min(1)).max() >= 0.5           # saturated somewhere: neon, not grey
        assert len(theme.counter()) == 3
    assert min(theme.BG_EDGE) > 0 and max(theme.BG_CENTRE) < 0.12  # dark, but never pure black
    theme.use("cyber")


# ---------------- step 2: every pattern follows its rule ----------------
from bot.sim.concepts import (billiards, chaos_game, double_pendulum, fourier_draw, planet_orbits,  # noqa: E402
                              sunflower, torus_knot)


def test_chaos_game_triangle_is_sierpinski():
    pts, _, _ = chaos_game.play("triangle", 20000, 3)
    p = pts[30:]
    # barycentric test: the middle triangle (the hole) stays empty
    a, b, c = (np.array([np.cos(np.pi / 2 + 2 * np.pi * k / 3), np.sin(np.pi / 2 + 2 * np.pi * k / 3)]) for k in range(3))
    mids = [(a + b) / 2, (b + c) / 2, (c + a) / 2]
    m = np.array(mids)
    v0, v1 = m[1] - m[0], m[2] - m[0]
    d = p - m[0]
    den = v0[0] * v1[1] - v1[0] * v0[1]
    s = (d[:, 0] * v1[1] - v1[0] * d[:, 1]) / den
    t = (v0[0] * d[:, 1] - d[:, 0] * v0[1]) / den
    inside_hole = (s > 0.02) & (t > 0.02) & (s + t < 0.98)
    assert inside_hole.sum() == 0


def test_fourier_with_all_circles_is_exact():
    z = fourier_draw.target("star")
    k, c = fourier_draw.series(z)
    s = np.arange(len(z)) / len(z)
    rebuilt = (c[None, :] * np.exp(2j * np.pi * k[None, :] * s[:, None])).sum(1)
    assert np.allclose(rebuilt, z, atol=1e-9)


def test_planets_earth_venus_meet_five_times_in_eight_years():
    syn = planet_orbits.synodic_years("Earth", "Venus")
    assert int(8 / syn) == 5 and abs(8 / syn - 5) < 0.01


def test_sunflower_labels_make_sense():
    assert sunflower.label(90.0) == "90\u00b0: 4 straight arms"
    assert sunflower.label(135.0) == "135\u00b0: 8 straight arms"
    assert sunflower.label(sunflower.GOLDEN).endswith("no gaps!")
    assert abs(sunflower.GOLDEN - 137.5077640500378) < 1e-9


def test_double_pendulum_keeps_its_energy():
    ang = double_pendulum.simulate(3, 120, 1e-6, 4.0, 30)
    # energy needs speeds: estimate from finite differences at the start and end
    def energy(f):
        t1, t2 = ang[f]
        w1, w2 = (ang[f + 1] - ang[f - 1]) * 30 / 2 / double_pendulum.SLOW
        ke = 0.5 * (2 * w1 ** 2 + w2 ** 2 + 2 * w1 * w2 * np.cos(t1 - t2))
        pe = -double_pendulum.G * (2 * np.cos(t1) + np.cos(t2))
        return ke + pe
    assert np.allclose(energy(1), energy(len(ang) - 2), rtol=0.02)


def test_billiards_circle_orderly_stadium_chaotic():
    top, _ = billiards.simulate("circle", 200, 0.05, 37, (0.12, -0.2), 30, 30)
    bot, _ = billiards.simulate("stadium", 200, 0.05, 37, (0.12, -0.2), 30, 30)
    assert np.all(np.hypot(top[..., 0], top[..., 1]) <= 1 + 1e-6)
    spread_top = np.ptp(top[-1], axis=0).max()
    spread_bot = np.ptp(bot[-1], axis=0).max()
    assert spread_bot > 0.8 and spread_bot > 3 * spread_top


def test_torus_knots_close_and_are_coprime():
    for knots in torus_knot.KNOT_SETS:
        for p, q in knots:
            assert np.gcd(p, q) == 1
            k = torus_knot.knot(p, q, 0.4)
            assert np.allclose(k[0], k[-1], atol=1e-9)


def test_recaman_matches_oeis_a005132():
    from bot.sim.concepts import recaman
    a, why = recaman.sequence(19)
    assert a == [0, 1, 3, 6, 2, 7, 13, 20, 12, 21, 11, 22, 10, 23, 9, 24, 8, 25, 43, 62]
    assert recaman.working(7, a, why) == "6 is taken \u2192 13 + 7 = 20"
    assert recaman.working(4, a, why) == "6 \u2212 4 = 2"


def test_active_patterns_have_seo_and_exist():
    from bot import texts
    for name in concepts.ACTIVE:
        assert name in concepts.ALL and name in texts.CONCEPT_TAGS and name in texts.CONCEPT_HASHTAGS


def test_gear_bloom_question_build_and_finale():
    from bot.sim.concepts import gear_bloom
    r = recipe_for("gear_bloom", duration=40)
    sc = gear_bloom.build(r, W, H, FPS)
    tl = fmt.Timeline(40)

    def pts(spec):
        return sum(len(s.points) for s in spec.strokes)
    hook, built = sc.frame(int(1.0 * FPS)), sc.frame(int((tl.complete + 0.5) * FPS))
    assert hook.question == fmt.HOOKS["gear_bloom"]
    assert pts(hook) < 0.1 * pts(built)                 # no finished picture at the start
    for x in (1.0, 20.0, 35.0, 39.0):
        assert len(sc.frame(int(x * FPS)).strokes) <= 600
    assert sum(e.kind == "burst" for e in sc.events) == 1
    assert sc.music["style"] == "neon"


def test_gear_bloom_real_frames_are_bright_and_detailed_never_washed_out():
    """Renders real frames at the real 1440x2560 size: hook, fully built, 3D finale, ending."""
    from bot import render
    from bot.sim.concepts import gear_bloom
    w, h = 1440, 2560
    r = recipe_for("gear_bloom", duration=40)
    sc = gear_bloom.build(r, w, h, 60)
    cx, cy, rad = w // 2, int(h * 0.45), int(min(w * 0.44, h * 0.30))
    report = []
    for x in (14.0, 32.5, 35.5, 38.5):
        img = render.Painter(w, h, 60).draw(sc.frame(int(x * 60)))
        box = img[cy - rad:cy + rad, cx - rad:cx + rad].max(axis=2).astype(int)
        lit = box[box > 60]                                        # the drawing, not the background
        report.append((x, round((lit >= 250).mean(), 3), int(np.percentile(lit, 90)), round(lit.std(), 1)))
    for x, clipped, p90, std in report:
        assert clipped < 0.05 and p90 > 170 and std > 20, report


def test_gear_bloom_ring_and_gear_fade_out_smoothly_at_the_finale():
    from bot.sim.concepts import gear_bloom
    r = recipe_for("gear_bloom", duration=40)
    sc = gear_bloom.build(r, W, H, FPS)
    before = sc.frame(int(33.9 * FPS))
    during = sc.frame(int(34.6 * FPS))
    after = sc.frame(int(35.5 * FPS))
    assert before.walls and during.walls and not after.walls
    assert 0 < during.walls[0].alpha < before.walls[0].alpha




def test_every_other_video_is_an_escape(tmp_path, monkeypatch):
    """Owner, 17 Dec 2026: the ring / shape escape videos are the favourites: every other one."""
    monkeypatch.setattr(recipes, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(recipes, "DONE", str(tmp_path / "done"))
    made = recipes.top_up(20, random.Random(5))
    fams = [concepts.ALL[json.load(open(p))["concept"]].FAMILY for p in sorted(made)]
    esc = [f == "escapes" for f in fams]
    assert all(a != b for a, b in zip(esc, esc[1:]))              # escape, other, escape, other ...
    others = {json.load(open(p))["concept"] for p, e in zip(sorted(made), esc) if not e}
    assert len(others) >= 8                                         # the others still rotate
