import time
import wave

import numpy as np

from bot import render, sound
from bot.sim.scene import Event, FrameSpec, Wall


def test_painter_keeps_trails_and_returns_rgb():
    p = render.Painter(270, 480)
    a = FrameSpec(segments=np.array([[10, 10, 200, 300]]), seg_colors=np.array([[1.0, 0.2, 0.5]]))
    f1 = p.draw(a)
    f2 = p.draw(FrameSpec())
    assert f1.shape == (480, 270, 3) and f1.dtype == np.uint8
    assert f2[155, 105].sum() > p.bg[155, 105].sum() * 255 + 30     # line still there


def test_big_frame_is_fast_enough():
    p = render.Painter(270, 480)
    rng = np.random.default_rng(1)
    n = 8192
    spec = FrameSpec(segments=rng.uniform(0, 270, (n, 4)), seg_colors=rng.uniform(0, 1, (n, 3)),
                     seg_alpha=0.05, balls=rng.uniform(0, 270, (n, 2)), ball_colors=rng.uniform(0, 1, (n, 3)),
                     walls=[Wall(rng.uniform(0, 270, (50, 2)), (1, 0, 1), 3, 1, True)],
                     bursts=[(135, 240, 80, 1.0)], question="Q", counter="8,192 balls")
    p.draw(spec)
    t = time.time()
    p.draw(spec)
    assert time.time() - t < 0.5


def test_trail_dim_wipes():
    p = render.Painter(100, 100)
    p.draw(FrameSpec(segments=np.array([[0, 0, 99, 99]]), seg_colors=np.array([[1, 1, 1.0]])))
    assert p.trail.max() > 0
    p.draw(FrameSpec(trail_dim=0.0))
    assert p.trail.max() == 0


def test_thousands_of_simultaneous_notes_do_not_clip():
    events = [Event(1.0, "note", (i % 25) / 24, (i % 100) / 99, 1.0) for i in range(8192)]
    events += [Event(2.0, "meet", 0, 0.5, 1.0, 1), Event(4.0, "burst", 0, 0.5, 1.0)]
    music = {"sections": [(0, 2, 0, 0.2), (2, 4, 1, 0.6), (4, 6, 2, 1.0)], "seed": 3}
    out = sound.mix(sorted(events), 6.0, music=music)
    assert out.shape == (6 * sound.SR, 2)
    assert np.isfinite(out).all() and np.abs(out).max() <= 1.0
    assert np.abs(out[int(1.05 * sound.SR)]).max() > 0.01


def test_silence_without_events(tmp_path):
    path = sound.make_wav([], 1.5, str(tmp_path / "s.wav"))
    with wave.open(path) as wf:
        assert wf.getnchannels() == 2 and wf.getframerate() == sound.SR
        data = np.frombuffer(wf.readframes(wf.getnframes()), "<i2")
    assert np.abs(data).max() == 0


def test_notes_are_always_chord_tones():
    song = sound.Song({"sections": [(0, 5, 0, 0)], "seed": 4})
    for k in range(4):
        root, shape = song.chord(k)
        allowed = {(root + x) % 12 for x in shape}
        for p in np.linspace(0, 1, 50):
            assert song.note_semis(p, k) % 12 in allowed


def test_bloom_keeps_colour_in_dense_webs():
    p = render.Painter(120, 120)
    for _ in range(200):                                       # 200 frames of red lines on one spot
        img = p.draw(FrameSpec(segments=np.array([[0, 60, 119, 60]], float),
                               seg_colors=np.array([[1.0, 0.1, 0.1]]), seg_alpha=0.2))
    assert p.trail[60, 60, 0] > 20                             # far brighter than "white" in HDR
    r, g, b = img[60, 60].astype(int)
    assert r > 200 and r - g > 60                              # still red, not flat white


def test_coloured_burst_is_tinted():
    p = render.Painter(200, 200)
    img = p.draw(FrameSpec(bursts=[(100, 100, 120, 1.0, (0.1, 0.4, 1.0))]))
    r, g, b = img[100, 100].astype(int)
    assert b > r + 30


def test_picture_defaults_are_sharp_and_bright(monkeypatch):
    from bot import make_video, render
    monkeypatch.delenv("VIDEO_W", raising=False)
    monkeypatch.delenv("VIDEO_H", raising=False)
    assert make_video.default_size() == (1440, 2560)
    assert render.EXPOSURE >= 1.6
    assert render.ENCODE_CRF == "17"


def test_piano_is_the_default_and_never_silent():
    music = {"sections": [(0, 4, 0, 0.0), (4, 8, 1, 0.5), (8, 10, 2, 1.0)], "seed": 5}
    assert sound.Song(music).style == "piano"
    out = sound.mix([Event(9.0, "burst", 0, 0.5, 1.0)], 10.0, music=music)
    rms = [np.sqrt((out[int(s * sound.SR):int((s + 1) * sound.SR)] ** 2).mean()) for s in range(1, 10)]
    assert min(rms) > 0.005 and np.abs(out).max() <= 1.0


def test_piano_without_song_plan_is_silent():
    out = sound.mix([], 2.0, music={"style": "piano"})
    assert np.abs(out).max() == 0


def test_piano_marks_the_finale_burst_with_a_chord():
    music = {"sections": [(0, 4, 0, 0.5), (4, 9, 1, 0.5), (9, 10, 2, 1.0)], "seed": 3}
    quiet = sound.mix([], 10.0, music=music)
    lifted = sound.mix([Event(5.2, "burst", 0, 0.5, 1.0)], 10.0, music=music)
    win = slice(int(5.2 * sound.SR), int(6.2 * sound.SR))
    assert np.sqrt((lifted[win] ** 2).mean()) > 1.3 * np.sqrt((quiet[win] ** 2).mean())


def _dense_disc(cap):
    """A disc packed with bright crossing lines, like a finished 400-petal bloom."""
    from bot.sim.scene import Stroke
    rng = np.random.default_rng(1)
    strokes = []
    for _ in range(900):
        a, b = rng.uniform(0, 2 * np.pi, 2)
        strokes.append(Stroke(np.array([[100 + 80 * np.cos(a), 100 + 80 * np.sin(a)],
                                        [100 + 80 * np.cos(b), 100 + 80 * np.sin(b)]]),
                              (0.55, 0.9, 1.0), 1.0, 0.9))
    return render.Painter(200, 200).draw(FrameSpec(strokes=strokes, trail_dim=0.0, glow_cap=cap))


def test_glow_cap_stops_dense_drawings_turning_white():
    peak = _dense_disc(0.5)[60:140, 60:140].max(axis=2).astype(int)
    assert (peak >= 250).mean() < 0.05                        # not clipped flat: the lace stays visible
    assert np.percentile(peak, 90) > 180                      # still bright


def test_glow_cap_off_by_default_keeps_old_look():
    assert FrameSpec().glow_cap == 0.0
    peak = _dense_disc(0.0)[60:140, 60:140].max(axis=2).astype(int)
    assert (peak >= 250).mean() > 0.3                         # reproduces the old clipped white-out


def test_piano_bars_never_ring_into_the_home_chord_ending():
    music = {"sections": [(0, 10, 0, 0.5), (10, 37, 1, 0.8), (37, 40, 2, 1.0)], "seed": 2}
    song = sound.Song(music)
    home = song.chord(0, last=True)
    for t0, t1, chord in sound._piano_bars(song, 40.0):
        if t1 > song.ending() + 1e-6:
            assert t0 >= song.ending() - 1e-6 and chord == home     # only the home chord after the end
