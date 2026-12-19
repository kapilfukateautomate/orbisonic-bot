"""The owner's brief patterns (19 Dec 2026): ring_countdown (brief "Escape_1794") and tune_rings
(brief "Escape_2048"). With the brief's own settings the bot's renderers draw exactly the brief's
frames; with random settings the counter only goes down, ends on 0 and the timing stays."""

import json
import math
import os
import random
import runpy
import sys

import numpy as np
import pytest

from bot import recipes, texts
from bot.sim import concepts
from bot.sim.concepts import ring_countdown, tune_rings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTED = os.path.join(ROOT, "bot", "scripted")
BRIEFS = os.path.join(ROOT, "briefs")
ENV_KEYS = ("NAME", "RINGS", "HUE", "KEY", "ROT", "RUNS", "MISS", "NOTES", "ROOT", "STARS", "PAL")


def load(path, env, monkeypatch, cut=None):
    """Run a renderer's set-up code (not its video encode) and return its globals."""
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, str(v))
    monkeypatch.syspath_prepend(os.path.dirname(path))
    monkeypatch.setattr(sys, "argv", ["x"])
    if cut is None:
        return runpy.run_path(path, run_name="not_main")
    with open(path, encoding="utf-8") as fh:
        src = fh.read().split(cut)[0]
    g = {"__name__": "not_main", "__file__": path}
    exec(compile(src, path, "exec"), g)
    return g


def countdown(env, monkeypatch):
    return load(os.path.join(SCRIPTED, "countdown.py"), env, monkeypatch)


def tune(env, monkeypatch):
    return load(os.path.join(SCRIPTED, "tune.py"), env, monkeypatch)


def recipe(mod, seed):
    r = {"concept": mod.NAME, "seed": seed}
    r.update(mod.random_params(np.random.default_rng(seed)))
    return r


def test_both_brief_patterns_are_in_the_daily_list_and_rotate_as_escapes():
    for name in ("ring_countdown", "tune_rings"):
        assert name in concepts.ACTIVE and concepts.get(name).FAMILY == "escapes"
        assert name in texts.CONCEPT_TAGS and name in texts.CONCEPT_HASHTAGS


@pytest.mark.parametrize("mod", [ring_countdown, tune_rings])
def test_titles_are_short_and_have_no_hashtags(mod):
    rng = random.Random(4)
    for _ in range(20):
        pkg = texts.package(recipes.new(rng, [], mod.NAME))
        assert len(pkg["title"]) <= 50 and "#" not in pkg["title"], pkg["title"]
        assert pkg["description"].rstrip().split("\n")[-1].startswith("#shorts")


def test_countdown_with_the_brief_settings_draws_the_briefs_frames(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                       # the brief writes its sound file on load
    brief = load(os.path.join(BRIEFS, "escape_1794", "render.py"), {}, monkeypatch,
                 cut="\nif len(sys.argv)>1:")
    ours = countdown(ring_countdown.env({}), monkeypatch)
    ours["soundfile"]()
    assert np.array_equal(brief["audio"], ours["audio"])
    for t in (0.2, 4.73, 12.4, 16.98, 18.56, 19.5):
        assert np.array_equal(brief["draw"](t), ours["draw"](t)), t


def test_tune_with_the_brief_settings_draws_the_briefs_frames(monkeypatch):
    brief = load(os.path.join(BRIEFS, "escape_2048", "rings.py"), {}, monkeypatch)
    ours = tune(tune_rings.env({}), monkeypatch)
    for key in ("hits", "clears", "gates", "segments"):
        assert brief[key] == ours[key], key
    for t in (0.8, 2.0, 32.5, 37.0, 39.5, 40.0):
        assert np.array_equal(brief["draw"](t), ours["draw"](t)), t


def test_queued_brief_videos_use_the_brief_settings():
    for stem, env in (("Escape_1794", {"RINGS": 1794, "HUE": 0, "KEY": 1, "ROT": 0}),
                      ("Escape_2048", {"RINGS": 2048, "PAL": 0, "STARS": 78,
                                       "RUNS": "4,6,3,8,5,7,4,5,10,0", "MISS": "3,2,3,1,3,2,2,3,2,5"})):
        with open(os.path.join(ROOT, "recipes", "queue", f"{stem}.json"), encoding="utf-8") as fh:
            r = json.load(fh)
        assert concepts.get(r["concept"]).env(r) == env
        assert len(r["title"]) <= 50 and "#" not in r["title"]


def shown_countdown(g, t):
    return g["N"] - math.floor(g["state"](t)[0])


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_countdown_only_goes_down_and_escapes_on_time(seed, monkeypatch):
    r = recipe(ring_countdown, seed)
    g = countdown(ring_countdown.env(r), monkeypatch)
    assert g["N"] == r["rings"]
    seq = [shown_countdown(g, f / 60) for f in range(20 * 60)]
    assert seq[0] == r["rings"] and min(seq) == 0
    assert all(b <= a for a, b in zip(seq, seq[1:]))
    assert shown_countdown(g, 17.0) == 1 and shown_countdown(g, 18.5) == 1
    assert shown_countdown(g, 18.57) == 0
    g["draw"](18.6)                                   # the escape frame draws


def shown_tune(g, t):
    return g["N"] - math.ceil(g["state"](t)[1])


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_tune_only_goes_down_longest_run_at_32s_and_out_at_39_5(seed, monkeypatch):
    r = recipe(tune_rings, seed)
    assert tune_rings.feasible(r["miss"]) and sum(r["runs"]) == 52 and sum(r["miss"]) == 26
    g = tune(tune_rings.env(r), monkeypatch)
    seq = [shown_tune(g, f / 60) for f in range(41 * 60)]
    assert seq[0] == r["rings"] and seq[-1] == 0
    assert all(b <= a for a, b in zip(seq, seq[1:]))
    longest = max(g["clears"], key=lambda c: c[1])
    assert longest[0] == pytest.approx(32.0) and longest[1] == pytest.approx(5.0)
    assert shown_tune(g, 37.0) == 1 and shown_tune(g, 39.4) == 1 and shown_tune(g, 39.6) == 0
    notes, roots = g["tune"]()
    assert len(notes) == (82 if r["tune"] == "ode_to_joy" else 80) and len(roots) == 32   # the brief's rhythm: 82
    g["draw"](37.0)


def test_every_tune_fits_the_briefs_range(monkeypatch):
    for name in sorted(tune_rings.melodies.TUNES):
        if name == "ode_to_joy":
            continue
        notes, root = tune_rings.tune_notes(name)
        assert -9 <= min(notes) and max(notes) <= 12, name
        assert -6 <= root <= 6


def test_a_new_tune_makes_its_sound(tmp_path, monkeypatch):
    r = dict(recipe(tune_rings, 7), tune="twinkle")
    g = tune(tune_rings.env(r), monkeypatch)
    monkeypatch.chdir(tmp_path)
    g["sound"]()
    assert os.path.getsize(tmp_path / "Escape_2048.wav") > 41 * 48000 * 4 * 0.99
