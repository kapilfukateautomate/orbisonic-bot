"""The upload log: Google Drive "Orbisonic/upload-log.csv".

One line per YouTube upload: when, from where (bot / owner), which file, title, video ID.
It is used to never upload the same file twice. (The daily YouTube quota is guarded by
bot/quota.py and Drive "quota-log.json": max 3 bot videos a day + owner videos from what is left.)
"""

import csv
import datetime as dt
import io
import os
import tempfile

from googleapiclient.http import MediaIoBaseDownload

from . import drive

LOG_NAME = "upload-log.csv"
FIELDS = ["date_utc", "source", "file", "drive_file_id", "title", "video_id"]


class UploadLog:
    def __init__(self, service, root_folder_id):
        self.service, self.root = service, root_folder_id
        self.file_id, self.rows = None, []
        self.reload()

    def reload(self):
        found = [f for f in drive.list_files(self.service, self.root) if f["name"] == LOG_NAME]
        self.file_id = found[0]["id"] if found else None
        self.rows = []
        if self.file_id:
            buf = io.BytesIO()
            downloader = MediaIoBaseDownload(buf, self.service.files().get_media(fileId=self.file_id))
            done = False
            while not done:
                _, done = downloader.next_chunk(num_retries=3)
            self.rows = list(csv.DictReader(io.StringIO(buf.getvalue().decode("utf-8"))))

    def find(self, file=None, drive_file_id=None):
        """Return the logged video ID for this file (by Drive file ID or file name), else None."""
        for row in self.rows:
            if (drive_file_id and row.get("drive_file_id") == drive_file_id) or (file and row.get("file") == file):
                return row.get("video_id")
        return None

    def add(self, source, file, title, video_id, drive_file_id=""):
        """Append one line and save the CSV back to Drive."""
        self.reload()          # pick up lines written by another run in the meantime
        self.rows.append({"date_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                          "source": source, "file": file, "drive_file_id": drive_file_id,
                          "title": title, "video_id": video_id})
        path = os.path.join(tempfile.mkdtemp(), LOG_NAME)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
        if self.file_id:
            drive.update_file(self.service, self.file_id, path, "text/csv")
        else:
            self.file_id = drive.upload_id(self.service, path, self.root, "text/csv")
        print(f"Upload log updated ({len(self.rows)} uploads logged).")
