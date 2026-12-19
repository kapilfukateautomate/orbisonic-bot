"""Make ONE video from a recipe: simulate -> sound -> render MP4 (+ preview sheet), save to
Drive "Orbisonic/finished/" (when the Drive login is set up) and, with --upload, upload it to
the Orbisonic channel.

  python -m bot.make_video --concept spirograph             test video, never uploaded
  python -m bot.make_video --recipe recipes/queue/0008_spirograph.json --upload

Exit messages the daily run understands: "QUOTA: ..." (wait for tomorrow), "FULL: ..." (every
slot of the next 24 hours already has a video).
"""

import argparse
import json
import os
import random
import time

from . import recipes, render, sound, texts
from .sim import concepts

FPS = 60


def summary(text):
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def default_size():
    """Picture size: 1440x2560 (sharper on phones after YouTube's re-encode)."""
    return int(os.environ.get("VIDEO_W", 1440)), int(os.environ.get("VIDEO_H", 2560))


def has_drive():
    return all(os.environ.get(k, "").strip() for k in
               ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN_DRIVE"))


def produce(recipe, stem, out_dir, w, h):
    """Render the video. Returns (mp4_path, preview_path, meta_path)."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    mod = concepts.get(recipe["concept"])
    if getattr(mod, "FORMAT", "") == "script":          # the owner's brief patterns (bot/scripted/)
        from . import scripted
        mp4, preview, secs = scripted.run(mod.SCRIPT, mod.env(recipe), out_dir, stem)
        frames = mod.DURATION * FPS
    else:
        scene = concepts.build(recipe, w, h, FPS)
        wav = sound.make_wav(scene.events, scene.duration, os.path.join(out_dir, f"{stem}.wav"),
                             music=scene.music)
        print(f"Sound ready ({len(scene.events):,} sound events, {time.time() - t0:.0f}s).")
        mp4 = os.path.join(out_dir, f"{stem}.mp4")
        preview = os.path.join(out_dir, f"{stem}_preview.jpg")
        secs = render.render_video(scene, wav, mp4, w, h, preview_path=preview)
        os.remove(wav)
        frames = scene.n_frames
    pkg = texts.package(recipe)
    meta = os.path.join(out_dir, f"{stem}_metadata.txt")
    with open(meta, "w", encoding="utf-8") as fh:
        fh.write(f"TITLE: {pkg['title']}\n\nDESCRIPTION:\n{pkg['description']}\n\n"
                 f"TAGS: {', '.join(pkg['tags'])}\n\nRECIPE:\n{json.dumps(recipe, indent=2)}\n")
    size = os.path.getsize(mp4) / 1024 / 1024
    summary(f"## 🎬 {pkg['title']}\n\nConcept **{recipe['concept']}** · rendered in "
            f"**{secs / 60:.1f} min** ({secs / frames:.3f} s per frame) · {size:.1f} MB")
    return mp4, preview, meta


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--recipe", help="recipe JSON file")
    p.add_argument("--concept", help="make a fresh test recipe for this concept")
    p.add_argument("--out-dir", default="output")
    p.add_argument("--upload", action="store_true", help="upload to YouTube (daily run only)")
    p.add_argument("--seconds", type=float, default=0, help="shorter test video (0 = full length)")
    args = p.parse_args(argv)
    w, h = default_size()

    if args.recipe:
        recipe = recipes.load(args.recipe)
        stem = os.path.splitext(os.path.basename(args.recipe))[0]
    else:
        recipe = recipes.new(random.Random(), [], args.concept or None)
        stem = f"test_{recipe['concept']}_{recipe['seed']}"
    if args.seconds:
        recipe["duration_s"] = args.seconds

    service = folders = log = None
    if has_drive():
        from . import drive, uploadlog
        service = drive.connect()
        folders = drive.setup_folders(service)
        log = uploadlog.UploadLog(service, folders["root"])
        if args.upload:
            done_id = log.find(file=f"{stem}.mp4")
            if done_id:
                summary(f"✅ {stem} is already on YouTube ({done_id}) — nothing to do.")
                return "already_uploaded", done_id
    elif args.upload:
        raise SystemExit("The Drive login (GOOGLE_REFRESH_TOKEN_DRIVE) is not set up, so the bot "
                         "can't check the shared YouTube quota. See SETUP.md.")

    # Quota and slot are checked BEFORE the long render, so a full day costs no minutes.
    booked = None
    if args.upload:
        from . import quota, schedule, youtube
        if quota.own_project():
            print("YouTube: Orbisonic's own Google Cloud project (own 10,000 units a day; "
                  "the shared quota log is not used).")
        else:
            q = quota.load(service)
            ok, why = q.can_upload()
            if not ok:
                raise SystemExit(f"QUOTA: {why}")
        yt = youtube.connect()
        if os.environ.get("PUBLISH_SLOT") == schedule.AHEAD:
            booked = schedule.next_free_slot(youtube.scheduled_times(yt))
            if booked is None:
                raise SystemExit("FULL: every publish slot of the next 24 hours already has a video.")
            print(f"Booked publish slot: {booked.isoformat()}")

    # Re-use a finished video from an earlier run whose upload failed.
    mp4 = None
    if service:
        from . import drive
        old = drive.find_files_ending(service, folders["finished"], f"{stem}.mp4")
        if old and args.upload:
            os.makedirs(args.out_dir, exist_ok=True)
            mp4 = drive.download(service, old[0]["id"], os.path.join(args.out_dir, f"{stem}.mp4"))
            drive_id = old[0]["id"]
            print("Re-using the finished video from Drive (an earlier upload failed).")
    if mp4 is None:
        mp4, preview, meta = produce(recipe, stem, args.out_dir, w, h)
        drive_id = ""
        if service:
            from . import drive
            drive_id = drive.upload_id(service, mp4, folders["finished"], "video/mp4")
            drive.upload_id(service, meta, folders["finished"], "text/plain")
            summary(f"💾 Saved in Drive: Orbisonic/finished/{stem}.mp4 — "
                    f"https://drive.google.com/file/d/{drive_id}/view")
        else:
            summary("💾 Drive is not set up yet — download the video from this run's **Artifacts**.")

    if not args.upload:
        return "made", ""

    from . import quota, schedule, youtube
    pkg = texts.package(recipe)
    vid = youtube.upload_video(yt, mp4, pkg, publish_at=schedule.still_ahead(booked))
    if booked:
        schedule.BOOKED.append(booked)
    log.add("bot", f"{stem}.mp4", pkg["title"], vid, drive_id)
    try:
        playlist = youtube.add_to_playlist(yt, vid, recipe["concept"])
    except Exception as err:
        playlist = f"(not added: {str(err)[:120]})"
    quota.flush()
    summary(f"## ▶️ Uploaded to Orbisonic\n\n{youtube.visibility_note(vid)} · playlist **{playlist}** · "
            f"[YouTube Studio]({youtube.studio_link(vid)})")
    return "uploaded", vid


if __name__ == "__main__":
    main()
