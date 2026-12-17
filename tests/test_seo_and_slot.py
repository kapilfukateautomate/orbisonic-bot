"""SEO (owner, 9 Dec 2026): clean titles with the search words first; one upload at 2 PM IST."""
import datetime as dt
import glob
import json
from zoneinfo import ZoneInfo

from bot import schedule, texts


def test_titles_have_no_hashtags_and_show_on_a_phone():
    for name, titles in texts.TITLES.items():
        for t in titles:
            assert "#" not in t, (name, t)
            assert len(t.replace("{final:,}", "00,000").replace("{final}", "000")) <= 50, (name, t)
    assert texts.fit_title("Hello there #shorts #math") == "Hello there"


def test_queued_titles_are_clean_too():
    for f in glob.glob("recipes/queue/*.json"):
        r = json.load(open(f, encoding="utf-8"))
        assert "#" not in r.get("title", ""), f


def test_hashtags_live_in_the_description_shorts_first_3_to_5():
    for tags in texts.CONCEPT_HASHTAGS.values():
        parts = tags.split()
        assert parts[0] == "#shorts" and 3 <= len(parts) <= 5


def test_two_slots_a_day_430am_and_2pm_india_time():
    start = dt.datetime(2026, 12, 9, 0, 0, tzinfo=dt.timezone.utc)
    slots = schedule.slot_times(start, start + dt.timedelta(days=3))
    assert len(slots) == 6
    times = sorted({(s.astimezone(ZoneInfo("Asia/Kolkata")).hour, s.astimezone(ZoneInfo("Asia/Kolkata")).minute)
                    for s in slots})
    assert times == [(4, 30), (14, 0)]
