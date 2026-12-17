"""ring_tunnel (owner, 17 Dec 2026): hundreds of thin rings, the ball starts in the tiny middle one
and moves at once, the camera zooms out so the current ring stays the same size, a sound exactly
at every bounce and every ring it breaks, and it breaks out of the last ring at the end."""

import math

import numpy as np
import pytest

from bot.sim import concepts, fmt_event
from bot.sim.concepts import ring_tunnel as rt
from bot.sim.engines import ringfield as rf

W, H, FPS = 270, 480, 30


def recipe(seed):
    r = {"concept": "ring_tunnel", "seed": seed, "duration_s": rt.DURATION, "palette": "cyber"}
    r.update(rt.random_params(np.random.default_rng(seed)))
    return r


def test_engine_bounces_are_mirror_and_breaks_are_inside_the_gap():
    field = rf.make_field(np.random.default_rng(4), 600)
    r = rf.run(field, 20.0, angle0=0.3)
    assert len(r.break_t) > 20 and len(r.bounce_t) > 5
    assert (np.diff(r.break_t) > 0).all()
    for i, (t, p) in enumerate(zip(r.break_t, r.break_p)):
        rad = math.hypot(*p)
        assert rad == pytest.approx(field.radius(i) * (1 - rf.BALL), rel=1e-6)
        rel = (math.atan2(p[1], p[0]) - field.gap(i, t) + math.pi) % (2 * math.pi) - math.pi
        assert abs(rel) < field.hw
    for t, p, k in zip(r.bounce_t, r.bounce_p, r.bounce_ring):
        assert math.hypot(*p) == pytest.approx(field.radius(k) * (1 - rf.BALL), rel=1e-6)
        assert r.ring_at(t) == k                         # it bounced off the ring it was inside


@pytest.mark.parametrize("seed", [3, 7, 11, 2024])
def test_lively_start_many_rings_and_ball_breaks_out_at_the_end(seed):
    r = recipe(seed)
    run = rt._run(r)
    P = fmt_event.play_seconds(r)
    n = len(run.break_t)
    assert n >= rt.MIN_RINGS
    assert run.break_t[0] <= rt.FIRST_BREAK_MAX                       # starts at once
    assert np.diff(np.concatenate([[0], run.break_t])).max() <= rt.MAX_STUCK + 1e-9
    assert P - 2.5 <= run.break_t[-1] <= P - rt.END_GAP + 1e-6        # the last ring near the end
    assert rt.final_count(r) == n


@pytest.mark.parametrize("seed", [3, 7])
def test_camera_keeps_the_current_ring_small_and_zooms_out(seed):
    r = recipe(seed)
    run = rt._run(r)
    sc = concepts.build(r, W, H, FPS)
    P = fmt_event.play_seconds(r)
    lay = fmt_event.Layout(W, H)
    cam = rt._camera(run, P, lay)
    sizes = []
    for t in np.linspace(0.2, run.break_t[-1] - 0.2, 25):
        k = run.ring_at(t)
        sizes.append(cam(t) * run.field.radius(k) / lay.scale)
    sizes = np.array(sizes)
    assert 0.2 < sizes.min() and sizes.max() < 0.75                   # small ring, never huge
    assert sizes[0] < 0.36                                            # it STARTS small
    grow = len(run.break_t) * math.log(run.field.g)                   # rings grew e**grow times
    assert grow > 2.5
    assert cam(run.break_t[-1]) < cam(0.0) * 2.5 * math.exp(-grow)      # the camera followed them out
    first = sc.frame(0)
    assert first.labels and first.labels[0][0] == f"{len(run.break_t):,}"   # rings left, inside the ring
    assert len(first.balls) == 1 and len(first.strokes) >= 5          # rings on screen from frame 0


def test_sound_exactly_at_every_bounce_and_ring_break():
    r = recipe(7)
    run = rt._run(r)
    sc = concepts.build(r, W, H, FPS)
    notes = [e.t for e in sc.events if e.kind == "note"]
    pops = [e.t for e in sc.events if e.kind == "chime"]
    assert notes and pops
    for t in notes:                                       # every note is a real bounce
        assert np.abs(run.bounce_t - t).min() < 1e-9
    for t in pops:                                        # every pop is a real ring break
        assert np.abs(run.break_t - t).min() < 1e-9
    assert not [e for e in sc.events if e.kind == "tick"]        # bounces are notes, not ticks


def test_ball_flies_out_after_the_last_ring():
    r = recipe(11)
    run = rt._run(r)
    t_end = float(run.break_t[-1])
    n = len(run.break_t)
    a, b = run.ball(t_end + 0.05), run.ball(t_end + 0.5)
    assert math.hypot(*b) > math.hypot(*a) > run.field.radius(n - 1) * 0.9
    sc = concepts.build(r, W, H, FPS)
    assert f"all {rt.words(r)[1]} broken" in sc.frame(int((t_end + 0.3) * FPS)).counter
    lay = fmt_event.Layout(W, H)
    cam = rt._camera(run, fmt_event.play_seconds(r), lay)
    assert cam(t_end + 0.8) < cam(t_end) / 2                     # pulls far back to show it fly out


def test_camera_pushes_in_while_trapped_and_out_on_a_break():
    r = recipe(3)
    run = rt._run(r)
    lay = fmt_event.Layout(W, H)
    cam = rt._camera(run, fmt_event.play_seconds(r), lay)
    gaps = np.diff(run.break_t)
    i = int(np.argmax(gaps))                                     # the longest time trapped
    t0, t1 = run.break_t[i], run.break_t[i + 1]
    assert gaps[i] > 1.5
    assert cam(t1 - 0.02) > cam(t0 + 0.3) * 1.08                 # zooming IN while it is stuck
    assert cam(t1 + 0.6) < cam(t1 - 0.02)                        # and OUT once the ring breaks


@pytest.mark.parametrize("sides", [3, 4, 5, 6, 8])
def test_polygon_engine_bounces_off_the_sides_and_breaks_in_the_gap(sides):
    field = rf.make_field(np.random.default_rng(9), 600, sides)
    assert field.sides == sides and abs(field.twist) <= rf.max_twist(field.g, sides) + 1e-12
    ang = np.linspace(0, 2 * np.pi, 720)
    for i in (0, 100, 400):                                      # every polygon sits inside the next
        assert (field.edge_r(i, ang) < field.edge_r(i + 1, ang)).all()
    r = rf.run(field, 20.0, angle0=0.3)
    assert len(r.break_t) > 20 and len(r.bounce_t) > 5
    inset = math.cos(math.pi / sides) - rf.BALL
    for t, p, k in zip(r.bounce_t, r.bounce_p, r.bounce_ring):
        phi = float(field.rot(k)) + (2 * np.arange(sides) + 1) * math.pi / sides
        reach = (np.cos(phi) * p[0] + np.sin(phi) * p[1]).max()
        assert reach == pytest.approx(field.radius(k) * inset, rel=1e-6)   # touching a side
        assert r.ring_at(t) == k
    for i, (t, p) in enumerate(zip(r.break_t, r.break_p)):
        rel = (math.atan2(p[1], p[0]) - field.gap(i, t) + math.pi) % (2 * math.pi) - math.pi
        assert abs(rel) < field.hw


@pytest.mark.parametrize("shape", [3, 4, 6])
def test_every_shape_video_starts_lively_and_the_ball_escapes(shape):
    r = recipe(5)
    r["shape"] = shape
    run = rt._run(r)
    P = fmt_event.play_seconds(r)
    assert run.field.sides == shape
    assert len(run.break_t) >= rt.MIN_RINGS and run.break_t[0] <= rt.FIRST_BREAK_MAX
    assert P - 2.5 <= run.break_t[-1] <= P - rt.END_GAP + 1e-6             # breaks out at the end
    t_end = float(run.break_t[-1])
    assert math.hypot(*run.ball(t_end + 0.5)) > run.field.radius(len(run.break_t))  # out of them all
    sc = concepts.build(r, W, H, FPS)
    assert len(sc.frame(0).strokes) >= 5 and len(sc.frame(0).balls) == 1


def test_titles_name_the_shape_and_fit():
    from bot import texts
    for shape in rt.SHAPE_WORDS:
        r = recipe(5)
        r["shape"] = shape
        for pat in texts.TITLES["ring_tunnel"]:
            t = texts._fill(pat, r)
            assert len(t) <= 50 and "{" not in t
            assert rt.words(r)[0].lower() in t.lower()


def test_cage_escapes_follow_the_ball_with_the_camera():
    """melody_escape / shape_cages: start close on the small inner cage, ease out as cages open."""
    from bot.sim.concepts import _cagefx as fx
    from bot.sim.engines import cages as eng
    cages = eng.nested(10, 0.14, 0.98, 0, 0.8, 0.45, 3, aligned=True)
    opened = [1.0 + 2.0 * i for i in range(10)]
    cam = fx.follow_zoom(cages, opened, 1.0, 24.0)
    assert cam(0.0) > 3.0                                        # close on the first cage
    assert cam(0.9) > cam(0.2)                                   # easing in while trapped
    assert cam(4.0) < cam(0.9)                                   # out after cages open
    assert cam(23.0) == pytest.approx(fx.CAM_OUT, rel=0.05)      # all open: everything in view
    for t in np.linspace(0, 24, 97):
        assert fx.CAM_OUT * 0.99 <= cam(t) <= fx.CAM_MAX


def test_queued_ring_video_matches_its_title():
    """The owner's favourite test video (543 rings) is queued again with the new zoom: same run."""
    import glob
    import json
    path = sorted(glob.glob("recipes/queue/*_ring_tunnel.json") + glob.glob("recipes/done/*_ring_tunnel.json"))
    if not path:
        pytest.skip("not in the queue any more")
    r = json.load(open(path[0], encoding="utf-8"))
    if r.get("seed") != 587993:
        pytest.skip("a different ring video")
    assert rt.final_count(r) >= rt.MIN_RINGS and r["shape"] == 0 and "{" not in r["title"]
