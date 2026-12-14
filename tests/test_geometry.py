import numpy as np

from bot.sim.geometry import Ellipse, fan, hue_colors


def test_every_ray_from_top_focus_reflects_through_bottom_focus():
    e = Ellipse(3.0, 2.0)
    top, bottom = e.foci()
    dirs, _ = fan(500)
    pts, _ = e.hit(top, dirs)
    out = e.reflect(dirs, pts)
    to_bottom = bottom - pts
    to_bottom /= np.linalg.norm(to_bottom, axis=1, keepdims=True)
    assert np.allclose(out, to_bottom, atol=1e-9)


def test_path_length_is_2a_including_axis_rays():
    e = Ellipse(2.5, 1.2)
    top, bottom = e.foci()
    dirs = np.array([[0.0, 1.0], [0.0, -1.0], [1.0, 0.0], [0.6, 0.8]])
    pts, d1 = e.hit(top, dirs)
    d2 = np.linalg.norm(bottom - pts, axis=1)
    assert np.allclose(d1 + d2, 2 * e.a, atol=1e-9)


def test_polyline_is_on_the_wall():
    e = Ellipse(3.0, 1.0)
    p = e.polyline(100)
    assert np.allclose(p[:, 0] ** 2 / 1.0 + p[:, 1] ** 2 / 9.0, 1.0)


def test_hue_colors_range():
    c = hue_colors(np.linspace(0, 7, 50))
    assert c.shape == (50, 3) and c.min() >= 0 and c.max() <= 1
