"""Patterns from the owner's own written designs (briefs, 19 Dec 2026). Each is a complete
stand-alone renderer (its own drawing, sound and ffmpeg encode at 720x1280, 60 fps), kept as
close to the brief as possible; the bot only sets a few environment variables per video.

run(script, env, out_dir, stem) makes <stem>.mp4 and <stem>_preview.jpg in out_dir.
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, env, out_dir, stem):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(HERE, script)
    full = dict(os.environ, NAME=stem, **{k: str(v) for k, v in env.items()})
    t0 = time.time()
    for args in (["preview"], []):
        subprocess.run([sys.executable, path, *args], cwd=out_dir, env=full, check=True)
    mp4 = os.path.join(out_dir, f"{stem}.mp4")
    if not os.path.isfile(mp4):
        raise SystemExit(f"{script} made no video")
    return mp4, os.path.join(out_dir, f"{stem}_preview.jpg"), time.time() - t0
