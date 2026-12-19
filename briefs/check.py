"""Checks a rendered brief video (run inside the brief's folder after the render).

  python ../check.py escape_1794     python ../check.py escape_2048

- the on-screen count only goes down, never below zero, and hits the brief's key numbers;
- the MP4 has the brief's size, frame rate, length and an AAC audio track;
- writes check.jpg: frames at the moments the brief asks to inspect.
"""

import json
import math
import subprocess
import sys

import cv2 as cv
import numpy as np


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,channels",
                          "-show_entries", "format=duration", "-of", "json", path],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def frames_at(path, times, size=(240, 427)):
    cap = cv.VideoCapture(path)
    tiles = []
    for t in times:
        cap.set(cv.CAP_PROP_POS_MSEC, t * 1000)
        ok, img = cap.read()
        assert ok, f"no frame at {t}s"
        img = cv.resize(img, size, interpolation=cv.INTER_AREA)
        cv.putText(img, f"{t:.2f}s", (8, 22), cv.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        tiles.append(img)
    cv.imwrite("check.jpg", np.hstack(tiles))


def check_counts(shown, fps, seconds, start, key):
    vals = [shown(f / fps) for f in range(int(seconds * fps))]
    assert vals[0] == start, vals[0]
    assert all(b <= a for a, b in zip(vals, vals[1:])), "the count went up"
    assert min(vals) >= 0, "the count went below zero"
    for t, want in key:
        got = shown(t)
        assert got == want, (t, got, want)
    print(f"count OK: {start:,} -> {vals[-1]}, only decreasing; key points {key}")


def main(brief):
    if brief == "escape_1794":
        ns = {"__name__": "brief"}
        sys.argv = ["render.py", "preview"]                 # (re)writes preview.jpg + the WAV only
        exec(open("render.py", encoding="utf-8").read(), ns)
        shown = lambda t: 1794 - math.floor(ns["state"](t)[0])  # noqa: E731  (as draw() shows it)
        check_counts(shown, 60, 20, 1794,
                     [(1.2, 1788), (3.3, 1720), (5.6, 1526), (8.3, 1317), (10.2, 1093), (13.0, 807),
                      (17.0, 1), (18.5, 1), (18.57, 0), (19.9, 0)])
        mp4, want = "Escape_1794.mp4", (720, 1280, "60/1", 20.0, 1200)
        frames_at(mp4, [0.2, 16.9, 16.98, 18.5, 18.56, 18.7, 19.5])
    else:
        sys.path.insert(0, ".")
        import rings
        shown = lambda t: rings.N - math.ceil(rings.state(t)[1])  # noqa: E731
        check_counts(shown, 60, 41, 2048, [(39.6, 0), (40.9, 0)])
        last_run = [c for c in rings.clears if c[3] > 1][-1]
        print(f"longest run: starts {last_run[0]:.2f}s, {last_run[1]:.2f}s long, {last_run[3]} rings")
        mp4, want = "Escape_2048.mp4", (720, 1280, "60/1", 41.0, 2460)
        frames_at(mp4, [0.8, 1.0, 1.5, 2.0, 32.5, 37.0, 38.5, 39.5, 40.0])
    info = probe(mp4)
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    dur = float(info["format"]["duration"])
    print("ffprobe:", json.dumps(info))
    assert (v["width"], v["height"], v["r_frame_rate"]) == want[:3], v
    assert v["codec_name"] == "h264" and a and a[0]["codec_name"] == "aac", info
    assert abs(dur - want[3]) < 0.25, dur
    assert abs(int(v.get("nb_frames", want[4])) - want[4]) <= 2, v.get("nb_frames")
    print(f"video OK: {v['width']}x{v['height']} {v['r_frame_rate']} fps, {dur:.2f}s, "
          f"{v.get('nb_frames')} frames, audio {a[0]['codec_name']} {a[0].get('channels')} ch")


if __name__ == "__main__":
    main(sys.argv[1])
