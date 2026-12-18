"""YouTube quota guard, SHARED with the sister channel bot.

Both bots use the same Google Cloud project, which gets 10,000 YouTube API units a day (the
day resets at midnight Pacific time). the sister channel keeps its count in Google Drive
"the sister channel/quota-log.json" and re-reads that file before each of its uploads. Orbisonic
writes every unit it spends into the SAME file as ordinary entries ("orbisonic: ..."), so
the sister channel always sees them. Orbisonic never changes the sister channel's counters
("bot_videos", "owner_videos") and never creates that folder.

Before an upload Orbisonic checks that, after the sister channel's own reservation for its daily
videos (same formula the sister channel uses), enough units are left for one Orbisonic video.

Usage: q = quota.load(drive_service)   (once per run; raises SystemExit("QUOTA: ...") if the log
       can't be found) · q.can_upload() · quota.spend(units, what) · quota.flush()
"""

import atexit
import datetime as dt
import io
import json
import os
import tempfile
from zoneinfo import ZoneInfo

from . import drive

LOG_NAME = "quota-log.json"
QUOTA_TZ = ZoneInfo("America/Los_Angeles")
DAILY_UNITS = 10_000
SAFETY_MARGIN = 400
# The sister channel's reservation, copied from its own quota guard. Owner, 18 Dec 2026: it now
# makes only 2 Shorts a day (2 x 2,255 units), so Orbisonic's 2 a day fit next to it:
# 10,000 - 400 - 4,510 = 5,090 spare for Orbisonic's 1,670 per video.
CB_BOT_VIDEOS_PER_DAY = 2
CB_BOT_VIDEO_UNITS = 2255
ORBISONIC_VIDEO_UNITS = 1600 + 50 + 20        # upload, playlist add, a few list calls
# 2 slots a day; the upload runs do not line up with the Pacific quota day, so one Pacific day
# can hold 3 of our uploads (the spare check above always keeps the sister channel's share).
ORBISONIC_VIDEOS_PER_DAY = 3
TAG = "orbisonic"

COSTS = {"upload": 1600, "thumbnail": 50, "playlist_insert": 50, "playlist_create": 50,
         "comment": 50, "update": 50, "search": 100, "list": 1}

_log = None


def own_project():
    """True when Orbisonic uploads through its OWN Google Cloud project (secrets
    GOOGLE_CLIENT_ID_YT / GOOGLE_CLIENT_SECRET_YT set): then it has its own 10,000 units a day and
    never touches the shared log. 18 Dec 2026: with the sister channel's 3 videos (~2,270 units
    each) the shared 10,000 had room for only ONE Orbisonic video a day, so the 4:30 AM upload
    was skipped."""
    return bool(os.environ.get("GOOGLE_CLIENT_ID_YT", "").strip()
                and os.environ.get("GOOGLE_CLIENT_SECRET_YT", "").strip())


def today():
    return dt.datetime.now(QUOTA_TZ).date().isoformat()


def fresh_day():
    return {"day": today(), "units": 0, "bot_videos": 0, "owner_videos": 0, "entries": []}


class SharedLog:
    """Pure logic on the log's data (testable without Drive)."""

    def __init__(self, data=None):
        self.data = data if data and data.get("day") == today() else fresh_day()
        self.pending = []

    @property
    def units(self):
        return int(self.data.get("units", 0)) + sum(u for u, _ in self.pending)

    def orbisonic_videos(self):
        return sum(1 for e in self.data.get("entries", []) if str(e.get("what", "")).startswith(f"{TAG}: upload"))

    def cb_reserved(self):
        left = max(0, CB_BOT_VIDEOS_PER_DAY - int(self.data.get("bot_videos", 0)))
        return left * CB_BOT_VIDEO_UNITS

    def spare(self):
        return DAILY_UNITS - SAFETY_MARGIN - self.units - self.cb_reserved()

    def can_upload(self):
        if self.orbisonic_videos() >= ORBISONIC_VIDEOS_PER_DAY:
            return False, f"today's {ORBISONIC_VIDEOS_PER_DAY} Orbisonic videos are already uploaded"
        if self.spare() < ORBISONIC_VIDEO_UNITS:
            return False, (f"not enough shared YouTube quota left today ({self.units:,} of "
                           f"{DAILY_UNITS:,} used, {self.cb_reserved():,} kept for the sister channel)")
        return True, ""

    def status(self):
        return (f"Shared YouTube quota today ({self.data['day']}, Pacific): {self.units:,} of "
                f"{DAILY_UNITS:,} units used · kept for the sister channel: {self.cb_reserved():,} · "
                f"Orbisonic videos today: {self.orbisonic_videos()} · spare: {max(0, self.spare()):,}")


class DriveLog(SharedLog):
    def __init__(self, service):
        self.service = service
        root = drive.find_folder_anywhere(service, drive.SHARED_QUOTA_FOLDER)
        if not root:
            raise SystemExit(f"QUOTA: Drive folder '{drive.SHARED_QUOTA_FOLDER}' not found — the Drive "
                             "login must be the Google account that holds the sister channel's files. "
                             "No upload today (the video stays in Drive and the recipe in the queue).")
        self.root = root
        self.file_id = None
        super().__init__(self._read())

    def _read(self):
        found = [f for f in drive.list_files(self.service, self.root) if f["name"] == LOG_NAME]
        self.file_id = found[0]["id"] if found else None
        if not self.file_id:
            return None
        buf = io.BytesIO(drive.read_bytes(self.service, self.file_id))
        try:
            return json.loads(buf.getvalue().decode("utf-8") or "{}")
        except ValueError:
            return None

    def reload(self):
        data = self._read()
        self.data = data if data and data.get("day") == today() else fresh_day()

    def flush(self):
        if not self.pending:
            return
        pending, self.pending = self.pending, []
        self.reload()                         # the sister channel may have written meanwhile
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        for units, what in pending:
            self.data["units"] = int(self.data.get("units", 0)) + units
            self.data.setdefault("entries", []).append({"utc": now, "units": units, "what": f"{TAG}: {what}"})
        self.data["entries"] = self.data["entries"][-300:]
        path = os.path.join(tempfile.mkdtemp(), LOG_NAME)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=1)
        if self.file_id:
            drive.update_file(self.service, self.file_id, path, "application/json")
        else:
            self.file_id = drive.upload_id(self.service, path, self.root, "application/json")


def load(service):
    global _log
    flush()
    _log = DriveLog(service)
    print(_log.status())
    return _log


def spend(units, what):
    """Count YouTube API units (no-op if this run has no quota log, e.g. tests)."""
    if _log is not None:
        _log.pending.append((units, what))


def flush():
    if _log is not None and hasattr(_log, "service"):
        try:
            _log.flush()
        except Exception as err:          # never fail a run because the log couldn't be saved
            print(f"WARNING: could not save the shared quota log: {str(err)[:200]}")


atexit.register(flush)
