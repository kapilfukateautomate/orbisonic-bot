"""Series 2 (owner, 11 Dec 2026): the engines keep their maths promises, and the event format
keeps its own (question all the time, counter, one payoff, rewind loop, no 3D)."""

import math

import numpy as np
import pytest

from bot import sound, texts
from bot.sim import concepts, fmt_event, theme
from bot.sim.engines import blocks, cages, copies, grid, melodies, numpaths, rays

W, H, FPS = 270, 480, 30
APPROVED = {"pythagoras_tree", "doubling_race",     # owner approved their test videos (11 Dec 2026)
            "dragon_fold", "koch_snowflake", "color_race", "melody_escape", "shape_cages",
            "polygon_flips", "caustic_cup", "gate_maze", "hilbert_line",
            "sierpinski_carpet"}                    # owner: "start the daily cycle with these" (12 Dec)
APPROVED |= {"ring_tunnel"}                  # owner, 17 Dec 2026: "completely awesome, add to daily"


def test_approved_series2_patterns_are_in_the_daily_list():
    assert APPROVED <= set(concepts.ACTIVE)
    assert set(concepts.SERIES2) & set(concepts.ACTIVE) == APPROVED


def test_pythagoras_counter_says_one_square_one_level():
    r = {"concept": "pythagoras_tree", "seed": 7, "duration_s": 32, "angle": 45, "levels": 11}
    sc = concepts.build(r, W, H, FPS)
    assert sc.frame(0).counter == "1 square · 1 level"
    d = {"concept": "dragon_fold", "seed": 7, "duration_s": 26, "folds": 20}
    assert concepts.build(d, W, H, FPS).frame(0).counter == "0 folds · 1 piece"


def test_speedup_clock_makes_every_step_shorter_than_the_last():
    edges, at = fmt_event.level_clock(20, 22.0, end=0.88, speedup=0.2)
    for k in range(1, 21):                       # owner, 17 Dec: the sound as the shape STARTS to change
        assert edges[k - 1] < at.start(k) < at.mid(k) < at.done(k)
        lvl, s = at(at.start(k))
        assert lvl == k and 0 < s < 0.1
    d = np.diff(edges)
    assert len(d) == 20 and (np.diff(d) < 0).all()
    assert d[-1] / d[0] == pytest.approx(0.2)
    assert edges[0] == pytest.approx(0.8) and edges[-1] == pytest.approx(0.88 * 22.0)


@pytest.mark.parametrize("name,steps,count", [("dragon_fold", 20, "1,048,576 pieces"),
                                              ("koch_snowflake", 8, "196,608 sides"),
                                              ("polygon_flips", 7, "823,543 hexagons")])
def test_owner_fractals_more_steps_faster_chimes_and_no_music(name, steps, count):
    mod = concepts.get(name)
    r = {"concept": name, "seed": 7, "duration_s": mod.DURATION, "palette": "cyber"}
    r.update(mod.random_params(np.random.default_rng(7)))
    sc = concepts.build(r, W, H, FPS)
    kinds = [e.kind for e in sc.events]
    assert "note" not in kinds                                  # no music notes
    # owner, 14 Dec 2026: one step sound for every step, played WHILE that step changes
    assert kinds.count("chime") == steps and kinds.count("burst") == 1
    assert sc.music["pad"] is False
    chimes = [e.t for e in sc.events if e.kind == "chime"]
    assert (np.diff(np.diff(chimes)) < 0).all()                  # faster step by step
    P = fmt_event.play_seconds(r)
    assert count in sc.frame(int((P - 0.2) * FPS)).counter


def test_dragon_partial_fold_matches_the_engine():
    r = {"concept": "dragon_fold", "seed": 7, "duration_s": 26, "folds": 6}
    sc = concepts.build(r, W, H, FPS)
    assert sc.frame(int(5 * FPS)).strokes                        # draws mid-fold


@pytest.mark.parametrize("seed", [3, 7, 11, 974729, 84335])
def test_color_race_three_balls_and_the_winner_is_shown_out(seed):
    from bot.sim.concepts import color_race
    r = {"concept": "color_race", "seed": seed, "duration_s": color_race.DURATION, "palette": "cyber"}
    r.update(color_race.random_params(np.random.default_rng(seed)))
    sc = concepts.build(r, W, H, FPS)
    first = sc.frame(0)
    assert len(first.balls) == 3 and first.counter.count("·") == 2 and r["rings"] >= 10
    P = fmt_event.play_seconds(r)
    end = sc.frame(int((P - 0.1) * FPS))
    assert end.counter.endswith("is out!"), end.counter               # every race has a winner
    name = end.counter.split()[0]
    assert any(name == c for c, _ in color_race.COLOURS)
    assert len(end.balls) == 3                                       # nobody vanished
    a, b = sc.frame(int((P - 1.0) * FPS)), end                       # the race has stopped
    assert np.allclose(a.balls, b.balls)


@pytest.mark.parametrize("seed", [3, 7, 11, 658491])
def test_melody_ball_gets_out_of_every_ring_and_stays_on_screen(seed):
    from bot.sim.concepts import melody_escape
    r = {"concept": "melody_escape", "seed": seed, "duration_s": melody_escape.DURATION, "palette": "cyber"}
    r.update(melody_escape.random_params(np.random.default_rng(seed)))
    assert r["rings"] >= 10                                          # owner: at least 9-10 rings
    sc = concepts.build(r, W, H, FPS)
    P = fmt_event.play_seconds(r)
    end = sc.frame(int((P - 0.1) * FPS))
    assert end.counter == "it got out!", end.counter
    assert len(end.balls) == 1
    x, y = end.balls[0]
    assert 0 <= x < W and 0 <= y < H                                 # still on screen
    lay = fmt_event.Layout(W, H)
    from bot.sim.concepts import _cagefx as fx                       # the follow camera ends at CAM_OUT
    assert np.hypot(x - lay.cx, y - lay.cy) > 0.98 * lay.scale * fx.CAM_OUT   # outside the last ring


@pytest.mark.parametrize("name", sorted(concepts.SERIES2))
def test_every_series2_video_has_no_music_only_sound_effects(name):
    # owner, 11 Dec 2026: "my instruction for sound effect is for every video"
    mod = concepts.get(name)
    r = {"concept": name, "seed": 7, "duration_s": mod.DURATION, "palette": "cyber"}
    r.update(mod.random_params(np.random.default_rng(7)))
    sc = concepts.build(r, W, H, FPS)
    kinds = [e.kind for e in sc.events]
    assert sc.music["pad"] is False
    if name in ("melody_escape", "ring_tunnel"):    # the bounces play the song: that is the puzzle
        assert "note" in kinds
    else:
        assert "note" not in kinds
        assert kinds.count("chime") + kinds.count("tick") >= 3


def test_tick_is_quieter_than_a_chime():
    from bot.sim.scene import Event
    m = {"style": "neon", "pad": False, "sections": [(0, 1.4, 1, 1.0), (1.4, 1.5, 4, 1.0)]}
    both = sound.mix([Event(0.1, "tick", 0.5, 0.5, 1.0), Event(0.7, "chime", 0.5, 0.5, 1.0)], 1.5, music=m)
    sr = sound.SR
    assert np.abs(both[int(0.1 * sr):int(0.6 * sr)]).max() < 0.5 * np.abs(both[int(0.7 * sr):]).max()


def test_aligned_cages_have_every_gap_in_one_lane():
    for sides in (None, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]):
        cs = cages.nested(10, aligned=True, seed=5, sides_list=sides)
        for t in (0.0, 3.7):
            assert len({round((c.rot(t) + c.gap_at) % (2 * math.pi), 9) for c in cs}) == 1


@pytest.mark.parametrize("seed", [3, 7, 96900])
def test_shape_cages_ball_gets_out_of_every_shape_and_stays_on_screen(seed):
    from bot.sim.concepts import shape_cages
    r = {"concept": "shape_cages", "seed": seed, "duration_s": shape_cages.DURATION, "palette": "cyber"}
    r.update(shape_cages.random_params(np.random.default_rng(seed)))
    assert r["count"] >= 10
    sc = concepts.build(r, W, H, FPS)
    P = fmt_event.play_seconds(r)
    end = sc.frame(int((P - 0.1) * FPS))
    assert end.counter == "free!", end.counter
    assert len(end.balls) == 1
    x, y = end.balls[0]
    assert 0 <= x < W and 0 <= y < H


def test_gate_maze_more_gates_faster_and_zooms_out_keeping_finished_levels():
    from bot.sim.concepts import gate_maze
    r = {"concept": "gate_maze", "seed": 7, "duration_s": gate_maze.DURATION, "palette": "cyber", "gates": 0,
         "count": 16}
    sc = concepts.build(r, W, H, FPS)
    chimes = [e.t for e in sc.events if e.kind == "chime"]
    assert len(chimes) >= 11 and (np.diff(np.diff(chimes)) < 0).all()        # faster gate by gate
    P = fmt_event.play_seconds(r)
    lay = fmt_event.Layout(W, H)

    def gate_rows(fr):                                  # the y (px) of every gate line drawn
        return sorted({round(float(wl.points[0][1]), 3) for wl in fr.walls
                       if len(wl.points) == 2 and abs(wl.points[0][1] - wl.points[1][1]) < 1e-6})
    early, late = sc.frame(int(2 * FPS)), sc.frame(int((P - 0.2) * FPS))
    g_early, g_late = np.diff(gate_rows(early)), np.diff(gate_rows(late))
    assert g_late.mean() < 0.8 * g_early.mean()                               # zoomed out
    assert max(gate_rows(late)) < H                                           # every level on screen
    assert "16 gates" in early.question


@pytest.mark.parametrize("name", ["hilbert_line", "sierpinski_carpet"])
def test_a_chime_after_every_finished_step_and_right_wording(name):
    mod = concepts.get(name)
    r = {"concept": name, "seed": 7, "duration_s": mod.DURATION, "palette": "cyber"}
    r.update(mod.random_params(np.random.default_rng(7)))
    sc = concepts.build(r, W, H, FPS)
    assert sum(e.kind == "chime" for e in sc.events) >= 4
    first = sc.frame(0).counter
    assert "1 cells" not in first and "1 holes" not in first


def test_no_sound_at_the_payoff_or_the_end():
    # owner, 12 + 14 Dec 2026: no big sound before the end, and "remove the last bell like
    # sound". The payoff, the loop and the ending make no sound at all.
    from bot.sim.scene import Event
    ev = [Event(2.3, "burst", 0.0, 0.5, 1.0), Event(5.95, "rush", 0.0, 0.5, 1.0)]
    out = sound.mix(ev, 6.0, music={"style": "neon", "pad": False, "rush": 0.0, "complete": 0.0,
                                    "sections": [(0, 2.3, 1, 1.0), (2.3, 6.0, 4, 1.0)]})
    assert np.abs(out).max() == 0


@pytest.mark.parametrize("kit", sound.KIT_NAMES)
@pytest.mark.parametrize("kind", ["chime", "tick", "note"])
def test_new_sounds_are_soft_not_glassy(kind, kit):
    # owner, 14 Dec 2026: the glass ding + wooden tick were "very hard to listen", never again.
    # Every kit's step / move / note sound is soft and rounded: almost nothing above 4 kHz (no
    # metal, no click).
    from bot.sim.scene import Event
    sr = sound.SR
    ev = Event(0.2, kind, 0.7, 0.5, 1.0, semis=19.0 if kind == "note" else None)
    out = sound.mix([ev], 1.5, music={"style": "neon", "pad": False, "kit": kit,
                                      "sections": [(0, 1.5, 1, 1.0)]})
    mono = out.mean(1)
    assert np.abs(mono).max() > 0.1
    power = np.abs(np.fft.rfft(mono)) ** 2
    hz = np.fft.rfftfreq(len(mono), 1 / sr)
    assert power[hz > 4000].sum() < 0.03 * power.sum()


def test_every_kit_sounds_different():
    # owner, 17 Dec 2026: "use multiple sound effects for different videos and shapes"
    from bot.sim.scene import Event
    outs = {}
    for kit in sound.KIT_NAMES:
        out = sound.mix([Event(0.1, "chime", 0.5, 0.5, 1.0)], 1.0,
                        music={"style": "neon", "pad": False, "kit": kit, "sections": [(0, 1.0, 1, 1.0)]})
        outs[kit] = out.mean(1) / np.abs(out).max()
    names = list(outs)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert np.abs(outs[a] - outs[b]).max() > 0.2, (a, b)


def test_escape_videos_always_get_funny_sounds_others_half():
    from bot.sim import fmt
    from bot import sound
    assert set(fmt.FUNNY_KITS) <= set(sound.KIT_NAMES) and set(fmt.SOUND_KITS) <= set(sound.KIT_NAMES)
    for name in ("ring_tunnel", "shape_cages", "melody_escape"):
        kits = [fmt.sound_kit({"concept": name, "seed": s}) for s in range(1, 60)]
        assert set(kits) <= set(fmt.FUNNY_KITS) and len(set(kits)) == len(fmt.FUNNY_KITS)
    kits = [fmt.sound_kit({"concept": "koch_snowflake", "seed": s}) for s in range(1, 200)]
    funny = sum(k in fmt.FUNNY_KITS for k in kits) / len(kits)
    assert 0.3 < funny < 0.7 and set(kits) & set(fmt.SOUND_KITS)


def test_videos_get_different_sound_kits():
    from bot.sim import fmt
    for name in ("koch_snowflake", "ring_tunnel", "sunflower"):
        kits = {fmt.sound_kit({"concept": name, "seed": s}) for s in range(1, 40)}
        assert len(kits) >= 4
        assert fmt.sound_kit({"concept": name, "seed": 5}) == fmt.sound_kit({"concept": name, "seed": 5})
    assert fmt.sound_kit({"concept": "x", "seed": 1, "sound_kit": "felt"}) == "felt"
    r = {"concept": "koch_snowflake", "seed": 9, "duration_s": 22, "palette": "cyber", "levels": 4, "turn": 0.0}
    assert concepts.build(r, W, H, FPS).music["kit"] == fmt.sound_kit(r)


def test_master_loudness_is_gentle():
    from bot import render
    assert render.LOUDNESS_I <= -16                               # softer than the old -14 LUFS


def test_rush_alone_is_silent():
    from bot.sim.scene import Event
    out = sound.mix([Event(1.9, "rush", 0.0, 0.5, 1.0)], 2.0,
                    music={"style": "neon", "pad": False, "sections": [(0, 2.0, 1, 1.0)]})
    assert np.abs(out).max() == 0


def test_chime_makes_a_sound_without_any_music():
    from bot.sim.scene import Event
    ev = [Event(0.2, "chime", 0.0, 0.5, 1.0), Event(0.6, "chime", 1.0, 0.5, 1.0)]
    out = sound.mix(ev, 1.5, music={"style": "neon", "pad": False,
                                  "sections": [(0, 1.4, 1, 1.0), (1.4, 1.5, 4, 1.0)]})
    assert np.isfinite(out).all() and np.abs(out[: int(0.15 * sound.SR)]).max() < 1e-6
    assert np.abs(out[int(0.2 * sound.SR):]).max() > 0.1


@pytest.mark.parametrize("k,digits", [(0, 3), (1, 31), (2, 314), (3, 3141)])
def test_pi_blocks_count_the_digits_of_pi(k, digits):
    assert blocks.count(100 ** k) == digits


def test_pi_blocks_keep_energy_on_one_circle():
    sim = blocks.collide(10_000)
    r = np.hypot(*(blocks.phase_points(sim, 10_000) / 100).T)
    assert np.allclose(r, 1.0, atol=1e-9)


def test_koch_sides_and_closed():
    for L in range(5):
        pts = copies.koch(L)
        assert len(pts) - 1 == 3 * 4 ** L and np.allclose(pts[0], pts[-1])
    assert np.hypot(*copies.koch(5).T).max() < 1.0 + 1e-9         # never leaves its circle


def test_hilbert_visits_every_cell_once_in_unit_steps_and_nests():
    for order in range(1, 6):
        p = copies.hilbert(order)
        n = 1 << order
        cells = np.round((p + 1) / 2 * n - 0.5).astype(int)
        assert len({tuple(c) for c in cells}) == n * n
        assert np.allclose(np.abs(np.diff(cells, axis=0)).sum(1), 1)     # neighbours only
        parent = np.round((copies.hilbert(order - 1) + 1) / 2 * (n // 2) - 0.5).astype(int) if order > 1 else None
        if parent is not None:
            assert (cells // 2 == np.repeat(parent, 4, 0)).all()


def test_dragon_doubles_and_never_reuses_an_edge():
    pts = np.round(copies.dragon(10)).astype(int)
    assert len(pts) - 1 == 2 ** 10
    edges = {tuple(sorted((tuple(a), tuple(b)))) for a, b in zip(pts[:-1], pts[1:])}
    assert len(edges) == 2 ** 10


def test_pythagoras_every_level_has_the_same_area():
    for ang in (45, 30, 36):
        for sq in copies.pythagoras(6, math.radians(ang)):
            side = np.linalg.norm(sq[:, 1] - sq[:, 0], axis=1)
            assert (side ** 2).sum() == pytest.approx(1.0)


def test_gosper_seven_copies_keep_the_area():
    for k in range(4):
        c, r, _ = copies.gosper_level(k)
        assert len(c) == 7 ** k and len(c) * r * r == pytest.approx(1.0)


def test_carpet_hole_counts():
    assert len(copies.carpet_holes(3)) == 1 + 8 + 64


def test_one_reflection_in_a_round_mirror_lands_on_the_wall():
    p = rays.ray_path(0.3, 3)
    assert np.allclose(np.hypot(*p[1:].T), 1.0)


def test_langtons_ant_builds_its_highway_after_about_10000_steps():
    xs, ys, _ = grid.run("RL", 11_400)
    start = grid.highway_start(xs, ys)
    assert start is not None and 9_000 < start < 10_600


def test_collatz_and_primes():
    assert numpaths.collatz_steps(27) == 111
    branches, nodes = numpaths.coral(200)
    assert nodes > 200 and branches[0] is not None
    assert numpaths.primes_upto(100_000).sum() == 9_592
    xy = numpaths.ulam(25)
    assert tuple(xy[2]) == (1, 0) and tuple(xy[3]) == (1, 1) and tuple(xy[10]) == (2, -1)


def test_cages_ball_escapes_and_clones_double():
    cg = cages.nested(3, 0.2, 0.8, 0, 0.9, 0.9, seed=3)
    tr = cages.run(cg, [[0, 0]], [[1.5, 1.0]], t_max=60, gravity=1.8, seed=3)
    assert all(o < math.inf for o in tr.opened) and tr.opened == sorted(tr.opened)
    tr = cages.run(cg, [[0, 0]], [[1.5, 1.0]], t_max=60, gravity=1.8, mode="clone", seed=3)
    assert max(len(p) for p in tr.pos) > 2
    for p, k in zip(tr.pos, tr.cage):                            # balls stay inside their cage
        inside = k < len(cg)
        r = np.hypot(*p[inside].T)
        assert (r <= np.array([c.radius for c in cg])[k[inside]] + 0.05).all()


def test_melodies_are_exact_and_public_domain_only():
    for tune in melodies.TUNES.values():
        assert tune["notes"] and tune["by"]
    assert melodies.note("ode_to_joy", 0) == 4 and melodies.semis_g3(0) == 5
    ev = [fmt_event.Event(0.1, "note", 0.5, 0.5, 1.0, semis=17.0)] if hasattr(fmt_event, "Event") else []
    out = sound.mix(ev, 1.0, music={"style": "neon", "pad": False, "sections": [(0, 1, 1, 1.0)]})
    assert np.isfinite(out).all() and np.abs(out).max() > 0.1


@pytest.mark.parametrize("name", sorted(concepts.SERIES2))
def test_event_videos_question_counter_payoff_and_rewind(name):
    mod = concepts.get(name)
    assert mod.FORMAT == "event" and 20 <= mod.DURATION <= 45
    assert name not in concepts.ACTIVE or name in APPROVED
    r = {"concept": name, "seed": 7, "duration_s": 30, "palette": "cyber"}
    r.update(mod.random_params(np.random.default_rng(7)))
    sc = concepts.build(r, W, H, FPS)
    P = fmt_event.play_seconds(r)
    first, mid = sc.frame(0), sc.frame(int(P * 0.5 * FPS))
    assert first.question == mid.question and first.counter            # the question stays
    assert sum(e.kind == "burst" for e in sc.events) == 1
    last = sc.frame(sc.n_frames - 1)
    if any(e.kind == "rush" for e in sc.events):                       # rewound to the start
        assert last.counter == first.counter
    hold = sc.frame(int((P + 1.0) * FPS))
    assert hold.question != first.question                             # the answer
    for table in (texts.TITLES, texts.DESCRIPTIONS, texts.CONCEPT_TAGS, texts.CONCEPT_HASHTAGS):
        assert name in table
    for t in texts.TITLES[name]:
        assert len(texts._fill(t, r)) <= 50, t


def test_level_dots_light_up_in_order():
    theme.use("cyber")
    lay = fmt_event.Layout(W, H)
    dots = fmt_event.level_dots([0.0, 1.0, 2.0], 1.5, lay)
    assert [d.alpha for d in dots] == [1.0, 1.0, 0.5]
