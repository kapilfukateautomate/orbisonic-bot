"""Prints a link to every video in Drive "Orbisonic/finished/" (newest first).

Optional: DELETE_IDS = Drive file ids (comma or space separated) to move to the Drive Bin (the owner
can restore them for 30 days). Only videos inside "Orbisonic/finished/" are ever touched; any
other id is skipped.

Usage: python -m bot.drive_links
"""

import os
import re

from . import drive


def pick_deletions(files, ids_text):
    """(files to bin, ids skipped): only ids of videos in the finished folder are accepted."""
    wanted = [i for i in re.split(r"[\s,]+", ids_text or "") if i]
    by_id = {f["id"]: f for f in files}
    return [by_id[i] for i in dict.fromkeys(wanted) if i in by_id], [i for i in wanted if i not in by_id]


def main():
    service = drive.connect()
    folders = drive.setup_folders(service)
    files = [f for f in drive.list_files(service, folders["finished"]) if f["name"].lower().endswith(".mp4")]
    gone, skipped = pick_deletions(files, os.environ.get("DELETE_IDS", ""))
    for f in gone:
        service.files().update(fileId=f["id"], body={"trashed": True}).execute(num_retries=drive.RETRIES)
        print(f"Moved to the Drive Bin: {f['name']}")
    for i in skipped:
        print(f"Skipped (not a video in Orbisonic/finished): {i}")
    files = [f for f in files if f not in gone]
    files.sort(key=lambda f: f["createdTime"], reverse=True)
    lines = ["## Videos in Drive: Orbisonic/finished", ""]
    for f in files:
        size = int(f.get("size") or 0) / 1024 / 1024
        when = f["createdTime"][:16].replace("T", " ")
        lines.append(f"- [{f['name']}](https://drive.google.com/file/d/{f['id']}/view) ({size:.1f} MB, {when} UTC)")
    if not files:
        lines.append("(no videos)")
    text = "\n".join(lines)
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()
