"""Chladni: the sand ends up on the plate's still lines."""
import numpy as np
import pytest

from bot.sim.concepts import chladni


@pytest.mark.parametrize("mode", chladni.MODES[:4])
def test_sand_gathers_on_the_still_lines(mode):
    n, m = mode
    frames = chladni.shake(n, m, -1, grains=3000)
    start = chladni.amplitude(frames[0].astype(float), n, m, -1)
    end = chladni.amplitude(frames[-1].astype(float), n, m, -1)
    assert end.mean() < 0.3 * start.mean()                  # far stiller than an even layer
    assert (end < chladni.REST).mean() > 0.6                 # most grains at rest on the lines
    assert np.abs(frames[-1]).max() <= 1.0                   # nothing falls off the plate


def test_still_lines_are_where_the_plate_does_not_move():
    xy = np.array([[0.0, 0.0], [0.5, 0.5], [-0.3, -0.3]])
    assert np.allclose(chladni.amplitude(xy, 1, 4, -1), 0)   # the diagonal is still for the "-" mode


def test_chladni_has_its_own_titles_and_seo():
    from bot import texts
    from bot.sim import fmt
    for table in (texts.TITLES, texts.DESCRIPTIONS, texts.CONCEPT_TAGS, texts.CONCEPT_HASHTAGS,
                  fmt.HOOKS):
        assert "chladni" in table
