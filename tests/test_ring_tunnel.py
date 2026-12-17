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
    assert cam(run.break_t[-1]) < cam(0.0) * 2 * math.exp(-grow)       # the camera followed them out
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
    assert "all rings broken" in sc.frame(int((t_end + 0.3) * FPS)).counter
