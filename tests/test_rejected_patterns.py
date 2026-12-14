"""Patterns the owner rejected must never come back."""
from bot import texts
from bot.sim import concepts, fmt

REJECTED = ["galaxy", "oval_meet", "breaking_walls", "arc_spiral", "sandpile", "galton_board"]


def test_rejected_patterns_are_gone_for_good():
    for name in REJECTED:
        assert name not in concepts.ALL and name not in concepts.ACTIVE, name
        for table in (texts.TITLES, texts.DESCRIPTIONS, texts.CONCEPT_TAGS, texts.CONCEPT_HASHTAGS,
                      fmt.HOOKS):
            assert name not in table, name
