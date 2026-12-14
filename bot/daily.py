"""The daily run ("Daily Short" workflow): tops up the recipe queue, makes the next video and
uploads it to Orbisonic, then moves its recipe to recipes/done/ with the video ID.

- Not enough shared quota today / every slot of the next 24 hours already filled: stops
  calmly (no failure); the recipe waits.
- Render or upload failure: the recipe stays in the queue; a finished video stays in Drive and
  the next run only retries the upload.

Usage: python -m bot.daily
"""

import os

from . import make_video, recipes


def main():
    made = recipes.top_up(7)
    if made:
        print(f"Added {len(made)} new recipe(s) to the queue.")
    path = recipes.pick()
    if not path:
        raise SystemExit("The recipe queue is empty.")
    print(f"Today's recipe: {os.path.basename(path)}")
    try:
        status, vid = make_video.main(["--recipe", path, "--out-dir", "output", "--upload"])
    except SystemExit as err:
        msg = str(err)
        if msg.startswith(("QUOTA:", "FULL:")):
            make_video.summary(f"⏸️ No upload this run: {msg.split(':', 1)[1].strip()}")
            return
        raise
    recipes.done(path, vid)
    make_video.summary(f"✅ {os.path.basename(path)} moved to recipes/done/ ({status}).")


if __name__ == "__main__":
    main()
