import numpy as np
import pytest

from bot.sim import concepts, fmt

W, H, FPS = 270, 480, 30
# the owner's brief patterns render with their own scripts (tests/test_scripted.py)
BUILT = [n for n, m in concepts.ALL.items() if getattr(m, "FORMAT", "build") != "script"]


def recipe_for(name, seed=7, duration=20):
    mod = concepts.get(name)
    r = {"concept": name, "seed": seed, "duration_s": duration}
    r.update(mod.random_params(np.random.default_rng(seed)))
    return r


@pytest.mark.parametrize("name", BUILT)
def test_every_concept_makes_valid_frames_and_sorted_events(name):
    scene = concepts.build(recipe_for(name), W, H, FPS)
    assert scene.n_frames == 20 * FPS
    times = [e.t for e in scene.events]
    assert times == sorted(times)
    chimes_only = any(e.kind == "chime" for e in scene.events)      # owner: some videos have no music
    assert len(times) > 10 or (chimes_only and len(times) >= 5)
    assert all(0 <= e.t < 20 for e in scene.events)
    assert all(0 <= e.pitch <= 1 and 0 <= e.x_rel <= 1 for e in scene.events)
    assert sum(e.kind == "burst" for e in scene.events) == 1         # one big payoff
    for i in range(scene.n_frames):          # sequential, like the renderer
        spec = scene.frame(i)
        assert spec.segments.shape[1:] == (4,) or len(spec.segments) == 0
        assert len(spec.segments) == len(spec.seg_colors)
        assert len(spec.balls) == len(spec.ball_colors)
        assert len(spec.points) == len(spec.point_colors)
        assert np.isfinite(spec.segments).all() and np.isfinite(spec.balls).all()
        if i / FPS < scene.duration - fmt.LOOP_S / 2:        # (the last 0.4 s is blank: the loop)
            assert spec.question and spec.counter


@pytest.mark.parametrize("name", BUILT)
def test_first_frame_is_not_empty_and_has_music(name):
    scene = concepts.build(recipe_for(name, duration=40), W, H, FPS)
    first = scene.frame(0)
    assert len(first.segments) + len(first.strokes) + len(first.balls) + len(first.points) > 0
    secs = scene.music["sections"]
    assert secs[0][0] == 0 and secs[-1][1] == 40
    assert all(a[1] == pytest.approx(b[0]) for a, b in zip(secs, secs[1:]))
