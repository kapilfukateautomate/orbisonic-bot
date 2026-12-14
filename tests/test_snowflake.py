"""Step 3 (growth): the snowflake grows by Reiter's real freezing rule."""
import numpy as np
import pytest

from bot.sim.concepts import snowflake


def _set(cells):
    return {(int(q), int(r)) for q, r in cells}


@pytest.mark.parametrize("form", sorted(snowflake.FORMS))
def test_every_form_grows_to_full_size_with_six_fold_symmetry(form):
    beta, gamma = snowflake.FORMS[form]
    cells, steps, total = snowflake.grow_crystal(beta, gamma, 48)
    assert total < snowflake.MAX_STEPS, f"{form} never reached the edge"
    s = _set(cells)
    turned = {(-r, q + r) for q, r in s}                  # 60 degrees on the hex grid
    assert turned == s, form
    dist = np.maximum(np.maximum(np.abs(cells[:, 0]), np.abs(cells[:, 1])), np.abs(cells.sum(1)))
    assert dist.max() >= 48
    assert (np.diff(steps) >= 0).all()                     # shown in the order they froze


@pytest.mark.parametrize("form", sorted(snowflake.FORMS))
def test_flakes_are_branchy_not_a_plain_disc(form):
    beta, gamma = snowflake.FORMS[form]
    cells, _, _ = snowflake.grow_crystal(beta, gamma, 48)
    hexagon = 3 * 48 * 49 + 1
    assert len(cells) > 300 and len(cells) < 0.85 * hexagon, (form, len(cells), hexagon)


def test_snowflake_has_its_own_titles_and_seo():
    from bot import texts
    for table in (texts.TITLES, texts.DESCRIPTIONS, texts.CONCEPT_TAGS, texts.CONCEPT_HASHTAGS):
        assert "snowflake" in table
