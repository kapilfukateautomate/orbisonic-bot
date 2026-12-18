"""When each Orbisonic video goes public: TWO slots a day, 4:30 AM and 2:00 PM India time (owner,
17 Dec 2026: "upload 2 videos daily, one at 2 pm and one at 4-5 am early morning"; 2 PM since
9 Dec). the sister channel uses 1 PM and 8 PM India time.

Videos are made a DAY AHEAD: GitHub sometimes starts scheduled runs late or skips them, but
YouTube publishes a scheduled video at the exact minute. A scheduled run (PUBLISH_SLOT=ahead)
looks at the slots in the next 24 hours, asks YouTube which already have a video waiting and
fills the earliest empty one. When every slot has its video, the run stops calmly.
Runs started by hand ("Run workflow") have no slot: their video is public immediately.
"""

import datetime as dt
from zoneinfo import ZoneInfo

SLOTS = {"ist0430": ("Asia/Kolkata", 4, 30), "ist1400": ("Asia/Kolkata", 14, 0)}
# One-off extra slots (aware datetimes), filled before everything else. Owner, 18 Dec 2026: "upload
# 2 videos from today: one at 2 pm, another at 4:30 pm just for today"; afterwards 4:30 AM + 2 PM.
EXTRA_SLOTS = [dt.datetime(2026, 12, 18, 16, 30, tzinfo=ZoneInfo("Asia/Kolkata"))]
MAIN_SLOT = ("Asia/Kolkata", 14, 0)     # filled FIRST: if YouTube quota allows only one video in a
                                        # day, it is the 2:00 PM one (18 Dec 2026)
AHEAD = "ahead"
MIN_LEAD = dt.timedelta(minutes=10)     # YouTube needs the publish time to be in the future
LOOKAHEAD = dt.timedelta(hours=24)      # "ahead" runs fill empty slots up to 1 day away
RENDER_TIME = dt.timedelta(minutes=40)  # slot must still be ahead after rendering + uploading
SAME_SLOT = dt.timedelta(minutes=30)    # a video scheduled this close to a slot fills it

BOOKED = []    # slots booked by this run (YouTube's upload list can lag a few minutes)


def slot_times(start, end):
    """Every slot time after start and up to end (aware datetimes), earliest first."""
    out = set()
    day = (start - dt.timedelta(days=1)).date()
    while day <= (end + dt.timedelta(days=1)).date():
        for zone, hour, minute in SLOTS.values():
            when = dt.datetime(day.year, day.month, day.day, hour, minute, tzinfo=ZoneInfo(zone))
            if start < when <= end:
                out.add(when.astimezone(dt.timezone.utc))
        day += dt.timedelta(days=1)
    for when in EXTRA_SLOTS:
        if start < when <= end:
            out.add(when.astimezone(dt.timezone.utc))
    return sorted(out)


def free_slots(taken, now=None):
    """Slots in the next LOOKAHEAD that no scheduled video fills yet, earliest first."""
    now = now or dt.datetime.now(dt.timezone.utc)
    taken = list(taken) + BOOKED
    return [s for s in slot_times(now + RENDER_TIME, now + LOOKAHEAD)
            if not any(abs(s - t) < SAME_SLOT for t in taken)]


def is_main(when):
    zone, hour, minute = MAIN_SLOT
    local = when.astimezone(ZoneInfo(zone))
    return (local.hour, local.minute) == (hour, minute)


def next_free_slot(taken, now=None):
    """The empty 2:00 PM slot of the next 24 hours if there is one, else the earliest empty slot,
    or None = the schedule is full."""
    slots = free_slots(taken, now)
    extra = [s for s in slots if any(s == e.astimezone(dt.timezone.utc) for e in EXTRA_SLOTS)]
    main = [s for s in slots if is_main(s)]
    return (extra or main or slots or [None])[0]


def still_ahead(when, now=None):
    """when, or None (= public now) if it has passed while the video was being made."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if when is None or when < now + MIN_LEAD:
        if when is not None:
            print("The booked slot has passed while the video was being made — public now.")
        return None
    return when
