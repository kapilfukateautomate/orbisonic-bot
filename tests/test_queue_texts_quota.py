import datetime as dt
import json
import random

import pytest

from bot import quota, recipes, schedule, texts
from bot.sim import concepts


def test_recipes_rotate_concepts(tmp_path, monkeypatch):
    monkeypatch.setattr(recipes, "QUEUE", str(tmp_path / "queue"))
    monkeypatch.setattr(recipes, "DONE", str(tmp_path / "done"))
    made = recipes.top_up(60, random.Random(3))          # every other one an escape: 30 for the other 24
    assert len(made) == 60
    names = [json.load(open(p))["concept"] for p in sorted(made)]
    assert all(a != b for a, b in zip(names, names[1:]))
    assert set(names) == set(concepts.ACTIVE)
    first = recipes.pick()
    dest = recipes.done(first, "abc123")
    assert json.load(open(dest))["youtube_video_id"] == "abc123"
    assert recipes.pick() != first


@pytest.mark.parametrize("name", list(concepts.ALL))
def test_titles_fit_and_are_our_own(name):
    rng = random.Random(1)
    for _ in range(30):
        r = recipes.new(rng, [], name)
        pkg = texts.package(r)
        assert len(pkg["title"]) <= 100 and "#" not in pkg["title"]   # owner: no #shorts in titles
        assert pkg["description"].rstrip().split("\n")[-1].startswith("#shorts")
        low = (pkg["title"] + pkg["description"]).lower()
        assert "kinetickle" not in low and "do they all meet" not in low
        assert "every line stays" not in low


def test_quota_keeps_room_for_the_sister_channel():
    log = quota.SharedLog({"day": quota.today(), "units": 0, "bot_videos": 0, "entries": []})
    assert log.can_upload()[0]                      # 10,000 - 400 - 4,510 = 5,090 spare
    log = quota.SharedLog({"day": quota.today(), "units": 3500, "bot_videos": 0, "entries": []})
    ok, why = log.can_upload()
    assert not ok and "the sister channel" in why
    log = quota.SharedLog({"day": quota.today(), "units": 4400, "bot_videos": 2, "entries": []})
    assert log.can_upload()[0]


def test_quota_stale_day_starts_fresh_and_counts_our_uploads():
    log = quota.SharedLog({"day": "2000-01-01", "units": 9999, "bot_videos": 3, "entries": []})
    assert log.units == 0
    ent = [{"what": f"orbisonic: upload {c}"} for c in "abc"] + [{"what": "upload d"}]
    log = quota.SharedLog({"day": quota.today(), "units": 3200, "bot_videos": 2, "entries": ent})
    assert log.orbisonic_videos() == 3 and not log.can_upload()[0]


def test_schedule_books_2pm_then_430am_india():
    now = dt.datetime(2026, 12, 4, 5, 30, tzinfo=dt.timezone.utc)      # 11:00 IST
    slot = schedule.next_free_slot([], now)
    assert slot == dt.datetime(2026, 12, 4, 8, 30, tzinfo=dt.timezone.utc)   # 2:00 PM IST
    second = schedule.next_free_slot([slot], now)
    assert second == dt.datetime(2026, 12, 4, 23, 0, tzinfo=dt.timezone.utc)  # 4:30 AM IST next day
    assert schedule.next_free_slot([slot, second], now) is None


def test_two_orbisonic_videos_fit_next_to_the_sister_channels_reservation():
    log = quota.SharedLog({"day": quota.today(), "units": 0, "bot_videos": 0, "entries": []})
    assert log.can_upload()[0]
    log.pending.append((quota.ORBISONIC_VIDEO_UNITS, "orbisonic: upload a"))
    log.data["entries"] = [{"what": "orbisonic: upload a"}]
    assert log.can_upload()[0]                      # the second one still fits
    log.pending.append((quota.ORBISONIC_VIDEO_UNITS, "orbisonic: upload b"))
    log.data["entries"].append({"what": "orbisonic: upload b"})
    assert log.can_upload()[0]                      # a third (runs vs the Pacific day) fits too
    log.pending.append((quota.ORBISONIC_VIDEO_UNITS, "orbisonic: upload c"))
    log.data["entries"].append({"what": "orbisonic: upload c"})
    assert not log.can_upload()[0]                  # never a fourth
    assert log.spare() >= 0                         # the sister channel's reservation is intact


def test_sister_channel_can_still_make_both_its_videos_after_ours():
    """Its own guard: units + 2,255 <= 10,000 - 400 for each of its 2 videos (real cost ~2,270)."""
    used = 3 * quota.ORBISONIC_VIDEO_UNITS + 2270            # our worst day + its first video
    assert used + quota.CB_BOT_VIDEO_UNITS <= quota.DAILY_UNITS - 400
    assert quota.CB_BOT_VIDEOS_PER_DAY == 2 and quota.SAFETY_MARGIN >= 400


def test_2pm_slot_is_filled_first():
    """18 Dec 2026: if the quota allows one video a day it must be the 2:00 PM one."""
    now = dt.datetime(2026, 12, 18, 11, 30, tzinfo=dt.timezone.utc)     # 5:00 PM IST
    slot = schedule.next_free_slot([], now)
    assert slot == dt.datetime(2026, 12, 19, 8, 30, tzinfo=dt.timezone.utc)   # tomorrow 2:00 PM
    second = schedule.next_free_slot([slot], now)
    assert second == dt.datetime(2026, 12, 18, 23, 0, tzinfo=dt.timezone.utc)  # then 4:30 AM


def test_own_project_needs_both_secrets(monkeypatch):
    for k in ("GOOGLE_CLIENT_ID_YT", "GOOGLE_CLIENT_SECRET_YT"):
        monkeypatch.delenv(k, raising=False)
    assert not quota.own_project()
    monkeypatch.setenv("GOOGLE_CLIENT_ID_YT", "x")
    assert not quota.own_project()
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET_YT", "y")
    assert quota.own_project()
    from bot import youtube
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "shared")
    assert youtube._client("GOOGLE_CLIENT_ID") == "x"
    monkeypatch.delenv("GOOGLE_CLIENT_ID_YT")
    assert youtube._client("GOOGLE_CLIENT_ID") == "shared"



def test_extra_430pm_slot_today_comes_first_then_normal_slots():
    """Owner, 18 Dec 2026: today 2 PM + an extra 4:30 PM; from tomorrow 4:30 AM + 2 PM."""
    now = dt.datetime(2026, 12, 18, 7, 45, tzinfo=dt.timezone.utc)      # 1:15 PM IST
    two_pm = dt.datetime(2026, 12, 18, 8, 30, tzinfo=dt.timezone.utc)   # booked yesterday
    slot = schedule.next_free_slot([two_pm], now)
    assert slot == dt.datetime(2026, 12, 18, 11, 0, tzinfo=dt.timezone.utc)    # 4:30 PM IST today
    later = dt.datetime(2026, 12, 18, 11, 30, tzinfo=dt.timezone.utc)   # the 5 PM run
    assert schedule.next_free_slot([two_pm, slot], later) == dt.datetime(2026, 12, 19, 8, 30, tzinfo=dt.timezone.utc)
    night = dt.datetime(2026, 12, 18, 17, 30, tzinfo=dt.timezone.utc)   # the 11 PM run
    booked = [two_pm, slot, dt.datetime(2026, 12, 19, 8, 30, tzinfo=dt.timezone.utc)]
    assert schedule.next_free_slot(booked, night) == dt.datetime(2026, 12, 18, 23, 0, tzinfo=dt.timezone.utc)
    start = dt.datetime(2026, 12, 19, 0, 0, tzinfo=dt.timezone.utc)     # afterwards: 2 a day only
    slots = schedule.slot_times(start, start + dt.timedelta(days=5))
    assert len(slots) == 10
