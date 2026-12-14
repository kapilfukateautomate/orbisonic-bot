import numpy as np

from bot.sim import alive


def _circle(n=200):
    s = np.linspace(0, 2 * np.pi, n)
    return np.stack([np.cos(s), np.sin(s)], 1)


def test_flat_when_amount_is_zero():
    px, shade = alive.place([_circle()], 0.0, 5.0, 100, 200, 50)[0]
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


def test_spin_zero_keeps_the_drawing_upright():
    import numpy as np
    from bot.sim import alive
    P = np.array([[0.0, 0.0], [0.0, 0.9]])                 # a line pointing up
    for t in (0.0, 5.0, 9.0, 20.0):
        (px, _), = alive.place([P], 1.0, t, 500, 500, 400, spin=0.0)
        assert px[1, 1] < px[0, 1]                           # its top stays above its bottom
    (px, _), = alive.place([P], 1.0, 9.0, 500, 500, 400)    # default: it turns (upside down by now)
    assert px[1, 1] > px[0, 1]
