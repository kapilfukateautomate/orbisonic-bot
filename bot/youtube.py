"""YouTube upload for Orbisonic.

Uses its OWN login (GOOGLE_REFRESH_TOKEN_YT, made by choosing the Orbisonic channel), separate
from the Drive login. A scheduled run uploads with a publish time (YouTube keeps the video
hidden until then and makes it public by itself); a run started by hand is public at once.
If YouTube forces a video to stay private (unaudited API project), the run page says so.

Nothing secret is ever printed.
"""

import datetime as dt
import os
import random
import time

import httplib2
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from . import quota
from .drive import TOKEN_URI, _granted_scopes

UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
CATEGORY = "24"                 # Entertainment: the closest YouTube category to satisfying, relaxing Shorts
EXPECTED_CHANNEL_ID = "UCc-J1Htfr7k4KPcYMuSE4vg"      # Orbisonic
PLAYLISTS = {"pendulum_wave": "Pendulums", "double_pendulum": "Pendulums", "harmonograph": "Pendulums",
             "spirograph": "Gears & Orbits", "fourier_draw": "Gears & Orbits",
             "planet_orbits": "Gears & Orbits", "times_table": "Number Patterns",
             "chaos_game": "Number Patterns", "sunflower": "Number Patterns", "recaman": "Number Patterns",
             "billiards": "Chance & Chaos", "lorenz": "3D", "torus_knot": "3D",
             "gear_bloom": "Satisfying Patterns"}

CHANNEL = {}
CHUNK_SIZE = 8 * 1024 * 1024
MAX_RETRIES = 10
RETRY_STATUS = {500, 502, 503, 504}
RETRY_ERRORS = (httplib2.HttpLib2Error, IOError, ConnectionError, TimeoutError)
LAST_STATUS = {}


def studio_link(video_id):
    return f"https://studio.youtube.com/video/{video_id}/edit"


def _client(name):
    """The YouTube login's app: Orbisonic's own Google Cloud project (NAME_YT) when it is set up,
    else the shared app."""
    own = os.environ.get(f"{name}_YT", "").strip()
    return own or os.environ[name].strip()


def connect():
    """YouTube API client. Stops if the token belongs to another channel (safety: never upload
    Orbisonic videos to the sister channel)."""
    creds = Credentials(token=None,
                        refresh_token=os.environ["GOOGLE_REFRESH_TOKEN_YT"].strip(),
                        client_id=_client("GOOGLE_CLIENT_ID"),
                        client_secret=_client("GOOGLE_CLIENT_SECRET"),
                        token_uri=TOKEN_URI, scopes=None)
    try:
        creds.refresh(Request())
    except RefreshError as err:
        raise SystemExit(f"Google refused the YouTube login ({err}). Check that "
                         "GOOGLE_REFRESH_TOKEN_YT was made with the same client ID/secret and "
                         "was not revoked.") from None
    granted = _granted_scopes(creds.token)
    print(f"YouTube token permissions: {granted or 'unknown'}")
    if granted and UPLOAD_SCOPE not in granted:
        raise SystemExit(f"GOOGLE_REFRESH_TOKEN_YT has no YouTube upload permission ({UPLOAD_SCOPE}).")
    service = build("youtube", "v3", credentials=creds, cache_discovery=False)
    items = _with_retries(lambda: service.channels().list(part="snippet", mine=True).execute(),
                          "Channel").get("items", [])
    quota.spend(1, "channels.list")
    if not items:
        raise SystemExit("This YouTube login has no channel.")
    global CHANNEL
    CHANNEL = {"id": items[0]["id"], "title": items[0]["snippet"]["title"]}
    print(f"Uploading to YouTube channel: {CHANNEL['title']} ({CHANNEL['id']})")
    if CHANNEL["id"] != EXPECTED_CHANNEL_ID:
        raise SystemExit(f"STOP: this YouTube login is for '{CHANNEL['title']}', not Orbisonic. "
                         "Make GOOGLE_REFRESH_TOKEN_YT again and choose the Orbisonic channel.")
    return service


def _with_retries(action, what, extra_status=()):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return action()
        except HttpError as err:
            if (err.resp.status not in RETRY_STATUS and err.resp.status not in extra_status) \
                    or attempt == MAX_RETRIES:
                raise
            problem = f"server error {err.resp.status}"
        except RETRY_ERRORS as err:
            if attempt == MAX_RETRIES:
                raise
            problem = f"network error ({type(err).__name__})"
        wait = min(60, 2 ** attempt) + random.random()
        print(f"{what}: {problem}, retrying in {wait:.0f}s (attempt {attempt}/{MAX_RETRIES})")
        time.sleep(wait)


def upload_video(service, mp4_path, pkg, publish_at=None):
    """Resumable upload. pkg = texts.package(). Returns the new video ID."""
    body = {
        "snippet": {"title": pkg["title"], "description": pkg["description"], "tags": pkg["tags"],
                    "categoryId": CATEGORY, "defaultLanguage": "en"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": False},     # code-drawn animation, not realistic media
    }
    if publish_at:
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = publish_at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    media = MediaFileUpload(mp4_path, mimetype="video/mp4", chunksize=CHUNK_SIZE, resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    when = f"goes public at {body['status']['publishAt']}" if publish_at else "public"
    print(f"Uploading to YouTube ({when}): {pkg['title']}")
    response = None
    while response is None:
        status, response = _with_retries(request.next_chunk, "YouTube upload")
        if status:
            print(f"  uploaded {int(status.progress() * 100)}%")
    video_id = response["id"]
    global LAST_STATUS
    LAST_STATUS = dict(response.get("status") or {}, requested_publish_at=body["status"].get("publishAt"))
    quota.spend(quota.COSTS["upload"], f"upload {video_id}")
    print(f"YouTube upload done: video ID {video_id}")
    return video_id


def visibility_note(video_id):
    st, link = LAST_STATUS, f"https://youtube.com/shorts/{video_id}"
    if st.get("privacyStatus") == "public":
        return f"🌍 **Public now** — [watch it]({link})"
    if st.get("requested_publish_at") and st.get("publishAt"):
        return f"🕒 **Goes public automatically at {st['requested_publish_at']} (UTC)** — [link]({link})"
    return ("⚠️ **YouTube kept this video PRIVATE** although the bot asked for public. Publish it in "
            f"YouTube Studio ([open it]({studio_link(video_id)})).")


def _find_playlist(service, title):
    token = None
    while True:
        resp = _with_retries(lambda: service.playlists().list(
            part="snippet", mine=True, maxResults=50, pageToken=token).execute(), "Playlist list")
        quota.spend(1, "playlists.list")
        for item in resp.get("items", []):
            if item["snippet"]["title"] == title:
                return item["id"]
        token = resp.get("nextPageToken")
        if not token:
            return None


def add_to_playlist(service, video_id, concept):
    title = PLAYLISTS.get(concept, "Simulations")
    playlist_id = _find_playlist(service, title)
    if not playlist_id:
        playlist_id = _with_retries(lambda: service.playlists().insert(part="snippet,status", body={
            "snippet": {"title": title, "defaultLanguage": "en",
                        "description": f"Orbisonic — {title.lower()}: physics you can hear."},
            "status": {"privacyStatus": "public"},
        }).execute(), "Playlist create")["id"]
        quota.spend(quota.COSTS["playlist_create"], "playlist create")
    _with_retries(lambda: service.playlistItems().insert(part="snippet", body={
        "snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}},
    }).execute(), "Playlist add", extra_status=(409,))
    quota.spend(quota.COSTS["playlist_insert"], f"playlist add {video_id}")
    return title


def _channel_video_ids(service, limit=20):
    items = _with_retries(lambda: service.channels().list(part="contentDetails", mine=True).execute(),
                          "Channel").get("items", [])
    quota.spend(1, "channels.list")
    if not items:
        return []
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    resp = _with_retries(lambda: service.playlistItems().list(
        part="contentDetails", playlistId=uploads, maxResults=min(50, limit)).execute(), "Uploads list")
    quota.spend(1, "playlistItems.list")
    return [i["contentDetails"]["videoId"] for i in resp.get("items", [])]


def scheduled_times(service):
    """Publish times of videos still waiting to go public (≈3 units)."""
    ids = _channel_video_ids(service)
    if not ids:
        return []
    resp = _with_retries(lambda: service.videos().list(part="status", id=",".join(ids)).execute(), "Video list")
    quota.spend(1, "videos.list")
    return [dt.datetime.fromisoformat(it["status"]["publishAt"].replace("Z", "+00:00"))
            for it in resp.get("items", [])
            if it["status"].get("privacyStatus") == "private" and it["status"].get("publishAt")]
