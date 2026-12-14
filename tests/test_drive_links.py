"""Drive links may bin only videos inside Orbisonic/finished."""
from bot.drive_links import pick_deletions


def test_only_known_finished_videos_are_binned():
    files = [{"id": "a1", "name": "x.mp4"}, {"id": "b2", "name": "y.mp4"}]
    gone, skipped = pick_deletions(files, "a1, zz9  a1")
    assert [f["id"] for f in gone] == ["a1"] and skipped == ["zz9"]
    assert pick_deletions(files, "") == ([], [])
