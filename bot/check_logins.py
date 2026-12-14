"""Checks the Google logins WITHOUT uploading anything ("Check logins" workflow).

- YouTube: the token works and belongs to the Orbisonic channel (1 quota unit).
- Drive: the token works, the "Orbisonic" folder can be made, and the shared
  "the sister channel" quota log is reachable (read only).

Usage: python -m bot.check_logins
"""

import os

from . import make_video


def main():
    ok = True
    lines = ["## 🔑 Login check (nothing uploaded)"]
    if os.environ.get("GOOGLE_REFRESH_TOKEN_YT", "").strip():
        try:
            from . import youtube
            youtube.connect()
            lines.append(f"- ✅ YouTube: connected to **{youtube.CHANNEL['title']}** ({youtube.CHANNEL['id']})")
        except SystemExit as err:
            ok = False
            lines.append(f"- ❌ YouTube: {err}")
        except Exception as err:
            ok = False
            lines.append(f"- ❌ YouTube: {type(err).__name__}: {str(err)[:300]}")
    else:
        ok = False
        lines.append("- ⏳ YouTube: secret GOOGLE_REFRESH_TOKEN_YT not added yet")

    if make_video.has_drive():
        try:
            from . import drive, quota
            service = drive.connect()
            drive.setup_folders(service)
            lines.append("- ✅ Drive: connected; folder **Orbisonic** ready")
            log = quota.DriveLog(service)
            lines.append(f"- ✅ Shared quota log found — {log.status()}")
        except SystemExit as err:
            ok = False
            lines.append(f"- ❌ Drive: {err}")
        except Exception as err:
            ok = False
            lines.append(f"- ❌ Drive: {type(err).__name__}: {str(err)[:300]}")
    else:
        ok = False
        lines.append("- ⏳ Drive: secret GOOGLE_REFRESH_TOKEN_DRIVE not added yet")

    make_video.summary("\n".join(lines))
    if not ok:
        raise SystemExit("Some logins are not ready — see the summary.")


if __name__ == "__main__":
    main()
