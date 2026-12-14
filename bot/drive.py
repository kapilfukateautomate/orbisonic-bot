"""Small helpers for Google Drive.

Credentials come from environment variables (GitHub Actions secrets).
Nothing secret is ever printed.
"""

import datetime as dt
import os

import requests
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

TOKEN_URI = "https://oauth2.googleapis.com/token"
TOKENINFO_URI = "https://oauth2.googleapis.com/tokeninfo"
FOLDER_MIME = "application/vnd.google-apps.folder"
# Every Drive call is retried (with growing waits) on network hiccups: a run that searched
# footage for 15 minutes once crashed because Drive dropped the idle connection (SSL EOF).
RETRIES = 4
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"

ROOT_NAME = "Orbisonic"
SUBFOLDERS = ["temp", "finished"]
# The YouTube quota log is shared with the sister channel's bot (same Google Cloud project).
# Its Drive folder name is kept in the SHARED_QUOTA_FOLDER repo secret (private details).
SHARED_QUOTA_FOLDER = os.environ.get("SHARED_QUOTA_FOLDER", "").strip() or "shared-quota"


def connect():
    """Return a Drive API client using the Drive refresh token."""
    # scopes=None: no scope list is sent when refreshing, so Google simply gives back
    # whatever the token was approved for (asking for scopes = "invalid_scope" errors).
    # This uses ONLY the Drive token. YouTube (later phases) will use its own token,
    # GOOGLE_REFRESH_TOKEN_YT, in a separate module — the two are never mixed.
    creds = Credentials(
        token=None,
        refresh_token=os.environ["GOOGLE_REFRESH_TOKEN_DRIVE"].strip(),
        client_id=os.environ["GOOGLE_CLIENT_ID"].strip(),
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"].strip(),
        token_uri=TOKEN_URI,
        scopes=None,
    )
    try:
        creds.refresh(Request())
    except RefreshError as err:
        raise SystemExit(
            "Google refused the Drive login (" + str(err) + ").\n"
            "Check that GOOGLE_REFRESH_TOKEN_DRIVE was made with the SAME client ID/secret "
            "as GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET, and that it was not revoked."
        ) from None

    # Scope names are not secret; printing them helps spot a mixed-up token.
    granted = _granted_scopes(creds.token)
    print(f"Drive token permissions: {granted or 'unknown'}")
    if granted and DRIVE_SCOPE not in granted:
        raise SystemExit(
            "GOOGLE_REFRESH_TOKEN_DRIVE does not have Google Drive permission.\n"
            "Maybe the YouTube token was pasted into the Drive secret by mistake? "
            f"It needs: {DRIVE_SCOPE}"
        )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _granted_scopes(access_token):
    """Ask Google which permissions this access token has (empty list if unknown)."""
    try:
        resp = requests.post(TOKENINFO_URI, data={"access_token": access_token}, timeout=30)
        return sorted(resp.json().get("scope", "").split())
    except Exception:
        return []


def _escape(name):
    return name.replace("\\", "\\\\").replace("'", "\\'")


def find_or_create_folder(service, name, parent_id=None):
    """Find a folder by name (inside parent_id, or anywhere in My Drive). Create it if missing."""
    query = f"name = '{_escape(name)}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    query += f" and '{parent_id}' in parents" if parent_id else " and 'root' in parents"
    found = service.files().list(q=query, fields="files(id, name)", pageSize=1).execute(num_retries=RETRIES)
    if found["files"]:
        return found["files"][0]["id"]

    body = {"name": name, "mimeType": FOLDER_MIME}
    if parent_id:
        body["parents"] = [parent_id]
    print(f"Creating Drive folder: {name}")
    return service.files().create(body=body, fields="id").execute(num_retries=RETRIES)["id"]


def find_folder(service, name, parent_id):
    """Find a folder by name inside parent_id WITHOUT creating it. Returns id or None."""
    query = (f"name = '{_escape(name)}' and mimeType = '{FOLDER_MIME}' and trashed = false"
             f" and '{parent_id}' in parents")
    found = service.files().list(q=query, fields="files(id)", pageSize=1).execute(num_retries=RETRIES)
    return found["files"][0]["id"] if found["files"] else None


def setup_folders(service):
    """Make sure 'Orbisonic' and its subfolders exist. Returns {name: id}."""
    root_id = find_or_create_folder(service, ROOT_NAME)
    folders = {"root": root_id}
    for sub in SUBFOLDERS:
        folders[sub] = find_or_create_folder(service, sub, root_id)
    return folders


def list_files(service, folder_id):
    """List all (non-folder) files inside a folder."""
    files, page_token = [], None
    while True:
        result = service.files().list(
            q=f"'{folder_id}' in parents and trashed = false and mimeType != '{FOLDER_MIME}'",
            fields="nextPageToken, files(id, name, mimeType, size, createdTime)",
            pageSize=200,
            pageToken=page_token,
        ).execute(num_retries=RETRIES)
        files.extend(result["files"])
        page_token = result.get("nextPageToken")
        if not page_token:
            return files


def download(service, file_id, dest_path):
    """Download a Drive file to dest_path."""
    request = service.files().get_media(fileId=file_id)
    with open(dest_path, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request, chunksize=10 * 1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk(num_retries=3)
    return dest_path


def upload(service, local_path, folder_id, mime_type, name=None):
    """Upload a local file into a Drive folder. Returns the file's web link."""
    body = {"name": name or os.path.basename(local_path), "parents": [folder_id]}
    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
    created = service.files().create(body=body, media_body=media, fields="id, webViewLink").execute(num_retries=RETRIES)
    return created["webViewLink"]


def empty_folder(service, folder_id):
    """Delete everything inside a folder (used for temp/)."""
    for f in list_files(service, folder_id):
        service.files().delete(fileId=f["id"]).execute(num_retries=RETRIES)


def delete_permanently(service, file_id):
    """Delete a file for good (files.delete skips the Drive Bin, so the space is freed now).
    Only bot/cleanup.py uses this, and only for videos already confirmed on YouTube."""
    service.files().delete(fileId=file_id).execute(num_retries=RETRIES)


def find_files_ending(service, folder_id, suffix):
    """Files in a folder whose name ends with `suffix`, newest first."""
    files = [f for f in list_files(service, folder_id) if f["name"].endswith(suffix)]
    return sorted(files, key=lambda f: f["createdTime"], reverse=True)


def update_file(service, file_id, local_path, mime_type):
    """Replace the content of an existing Drive file (keeps its link)."""
    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=False)
    service.files().update(fileId=file_id, media_body=media).execute(num_retries=RETRIES)


def upload_id(service, local_path, folder_id, mime_type, name=None):
    """Like upload(), but returns the new file's ID."""
    body = {"name": name or os.path.basename(local_path), "parents": [folder_id]}
    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
    return service.files().create(body=body, media_body=media, fields="id").execute(num_retries=RETRIES)["id"]


def move(service, file_id, new_parent_id):
    """Move a file into another folder."""
    info = service.files().get(fileId=file_id, fields="parents").execute(num_retries=RETRIES)
    service.files().update(fileId=file_id, addParents=new_parent_id,
                           removeParents=",".join(info.get("parents", [])),
                           fields="id").execute(num_retries=RETRIES)


def find_folder_anywhere(service, name):
    """A folder with this name at the top of My Drive, WITHOUT creating it. Returns id or None."""
    query = f"name = '{_escape(name)}' and mimeType = '{FOLDER_MIME}' and trashed = false and 'root' in parents"
    found = service.files().list(q=query, fields="files(id)", pageSize=1).execute(num_retries=RETRIES)
    return found["files"][0]["id"] if found["files"] else None


def read_bytes(service, file_id):
    """Download a (small) Drive file into memory."""
    import io
    buf = io.BytesIO()
    downloader = MediaIoBaseDownload(buf, service.files().get_media(fileId=file_id))
    done = False
    while not done:
        _, done = downloader.next_chunk(num_retries=3)
    return buf.getvalue()
