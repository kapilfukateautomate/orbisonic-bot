from pathlib import Path

import pytest

from bot import memory_auto as m

ROOT = Path(__file__).resolve().parent.parent


def test_replace_block_keeps_the_story_and_swaps_only_the_auto_part():
    text = f"# Story\nhand written\n{m.START}\nold status\n{m.END}\n## Open items\n- x\n"
    out = m.replace_block(text, "new status")
    assert "old status" not in out and "new status" in out
    assert out.startswith("# Story\nhand written\n") and out.endswith("## Open items\n- x\n")


def test_replace_block_refuses_a_file_without_markers():
    with pytest.raises(ValueError):
        m.replace_block("# no markers here", "x")


def test_only_the_timestamp_changing_is_not_news():
    a = "_Refreshed automatically 2026-12-07 10:00 UTC. Do not edit this part by hand._\n- q"
    b = "_Refreshed automatically 2026-12-08 09:30 UTC. Do not edit this part by hand._\n- q"
    assert m.same_apart_from_time(a, b)
    assert not m.same_apart_from_time(a, b + "\n- new upload")


def test_active_list_matches_the_code():
    from bot.sim.concepts import ACTIVE
    assert m.active_list(ROOT) == list(ACTIVE)


def test_build_lists_queue_uploads_and_settings():
    block = m.build(ROOT, upload_enabled="true", runs="- run A", branches="- fmt2")
    assert "`true`" in block and "- run A" in block and "- fmt2" in block
    for p in (ROOT / "recipes/queue").glob("*.json"):
        assert p.stem in block


def test_repo_memory_md_has_markers_once():
    text = (ROOT / "MEMORY.md").read_text(encoding="utf-8")
    assert text.count(m.START) == 1 and text.count(m.END) == 1
    assert text.index(m.START) < text.index(m.END)
