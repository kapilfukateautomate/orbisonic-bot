"""Drive storage cleanup (runs at the end of every video run).

Deletes PERMANENTLY (files.delete, skips the Drive Bin, so the space is freed at once):
- videos in "Orbisonic/finished/" that are CONFIRMED on YouTube (their video ID is in
  upload-log.csv) AND older than KEEP_DAYS (3) days;
- in finished/: the small _metadata.txt files older than SIDE_FILE_DAYS (30) days whose
  video is already gone (a video that still waits for upload keeps its files).

3 GB cap for the whole "Orbisonic" folder: from CLEAN_FROM (2.5 GB), more videos that are
confirmed on YouTube are deleted too, OLDEST FIRST and at any age, until the folder is under
CLEAN_TO (2 GB). Videos not uploaded yet and the logs are never deleted.

Usage: python -m bot.cleanup
"""

import datetime as dt
import os

from . import drive, uploadlog

KEEP_DAYS = 3
SIDE_FILE_DAYS = 30
GB = 1024 ** 3
DRIVE_LIMIT = 3 * GB            # cap for the "Orbisonic" folder
CLEAN_FROM = int(2.5 * GB)      # close to the cap: start freeing extra space here...
CLEAN_TO = 2 * GB               # ...and keep going until the folder is under this
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
SIDE_EXT = ("_metadata.txt", ".srt")
PROTECTED_NAMES = {"upload-log.csv", "quota-log.json", "seo-log.csv"}


def _age_days(created, now):
    return (now - dt.datetime.fromisoformat(created.replace("Z", "+00:00"))).total_seconds() / 86400


def _uploaded_ids(log):
    """Drive file IDs and file names that upload-log.csv confirms are on YouTube."""
    ids, names = {}, {}
    for row in log.rows:
        vid = (row.get("video_id") or "").strip()
        if not vid:
            continue
        if row.get("drive_file_id"):
            ids[row["drive_file_id"]] = vid
        if row.get("file"):
            names[row["file"]] = vid
    return ids, names


def _stem(name):
    for ext in SIDE_EXT + VIDEO_EXT:
        if name.lower().endswith(ext):
            return name[: -len(ext)]
    return os.path.splitext(name)[0]


def plan(files, log, now=None, side_files=False):
    """Return [(file, reason)] to delete from one folder's file list (pure logic, testable)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    ids, names = _uploaded_ids(log)
    video_stems = {_stem(f["name"]) for f in files if f["name"].lower().endswith(VIDEO_EXT)}
    out = []
    for f in files:
        name = f["name"]
        if name in PROTECTED_NAMES:
            continue
        age = _age_days(f["createdTime"], now)
        if name.lower().endswith(VIDEO_EXT):
            vid = ids.get(f["id"]) or names.get(name)
            if vid and age > KEEP_DAYS:
                out.append((f, f"on YouTube ({vid}), {age:.0f} days old"))
        elif side_files and name.endswith(SIDE_EXT) and age > SIDE_FILE_DAYS \
                and _stem(name) not in video_stems:
            out.append((f, f"note file of a removed video, {age:.0f} days old"))
    return out


def _size(f):
    return int(f.get("size") or 0)


def _mb(nbytes):
    return f"{nbytes / 1024 / 1024:,.1f} MB"


def _gb(nbytes):
    return f"{nbytes / GB:.2f} GB"


def plan_space(per_folder, log, total, already=()):
    """When the "Orbisonic" folder is close to its limit, return [(folder key, file,
    reason)] of MORE files to delete: videos confirmed on YouTube, oldest first and at any age,
    each with its _metadata.txt / .srt notes, until the folder is under CLEAN_TO.
    `already` = files the normal 3-day rule deletes anyway (counted as freed). Pure logic."""
    if total < CLEAN_FROM:
        return []
    ids, names = _uploaded_ids(log)
    gone = {f["id"] for f in already}
    remaining = total - sum(_size(f) for f in already)
    videos = []
    for key in ("finished",):
        for f in per_folder.get(key, []):
            if f["id"] in gone or not f["name"].lower().endswith(VIDEO_EXT):
                continue
            vid = ids.get(f["id"]) or names.get(f["name"])
            if vid:                       # only videos that are safely on YouTube
                videos.append((key, f, vid))
    videos.sort(key=lambda item: item[1]["createdTime"])
    notes = [f for f in per_folder.get("finished", [])
             if f["name"].endswith(SIDE_EXT) and f["id"] not in gone]
    out = []
    # Videos the 3-day rule deletes anyway: their notes go too (the owner wants them gone).
    gone_stems = {_stem(f["name"]) for f in already if f["name"].lower().endswith(VIDEO_EXT)}
    for note in notes:
        if _stem(note["name"]) in gone_stems:
            out.append(("finished", note, "note file of a deleted video"))
            remaining -= _size(note)
    notes = [n for n in notes if _stem(n["name"]) not in gone_stems]
    for key, f, vid in videos:
        if remaining <= CLEAN_TO:
            break
        out.append((key, f, f"size limit: on YouTube ({vid}), oldest first"))
        remaining -= _size(f)
        stem = _stem(f["name"])
        for note in notes:
            if _stem(note["name"]) == stem:
                out.append(("finished", note, "note file of a deleted video"))
                remaining -= _size(note)
    return out


def usage(service, folders):
    """Bytes used by every file in the project's Drive folders, plus each folder's file list."""
    per_folder = {}
    for key, folder_id in folders.items():
        try:
            per_folder[key] = drive.list_files(service, folder_id)
        except Exception as err:
            print(f"WARNING: could not list {key}/: {str(err)[:200]}")
            per_folder[key] = []
    return sum(_size(f) for files in per_folder.values() for f in files), per_folder


def run(service, folders, log=None):
    """Clean the two folders; returns (files deleted, bytes freed). Never raises."""
    log = log or uploadlog.UploadLog(service, folders["root"])
    total, per_folder = usage(service, folders)
    todo = []
    for key, side in (("finished", True),):
        todo += [(key, f, reason) for f, reason in plan(per_folder.get(key, []), log, side_files=side)]
    todo += plan_space(per_folder, log, total, already=[f for _, f, _ in todo])

    deleted, freed, lines = 0, 0, []
    for key, f, reason in todo:
        try:
            drive.delete_permanently(service, f["id"])
        except Exception as err:
            print(f"WARNING: could not delete {f['name']}: {str(err)[:200]}")
            continue
        deleted += 1
        freed += _size(f)
        lines.append(f"- 🗑️ {key}/{f['name']} ({_mb(_size(f))}) — {reason}")
        print(f"Deleted for good: {key}/{f['name']} ({_mb(_size(f))}) — {reason}")

    left = total - freed
    text = (f"## 🧹 Drive cleanup: freed {_mb(freed)}\n\n"
            f"Drive folder \"{drive.ROOT_NAME}\" now uses about **{_gb(left)} of "
            f"{_gb(DRIVE_LIMIT)}**. {deleted} file(s) permanently deleted (videos already on "
            f"YouTube and older than {KEEP_DAYS} days; near the limit also newer ones, oldest "
            "first). Videos not uploaded yet are always kept.")
    if left > DRIVE_LIMIT:
        biggest = sorted(((sum(_size(f) for f in files), key) for key, files in per_folder.items()),
                         reverse=True)[:3]
        detail = ", ".join(f"{key}/ {_gb(size)}" for size, key in biggest)
        print(f"::warning::Drive folder is still over {_gb(DRIVE_LIMIT)} ({_gb(left)}). "
              f"Biggest folders: {detail}. The bot never deletes videos that are not uploaded "
              "yet — remove some of those by hand.")
        text += (f"\n\n⚠️ **Still over {_gb(DRIVE_LIMIT)}** — biggest folders: {detail}. "
                 "Remove some videos that are not uploaded yet by hand.")
    if lines:
        text += "\n\n" + "\n".join(lines[:40]) + ("\n- …" if len(lines) > 40 else "")
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return deleted, freed


def main():
    service = drive.connect()
    run(service, drive.setup_folders(service))


if __name__ == "__main__":
    main()
