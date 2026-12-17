"""Makes the soundtrack from a Scene's events. Every sound is synthesised here.

It plays like a short song:
- KEY + CHORD PROGRESSION are picked from the scene's seed (e.g. vi-IV-I-V). Each section of
  the video (one round of balls) sits on one chord; the final burst lands on the home chord.
- note  : a soft bell/pluck. Its pitch 0..1 picks a note OF THE CURRENT CHORD across three
          octaves, so thousands of hits always sound in tune; panned by x.
- pad   : a warm held chord under every section that swells as the section goes on and gets
          bigger section by section (rising tension).
- riser : noise + a rising sweep in the ~0.9 s before every meeting...
- meet  : ...then a deep drop (sub boom + the next chord's root) when all balls arrive.
- burst : the final climax: big boom, shimmer and the home chord.

STYLE "neon" (the default from 8 Dec 2026, from the sound research): EVERY MOVE MAKES A SOUND.
- each build note is a soft marimba (partials 1:4:10) on a major-pentatonic scale (no clashes),
  panned by x, and the scale climbs ~6 semitones over the build (a sense of progress);
- one calm held pad (root, fifth, ninth: never changes, so no note can clash with it) that
  swells with the build;
- from 14 Dec 2026 (owner) every video: no music, no pad; "chime" = a step changes: one soft
  warm water drop (pitch climbs step by step); "tick" = a small move: a tiny quiet drop;
  melody notes are drops too. NEVER glass dings, bells or wooden ticks again ("very hard to
  listen");
- "rush" and "burst" are silent: no whoosh, no bell at the payoff or the end.
STYLE "piano" (the previous default, owner's choice for the satisfying format): calm piano + soft
pads, chords I V vi IV every PIANO_BAR seconds, a pentatonic melody that gets busier as the
video builds, the scene's notes as soft piano notes, no risers or booms, and a rolled home
chord at the ending.
STYLE "organ" (the older default, owner's choice: simple, calm, space-film feel): a slow church-organ
chord that changes every ORGAN_BAR seconds (minor i-VI-III-VII), a soft repeating arpeggio on top
that grows with the video, the scene's own notes as quiet chimes, no risers, and the ending is a
big organ chord instead of a boom. Our own simple music, not any film's melody.
STYLE "pulse": the older punchy mix (risers, sub drops, bright plucks).

Thousands of notes at the same moment don't clip: notes in the same 10 ms slot share
(1 + log2(count)) worth of loudness instead of count. Each note pitch is placed as an impulse
train and convolved with its waveform (FFT), so 10,000+ notes stay fast. A short synthetic
reverb and a soft limiter finish the mix.
"""

import math
import wave
from functools import lru_cache

import numpy as np

SR = 48000
LOW_HZ = 196.0              # G3: the lowest pluck note before transposing into the key
KEYS = [0, 2, 3, 5, 7, -2]  # semitones from G3
MAJOR, MINOR = (0, 4, 7), (0, 3, 7)
PROGRESSIONS = [            # (root semitone above the key, chord shape)
    [(9, MINOR), (5, MAJOR), (0, MAJOR), (7, MAJOR)],      # vi  IV  I   V
    [(0, MAJOR), (7, MAJOR), (9, MINOR), (5, MAJOR)],      # I   V   vi  IV
    [(0, MINOR), (8, MAJOR), (3, MAJOR), (10, MAJOR)],     # i   VI  III VII
    [(0, MINOR), (5, MINOR), (8, MAJOR), (7, MAJOR)],      # i   iv  VI  V
]
HOME = {0: (0, MAJOR), 1: (0, MAJOR), 2: (0, MINOR), 3: (0, MINOR)}
ORGAN_BAR = 4.8             # seconds per chord in the organ style
ORGAN_STEP = 0.3            # arpeggio: one note every 0.3 s
ORGAN_KEYS = [-2, 0, 2, 3]  # F, G, A, Bb minor: low and calm
PIANO_BAR = 4.0             # seconds per chord in the piano style
PIANO_KEYS = [0, 2, 5, 7]   # G, A, C, D major (from G3)
PENTA = (0, 2, 4, 7, 9)     # major pentatonic: every note sounds calm
NEON_KEYS = [7, 5, 9, 2]    # D4, C4, E4, A3 (semitones above G3)
NEON_STEPS = 12             # pitch 0..1 spans 13 pentatonic steps (~2.6 octaves)
NEON_CLIMB = 3              # the scale climbs 3 pentatonic steps (~6 semitones) over the build
STEP_DROP = 0.10            # a step's water drop
MOVE_DROP = 0.03            # a small move's drop: much quieter than a step


class Song:
    def __init__(self, music):
        music = music or {}
        seed = int(music.get("seed", 1))
        self.seed = seed
        self.style = music.get("style", "piano")
        self.kit = music.get("kit", "drop") if music.get("kit", "drop") in KITS else "drop"
        self.rush = float(music.get("rush", 0.0))
        self.complete = float(music.get("complete", 0.0))
        if self.style == "neon":
            self.key = NEON_KEYS[seed % len(NEON_KEYS)]
            self.prog_id = 1
        elif self.style == "piano":
            self.key = PIANO_KEYS[seed % len(PIANO_KEYS)]
            self.prog_id = 1                                   # I V vi IV
        elif self.style == "organ":
            self.key = ORGAN_KEYS[seed % len(ORGAN_KEYS)]
            self.prog_id = 2                                   # i VI III VII
        else:
            self.key = KEYS[seed % len(KEYS)]
            self.prog_id = (seed // len(KEYS)) % len(PROGRESSIONS)
        self.prog = PROGRESSIONS[self.prog_id]
        self.sections = sorted(music.get("sections") or [])

    def chord(self, k, last=False):
        root, shape = HOME[self.prog_id] if last else self.prog[k % len(self.prog)]
        return self.key + root, shape

    def chord_at(self, t):
        """Chord index playing at time t (from the sections), and whether it is the ending."""
        for i, (t0, t1, k, _level) in enumerate(self.sections):
            if t0 <= t < t1:
                last = i == len(self.sections) - 1
                if self.style in ("organ", "piano") and not last:
                    bar = ORGAN_BAR if self.style == "organ" else PIANO_BAR
                    return int(t / bar), False
                return k, last
        if self.sections and t >= self.sections[-1][1]:
            return self.sections[-1][2], True
        return 0, False

    def level_at(self, t):
        for t0, t1, _k, level in self.sections:
            if t0 <= t < t1:
                return level
        return 1.0 if self.sections and t >= self.sections[-1][1] else 0.0

    def ending(self):
        return self.sections[-1][0] if self.sections else 1e9

    def note_semis(self, pitch, k, last=False):
        """pitch 0..1 -> a chord tone over three octaves (semitones above LOW_HZ)."""
        root, shape = self.chord(k, last)
        tones = [root + s + 12 * o for o in range(3) for s in shape] + [root + 36]
        tones = sorted(tones)
        return tones[min(len(tones) - 1, int(pitch * len(tones)))]


def _hz(semis):
    return LOW_HZ * 2 ** (semis / 12)


def _note_wave(freq, sr=SR, length=1.1):
    t = np.arange(int(sr * length)) / sr
    env = np.minimum(t / 0.004, 1.0)
    wav = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.2)
           + 0.35 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 6.0)
           + 0.12 * np.sin(2 * np.pi * freq * 4.17 * t) * np.exp(-t * 11.0))
    return wav * env * 0.5


def _drop_wave(root_hz, strength, sr=SR):
    """The meeting: a sub boom that falls in pitch + the next chord's root, deep and round."""
    t = np.arange(int(sr * 2.4)) / sr
    f = 38 + 34 * np.exp(-t * 6)
    boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 2.2) * (0.9 + 0.6 * strength)
    tone = (np.sin(2 * np.pi * root_hz * t) + 0.5 * np.sin(2 * np.pi * root_hz * 2 * t)
            + 0.25 * np.sin(2 * np.pi * root_hz * 3 * t)) * np.exp(-t * 1.9) * 0.6
    return (boom + tone) * np.minimum(t / 0.006, 1.0)


def _burst_wave(chord_hz, sr=SR, seed=5):
    rng = np.random.default_rng(seed)
    t = np.arange(int(sr * 4.5)) / sr
    f = 34 + 40 * np.exp(-t * 4)
    boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 1.1) * 1.3
    shimmer = rng.normal(0, 1, len(t))
    shimmer = (shimmer - np.convolve(shimmer, np.ones(4) / 4, mode="same")) * np.exp(-t * 1.4) * 0.25
    chord = sum(np.sin(2 * np.pi * f * t) for f in chord_hz) * np.exp(-t * 0.9) * 0.2
    return (boom + shimmer + chord) * np.minimum(t / 0.02, 1.0)


def _riser_wave(length, strength, sr=SR, seed=11):
    """Noise that opens up + a sweep that climbs, ending right on the meeting."""
    rng = np.random.default_rng(seed)
    n = int(sr * length)
    p = np.arange(n) / n
    noise = rng.normal(0, 1, n)
    hi = noise - np.convolve(noise, np.ones(6) / 6, mode="same")
    sweep_f = 220 * 2 ** (p * 2.3)
    sweep = np.sin(2 * np.pi * np.cumsum(sweep_f) / sr)
    env = p ** 2.2 * (0.35 + 0.65 * strength)
    env[-int(sr * 0.008):] *= np.linspace(1, 0, int(sr * 0.008))
    return (hi * 0.10 + sweep * 0.14) * env


def _pad(song, n, sr=SR):
    """A held chord per section, swelling within the section and growing section by section."""
    out = np.zeros(n)
    for i, (t0, t1, k, level) in enumerate(song.sections):
        last = i == len(song.sections) - 1
        a, b = int(t0 * sr), min(n, int(t1 * sr) + int(0.25 * sr))
        if b - a < 10:
            continue
        t = np.arange(b - a) / sr
        span = max(t1 - t0, 0.1)
        root, shape = song.chord(k, last)
        wav = np.zeros(b - a)
        for s in shape:
            hz = _hz(root + s - 12)
            for det in (-0.003, 0.003):
                wav += np.sin(2 * np.pi * hz * (1 + det) * t) + 0.3 * np.sin(2 * np.pi * hz * 2 * (1 + det) * t)
        grow = (0.2 + 0.8 * np.clip(t / span, 0, 1) ** 1.6) if not last else np.exp(-t / 2.5)
        env = grow * (0.25 + 0.75 * level)
        env *= np.minimum(t / 0.12, 1) * np.clip((b - a - np.arange(b - a)) / (0.25 * sr), 0, 1)
        out[a:b] += wav * env * 0.035
    return out


ORGAN_STOPS = ((1, 1.0), (2, 0.55), (3, 0.28), (4, 0.22), (6, 0.08), (8, 0.06))


def _organ_tone(hz, t):
    return sum(w * np.sin(2 * np.pi * hz * m * t) for m, w in ORGAN_STOPS)


def _organ(song, n, sr=SR):
    """Held organ chords (one per bar), a low pedal note, and a soft arpeggio that grows."""
    out = np.zeros(n)
    if not song.sections:                      # no song plan given: stay silent
        return out
    end = min(song.ending(), n / sr)
    bar = 0
    while bar * ORGAN_BAR < end:
        t0, t1 = bar * ORGAN_BAR, min((bar + 1) * ORGAN_BAR, end)
        a, b = int(t0 * sr), min(n, int((t1 + 0.6) * sr))
        t = np.arange(b - a) / sr
        root, shape = song.chord(bar)
        wav = _organ_tone(_hz(root - 24), t) * 0.8                     # pedal
        for s in shape:
            wav += _organ_tone(_hz(root + s - 12), t) * 0.55
        lvl = 0.35 + 0.65 * song.level_at(t0 + 0.01)
        env = np.minimum(t / 0.9, 1) * np.clip((b - a - np.arange(b - a)) / (0.6 * sr), 0, 1)
        out[a:b] += wav * env * lvl * 0.03
        # arpeggio: root, fifth, octave, tenth, twelfth, tenth, octave, fifth (starts after 2 s)
        third = shape[1]
        pattern = (0, 7, 12, 12 + third, 19, 12 + third, 12, 7)
        tt = t0
        j = 0
        while tt < t1 - 1e-6:
            if tt >= 2.0:
                lvl_a = 0.1 + 0.9 * song.level_at(tt) ** 0.8
                k = np.arange(int(1.2 * sr)) / sr
                note = (np.sin(2 * np.pi * _hz(root + pattern[j % 8]) * k)
                        + 0.35 * np.sin(2 * np.pi * _hz(root + pattern[j % 8]) * 2 * k))
                note *= np.minimum(k / 0.012, 1) * np.exp(-k * 2.6)
                _place(out, int(tt * sr), note * lvl_a * 0.05)
            tt += ORGAN_STEP
            j += 1
        bar += 1
    # the ending: one big home chord on the full organ, fading slowly
    a = int(song.ending() * sr)
    if a < n:
        t = np.arange(n - a) / sr
        root, shape = song.chord(0, last=True)
        wav = _organ_tone(_hz(root - 24), t) * 0.9 + _organ_tone(_hz(root - 12), t) * 0.6
        for s in shape:
            wav += _organ_tone(_hz(root + s), t) * 0.45
        out[a:] += wav * np.minimum(t / 0.5, 1) * np.exp(-t / 3.5) * 0.04
    return out


def _piano_tone(hz, sr=SR, length=3.0, vel=1.0):
    t = np.arange(int(sr * length)) / sr
    wav = np.zeros_like(t)
    for m, w in ((1, 1.0), (2, 0.45), (3, 0.18), (4, 0.1), (5, 0.05)):
        f = hz * m * (1 + 0.0004 * m * m)                 # slight piano stretch
        wav += w * np.sin(2 * np.pi * f * t) * np.exp(-t * (0.9 + 0.7 * m))
    return wav * np.minimum(t / 0.006, 1) * vel


def _piano_bars(song, end):
    """[(t0, t1, (root, shape))]: one chord per PIANO_BAR; the bar that crosses the ending is cut
    there, and only the home chord plays after it (no old chord ringing under the final one)."""
    bars, t0, k, e = [], 0.0, 0, song.ending()
    while t0 < min(end, e) - 1e-6:
        t1 = min(t0 + PIANO_BAR, e)
        bars.append((t0, t1, song.chord(k)))
        t0, k = t1, k + 1
    t0 = e
    while t0 < end - 1e-6:
        bars.append((t0, t0 + PIANO_BAR, song.chord(0, last=True)))
        t0 += PIANO_BAR
    return bars


def _piano(song, n, sr=SR):
    """Soft pads + a low root per bar + a calm pentatonic melody that grows; rolled home chord."""
    out = np.zeros(n)
    if not song.sections:                      # no song plan given: stay silent
        return out
    rng = np.random.default_rng(int(song.seed))
    end = n / sr
    deg = 2
    for t0, t1, (root, shape) in _piano_bars(song, end):
        lvl = song.level_at(t0 + 0.01)
        tail = 1.0 if t1 - t0 >= PIANO_BAR - 1e-6 else 0.4       # a cut bar lets go quickly
        a, b = int(t0 * sr), min(n, int((t1 + tail) * sr))
        tt = np.arange(b - a) / sr
        pad = sum(np.sin(2 * np.pi * _hz(root + s - 12) * (1 + d) * tt)
                  for s in shape for d in (-0.002, 0.002))
        env = np.minimum(tt / 1.2, 1) * np.clip((b - a - np.arange(b - a)) / (tail * sr), 0, 1)
        out[a:b] += pad * env * (0.010 + 0.016 * lvl)
        _place(out, a, _piano_tone(_hz(root - 12), sr, 3.5, 0.10 + 0.08 * lvl))
        step = 1.0 if lvl < 0.3 else 0.5
        k = 0.0
        while k < t1 - t0 - 1e-6 and t0 + k < end:
            if t0 + k >= 0.4 and rng.random() < 0.55 + 0.4 * lvl:
                deg = int(np.clip(deg + rng.choice([-2, -1, 1, 2]), 0, 9))
                semis = song.key + PENTA[deg % 5] + 12 * (deg // 5) + 12
                _place(out, int((t0 + k) * sr), _piano_tone(_hz(semis), sr, 2.5, 0.07 + 0.09 * lvl))
            k += step
    a = int(song.ending() * sr)
    if a < n:                                  # the ending: a rolled home chord
        root, shape = song.chord(0, last=True)
        for i, s in enumerate(tuple(shape) + (12,)):
            _place(out, int((song.ending() + 0.08 * i) * sr), _piano_tone(_hz(root + s), sr, 4.0, 0.16))
    return out


def _marimba(hz, sr=SR, length=1.2):
    """Soft marimba: sines at 1:4:10, quick decays (higher notes decay a little faster)."""
    t = np.arange(int(sr * length)) / sr
    k = (440.0 / hz) ** 0.3
    wav = (np.sin(2 * np.pi * hz * t) * np.exp(-t / (0.45 * k))
           + 0.30 * np.sin(2 * np.pi * hz * 4 * t) * np.exp(-t / (0.10 * k))
           + 0.10 * np.sin(2 * np.pi * hz * 10 * t) * np.exp(-t / (0.03 * k)))
    return wav * np.minimum(t / 0.0015, 1)


def _drop(hz, sr=SR, length=0.6, decay=0.16, rise=0.5, attack=0.006):
    """A soft water drop ("bloop"): a pure tone that glides up a little and fades fast. Smooth
    attack, no metallic partials, no click (owner, 14 Dec 2026: soft sounds only)."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + rise * (1 - np.exp(-t / 0.05)))
    phase = 2 * np.pi * np.cumsum(f) / sr
    env = (1 - np.exp(-t / attack)) * np.exp(-t / decay)
    return (np.sin(phase) + 0.15 * np.sin(2 * phase)) * env


def _bubble(hz, sr=SR, length=0.4, decay=0.07, rise=1.1, attack=0.004):
    """A round bubble pop: a pure tone sweeping quickly upwards, very short."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + rise * (1 - np.exp(-t / 0.018)))
    phase = 2 * np.pi * np.cumsum(f) / sr
    return np.sin(phase) * (1 - np.exp(-t / attack)) * np.exp(-t / decay)


def _partials(hz, sr, length, amps, decays, attack):
    """Soft tone from a few harmonics, each fading at its own speed; nothing above ~3.5 kHz."""
    t = np.arange(int(sr * length)) / sr
    out = np.zeros_like(t)
    for k, (a, d) in enumerate(zip(amps, decays), start=1):
        if k * hz < 3500:
            out += a * np.sin(2 * np.pi * k * hz * t) * np.exp(-t / d)
    return out * (1 - np.exp(-t / attack))


def _felt(hz, sr=SR, length=1.4, scale=1.0):
    """A felt-piano note: warm, muted, no hammer click."""
    return _partials(hz, sr, length, (1, 0.45, 0.2, 0.1, 0.05),
                     tuple(d * scale for d in (0.9, 0.5, 0.3, 0.2, 0.15)), 0.008)


def _pluck(hz, sr=SR, length=1.0, scale=1.0):
    """A soft nylon / harp pluck."""
    return _partials(hz, sr, length, tuple(1 / k ** 1.4 for k in range(1, 8)),
                     tuple(scale * 0.6 / k ** 0.7 for k in range(1, 8)), 0.003)


def _hum(hz, sr=SR, length=0.9, decay=0.35):
    """A round soft "boop" with a slow breathy attack and a little vibrato."""
    t = np.arange(int(sr * length)) / sr
    phase = 2 * np.pi * hz * t + 0.08 * np.sin(2 * np.pi * 5.5 * t)
    return (np.sin(phase) + 0.1 * np.sin(2 * phase)) * (1 - np.exp(-t / 0.02)) * np.exp(-t / decay)


def _glide(f, sr, attack, decay, harm=0.0):
    """A pure tone following the frequency curve f (Hz per sample), soft attack, fading out."""
    t = np.arange(len(f)) / sr
    phase = 2 * np.pi * np.cumsum(f) / sr
    return (np.sin(phase) + harm * np.sin(2 * phase)) * (1 - np.exp(-t / attack)) * np.exp(-t / decay)


def _boing(hz, sr=SR, length=0.7, decay=0.22, wobble=0.30):
    """A cartoon spring "boing": the pitch wobbles fast and settles, rising a little."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + 0.25 * (1 - np.exp(-t / 0.08))) * (1 + wobble * np.sin(2 * np.pi * 13 * t) * np.exp(-t / 0.18))
    return _glide(f, sr, 0.004, decay, 0.12)


def _slide(hz, sr=SR, length=0.5, decay=0.16, up=True):
    """A slide whistle: one smooth swoop up (or down) over a fifth and a half."""
    t = np.arange(int(sr * length)) / sr
    s = 1 - np.exp(-t / 0.09)
    f = hz * (0.65 + 0.85 * s) if up else hz * (1.5 - 0.85 * s)
    return _glide(f, sr, 0.01, decay)


def _pop(hz, sr=SR, length=0.12, decay=0.025):
    """A cork "pop": a very short downward blip."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + 1.2 * np.exp(-t / 0.012))
    return _glide(f, sr, 0.004, decay)


def _bloop(hz, sr=SR, length=0.6, decay=0.2):
    """A cartoon "bloop": starts a little high and drops onto its note."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + 0.5 * np.exp(-t / 0.04))
    return _glide(f, sr, 0.006, decay, 0.2)


def _squeak(hz, sr=SR, length=0.35, decay=0.1):
    """A rubber-toy squeak: two quick upward chirps (kept low: no shrill top)."""
    t = np.arange(int(sr * length)) / sr
    chirp = np.where(t < 0.09, t / 0.09, (t - 0.11) / 0.12)
    f = hz * (1 + 0.6 * np.clip(chirp, 0, 1))
    gate = np.where((t > 0.09) & (t < 0.11), 0.2, 1.0)
    return _glide(f, sr, 0.004, decay, 0.15) * gate


def _kazoo(hz, sr=SR, length=0.8, decay=0.3):
    """A soft kazoo hum: a few harmonics (below 3.5 kHz) with a buzzy vibrato."""
    t = np.arange(int(sr * length)) / sr
    vib = 1 + 0.012 * np.sin(2 * np.pi * 6 * t)
    out = np.zeros_like(t)
    for k, a in ((1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15)):
        if k * hz < 3500:
            out += a * np.sin(2 * np.pi * k * np.cumsum(hz * vib) / sr)
    return out * (1 - np.exp(-t / 0.02)) * np.exp(-t / decay)


def _jelly(hz, sr=SR, length=0.6, decay=0.2):
    """A jelly wobble: a round tone whose loudness and pitch shake and settle."""
    t = np.arange(int(sr * length)) / sr
    f = hz * (1 + 0.08 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / 0.25))
    return _glide(f, sr, 0.006, decay) * (1 - 0.5 * np.sin(2 * np.pi * 9 * t) ** 2)


# Owner, 17 Dec 2026: "use multiple sound effects for different videos and shapes". Each video
# gets ONE kit (picked from its concept + seed, bot/sim/fmt.sound_kit): a voice for a step / ring
# break ("step"), for a small move ("move") and for melody notes ("note"), plus the step's
# register (semitones from the key). All soft: no bells, glass or wooden ticks (owner, 14 Dec).
KITS = {
    "drop": {"step": lambda hz: _drop(hz), "move": lambda hz: _drop(hz, length=0.2, decay=0.035, rise=0.8),
             "note": lambda hz: _drop(hz, length=0.8, decay=0.25, rise=0.15), "reg": -5},
    "bubble": {"step": lambda hz: _bubble(hz), "move": lambda hz: _bubble(hz, length=0.15, decay=0.025),
               "note": lambda hz: _bubble(hz, length=0.6, decay=0.18, rise=0.25), "reg": 2},
    "felt": {"step": lambda hz: _felt(hz, scale=0.6), "move": lambda hz: _felt(hz, length=0.3, scale=0.12),
             "note": lambda hz: _felt(hz), "reg": -5},
    "pluck": {"step": lambda hz: _pluck(hz), "move": lambda hz: _pluck(hz, length=0.25, scale=0.1),
              "note": lambda hz: _pluck(hz, length=1.4, scale=1.4), "reg": 0},
    "hum": {"step": lambda hz: _hum(hz), "move": lambda hz: _hum(hz, length=0.25, decay=0.05),
            "note": lambda hz: _hum(hz, length=1.0, decay=0.45), "reg": -12},
    # Owner, 17 Dec 2026 (after the ring / shape escape videos): "use FUNNY sound effects".
    # Cartoon sounds, still soft and low: no bells, glass, ticks or shrill squeals.
    "boing": {"step": lambda hz: _boing(hz), "move": lambda hz: _pop(hz),
              "note": lambda hz: _boing(hz, length=0.6, decay=0.2, wobble=0.06), "reg": -7},
    "cartoon": {"step": lambda hz: _slide(hz), "move": lambda hz: _pop(hz, decay=0.02),
                "note": lambda hz: _bloop(hz), "reg": -5},
    "toy": {"step": lambda hz: _squeak(hz), "move": lambda hz: _pop(hz),
            "note": lambda hz: _kazoo(hz), "reg": -5},
    "jelly": {"step": lambda hz: _jelly(hz), "move": lambda hz: _bloop(hz, length=0.2, decay=0.04),
              "note": lambda hz: _jelly(hz, length=0.7, decay=0.25), "reg": -5},
}
KIT_NAMES = tuple(KITS)
FUNNY_KITS = ("boing", "cartoon", "toy", "jelly")


@lru_cache(maxsize=512)
def _voice(kit, role, semis, sr=SR):
    """One kit sound at a pitch, peak-normalised (cached: the same note is made once)."""
    wav = KITS.get(kit, KITS["drop"])[role](_hz(semis))
    return wav / max(1e-9, np.abs(wav).max())


def _fm_bell(hz, sr=SR, length=4.5, ratio=1.4):
    """A glassy FM bell for the completion chord."""
    t = np.arange(int(sr * length)) / sr
    index = 6 * np.exp(-t / 0.8) + 0.5
    wav = np.sin(2 * np.pi * hz * t + index * np.sin(2 * np.pi * hz * ratio * t))
    wav += 0.25 * np.sin(2 * np.pi * 2 * hz * t) * np.exp(-t / 1.2)
    return wav * np.exp(-t / 2.5) * np.minimum(t / 0.003, 1)


def _neon_semis(song, pitch, t):
    """pitch 0..1 -> a pentatonic note (semitones above G3), climbing over the build."""
    climb = NEON_CLIMB * min(1.0, t / song.complete) if song.complete > 0 else 0
    idx = int(round(float(np.clip(pitch, 0, 1)) * NEON_STEPS + climb))
    return song.key + 12 * (idx // 5) + PENTA[idx % 5]


def _neon_pad(song, n, sr=SR):
    """One calm held chord (root, fifth, ninth, + soft third) that swells with the build."""
    out = np.zeros(n)
    if not song.sections:
        return out
    t = np.arange(n) / sr
    rng = np.random.default_rng(int(song.seed))
    r = song.key - 12                                          # one octave under the melody
    voicing = [(r - 12, 1.0), (r - 5, 0.8), (r + 2, 0.6), (r + 7, 0.5), (r + 4, 0.3)]
    for semis, amp in voicing:
        hz = _hz(semis)
        for cents in (-7, 0, 7):
            f = hz * 2 ** (cents / 1200)
            k = 1
            while k * f < 2500:
                roll = 1 / (1 + (k * f / 700) ** 2)
                out += amp * roll / k * np.sin(2 * np.pi * k * f * t + rng.uniform(0, 2 * np.pi))
                k += 1
    level = np.array([song.level_at(x) for x in np.linspace(0, n / sr, 200)])
    env = np.interp(t, np.linspace(0, n / sr, 200), 0.35 + 0.65 * level)
    env *= 1 + 0.2 * np.sin(2 * np.pi * 0.09 * t)                      # slow breathing
    env *= np.minimum(t / 2.5, 1) * np.clip((n / sr - t) / 1.5, 0, 1)   # fade in, fade into the loop
    return out * env * 0.006


def _fft_conv(signal, kernel, n):
    size = 1 << int(math.ceil(math.log2(len(signal) + len(kernel))))
    out = np.fft.irfft(np.fft.rfft(signal, size) * np.fft.rfft(kernel, size), size)
    return out[:n]


def _reverb_kernel(sr=SR, length=2.2, seed=7):
    rng = np.random.default_rng(seed)
    t = np.arange(int(sr * length)) / sr
    k = rng.normal(0, 1, len(t)) * np.exp(-t * 4.0) * 0.06
    k[: int(sr * 0.012)] = 0
    return k


def _place(buf, start, wav):
    a = max(0, start)
    b = min(len(buf), start + len(wav))
    if b > a:
        buf[a:b] += wav[a - start:b - start]


def mix(events, duration, sr=SR, music=None):
    """Returns float stereo array (N, 2) in -1..1."""
    n = int(math.ceil(duration * sr))
    left, right = np.zeros(n), np.zeros(n)
    song = Song(music)
    notes = [e for e in events if e.kind == "note" and 0 <= e.t < duration]

    # loudness sharing per 10 ms slot
    if notes:
        slots = np.array([int(e.t * 100) for e in notes])
        counts = np.bincount(slots)
        share = (1 + np.log2(counts[slots])) / counts[slots]
    groups = {}
    for i, e in enumerate(notes):
        if e.semis is not None:                        # a melody note: exactly this pitch
            key = int(round(e.semis))
        elif song.style == "neon":
            key = _neon_semis(song, e.pitch, e.t)
        else:
            k, last = (e.chord, False) if e.chord >= 0 else song.chord_at(e.t)
            key = song.note_semis(e.pitch, k, last)
        groups.setdefault(key, []).append((e, share[i]))
    for semis, items in groups.items():
        imp_l, imp_r = np.zeros(n), np.zeros(n)
        idx = np.array([min(n - 1, int(e.t * sr)) for e, _ in items])
        amp = np.array([e.strength * s for e, s in items])
        pan = np.array([np.clip(e.x_rel, 0, 1) for e, _ in items])
        if song.style == "neon":
            pan = 0.15 + 0.7 * pan                                 # never hard left/right
        np.add.at(imp_l, idx, amp * np.cos(pan * np.pi / 2))
        np.add.at(imp_r, idx, amp * np.sin(pan * np.pi / 2))
        if song.style == "neon":                                   # the kit's soft note voice
            wav = _voice(song.kit, "note", semis, sr) * 0.30
        elif song.style == "piano":
            wav = _piano_tone(_hz(semis), sr, 2.0, 0.6) * 0.35
        else:
            wav = _note_wave(_hz(semis), sr) * (0.55 if song.style != "organ" else 0.22)
        left += _fft_conv(imp_l, wav, n)
        right += _fft_conv(imp_r, wav, n)

    if song.style == "neon":
        mono = _neon_pad(song, n, sr) if (music or {}).get("pad", True) else np.zeros(n)
        # owner, 14 Dec 2026: the glass ding + wooden tick were "very hard to listen" (never use
        # them again). Now only soft rounded water drops; "burst" (payoff) and "rush" (loop) are
        # SILENT: no bell or whoosh at the end.
        for e in events:
            if not 0 <= e.t < duration:
                continue
            if e.kind == "chime":                              # a step changes: the kit's step sound
                idx = int(round(float(np.clip(e.pitch, 0, 1)) * 9))
                semis = song.key + KITS.get(song.kit, KITS["drop"])["reg"] + 12 * (idx // 5) + PENTA[idx % 5]
                _place(mono, int(e.t * sr), _voice(song.kit, "step", semis, sr) * STEP_DROP * e.strength)
            elif e.kind == "tick":                             # a small move: the kit's tiny sound
                _place(mono, int(e.t * sr), _voice(song.kit, "move", song.key + 12, sr)
                       * MOVE_DROP * (0.5 + 0.5 * e.strength))
        events = []
    elif song.style == "piano":
        mono = _piano(song, n, sr)
        for e in events:                                   # the finale: a soft rolled chord, no boom
            if e.kind == "burst" and 0 <= e.t < duration:
                k, last = song.chord_at(e.t)
                root, shape = song.chord(k, last)
                for i, s in enumerate(tuple(shape) + (12, 12 + shape[1])):
                    _place(mono, int((e.t + 0.07 * i) * sr),
                           _piano_tone(_hz(root + s), sr, 4.0, 0.22 * e.strength))
        events = []                                        # no risers, drops or booms
    elif song.style == "organ":
        mono = _organ(song, n, sr)
        for e in events:                                   # meetings: a soft low swell, no boom
            if e.kind == "meet" and 0 <= e.t < duration:
                root, _ = song.chord(int(e.t / ORGAN_BAR))
                t = np.arange(int(2.5 * sr)) / sr
                swell = _organ_tone(_hz(root - 24), t) * np.minimum(t / 0.4, 1) * np.exp(-t / 1.2)
                _place(mono, int(e.t * sr), swell * 0.02 * (0.5 + e.strength))
        events = []
    else:
        mono = _pad(song, n, sr)
    for e in events:
        if e.kind not in ("meet", "burst") or not 0 <= e.t < duration:
            continue
        at = int(e.t * sr)
        rise = min(0.9, e.t)
        if rise > 0.1:
            _place(mono, at - int(rise * sr), _riser_wave(rise, e.strength, sr))
        if e.kind == "meet":
            k = e.chord if e.chord >= 0 else song.chord_at(e.t + 0.01)[0]
            root, _ = song.chord(k)
            _place(mono, at, _drop_wave(_hz(root - 12), e.strength, sr) * (0.6 + 0.4 * e.strength))
        else:
            root, shape = song.chord(0, last=True)
            hz = [_hz(root + s) for s in shape] + [_hz(root + 12)]
            _place(mono, at, _burst_wave(hz, sr) * 1.4 * e.strength)
    left += mono * 0.7071
    right += mono * 0.7071

    rev = _reverb_kernel(sr)
    left, right = left + _fft_conv(left, rev, n), right + _fft_conv(right, rev, n)
    out = np.stack([left, right], 1)
    peak = np.abs(out).max()
    if peak > 0:
        out = out / peak * 1.25
        out = np.tanh(out) / np.tanh(1.25) * 0.95           # soft limiter, peak 0.95
    return np.nan_to_num(out)


def make_wav(events, duration, path, sr=SR, music=None):
    data = mix(events, duration, sr, music)
    pcm = (np.clip(data, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path
