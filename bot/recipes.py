"""The recipe queue: recipes/queue/*.json -> recipes/done/ (with the YouTube video ID).

A recipe is everything needed to make one video: the concept, its settings, a random seed
and the title. The bot invents new recipes by itself (top-up), so the queue never runs empty;
the owner can also drop in hand-written ones (or edit a title) at any time.

Usage:
  python -m bot.recipes top-up [--target 7]     fill the queue (rotating concepts)
  python -m bot.recipes pick                    print the next recipe (+ GitHub output)
  python -m bot.recipes new CONCEPT             print a fresh recipe (not queued)
"""

import argparse
import json
import os
import random
import re

import numpy as np

from . import texts
from .sim import concepts, theme

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(ROOT, "recipes", "queue")
DONE = os.path.join(ROOT, "recipes", "done")


def _files(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder) if f.endswith(".json"))


def _number(name):
    m = re.match(r"(\d+)_", name)
    return int(m.group(1)) if m else 0


def history_recipes():
    """Every recipe in order: done (oldest first) then queued."""
    out = []
    for folder in (DONE, QUEUE):
        for f in sorted(_files(folder), key=_number):
            try:
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    recipe = json.load(fh)
                if "concept" in recipe:
                    out.append(recipe)
            except (ValueError, OSError):
                continue
    return out


def history():
    """Concepts in order: done (oldest first) then queued."""
    return [r["concept"] for r in history_recipes()]


def fingerprint(recipe):
    """What makes two videos "the same": concept + palette + the concept's key settings."""
    mod = concepts.ALL.get(recipe.get("concept"))
    keys = getattr(mod, "FINGERPRINT", []) if mod else []

    def norm(v):
        if isinstance(v, float):
            return round(v, 2)
        if isinstance(v, (list, tuple)):
            return [norm(x) for x in v]
        return v
    parts = {k: norm(recipe.get(k)) for k in keys}
    return json.dumps([recipe.get("concept"), recipe.get("palette", "glacier"), parts], sort_keys=True)


ESCAPES = "escapes"      # owner, 17 Dec 2026: "make similar kind of videos onwards"


def choose_concept(rng, recent):
    """Never the same FAMILY twice in a row; within the rest, the concept used least recently.
    Every other video is an escape (a ball breaking out of rings / shapes: the owner's favourite),
    the ones in between rotate through all the other patterns."""
    names = list(concepts.ACTIVE)
    last = concepts.ALL.get(recent[-1]) if recent else None
    pool = [n for n in names if not last or concepts.ALL[n].FAMILY != last.FAMILY] or names
    if last is not None and last.FAMILY != ESCAPES:
        pool = [n for n in pool if concepts.ALL[n].FAMILY == ESCAPES] or pool

    def last_used(name):
        return max((i for i, c in enumerate(recent) if c == name), default=-1)
    oldest = min(last_used(n) for n in pool)
    return rng.choice(sorted(n for n in pool if last_used(n) == oldest))


def new(rng, recent, concept=None, seen=None, tries=200):
    """A fresh recipe whose fingerprint is not in `seen` (rerolls settings until it is new)."""
    name = concept or choose_concept(rng, recent)
    mod = concepts.get(name)
    seen = seen if seen is not None else {fingerprint(r) for r in history_recipes()}
    for _ in range(tries):
        recipe = {"concept": name, "seed": rng.randrange(1, 10 ** 6), "duration_s": getattr(mod, "DURATION", 32),
                  "palette": rng.choice(sorted(theme.PALETTES))}
        recipe.update(mod.random_params(np.random.default_rng(recipe["seed"])))
        if fingerprint(recipe) not in seen:
            break
    else:
        print(f"WARNING: no unused settings found for {name} after {tries} tries")
    recipe["title"] = texts.make_title(recipe, rng)
    return recipe


def top_up(target=7, rng=None):
    rng = rng or random.Random()
    os.makedirs(QUEUE, exist_ok=True)
    made = []
    past = history_recipes()
    recent = [r["concept"] for r in past]
    seen = {fingerprint(r) for r in past}
    nxt = max([_number(f) for f in _files(QUEUE) + _files(DONE)] + [0]) + 1
    while len(_files(QUEUE)) < target:
        recipe = new(rng, recent, seen=seen)
        seen.add(fingerprint(recipe))
        path = os.path.join(QUEUE, f"{nxt:04d}_{recipe['concept']}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(recipe, fh, indent=2)
            fh.write("\n")
        recent.append(recipe["concept"])
        made.append(path)
        nxt += 1
    return made


def pick():
    files = sorted(_files(QUEUE), key=_number)
    return os.path.join(QUEUE, files[0]) if files else None


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def done(path, video_id=""):
    recipe = load(path)
    if video_id:
        recipe["youtube_video_id"] = video_id
    os.makedirs(DONE, exist_ok=True)
    dest = os.path.join(DONE, os.path.basename(path))
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(recipe, fh, indent=2)
        fh.write("\n")
    os.remove(path)
    return dest


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("top-up")
    t.add_argument("--target", type=int, default=7)
    sub.add_parser("pick")
    n = sub.add_parser("new")
    n.add_argument("concept")
    args = p.parse_args(argv)
    if args.cmd == "top-up":
        made = top_up(args.target)
        print(f"Queue topped up with {len(made)} new recipe(s)." if made else "Queue already full.")
        for m in made:
            print("  +", os.path.relpath(m, ROOT))
    elif args.cmd == "pick":
        path = pick()
        print(path or "Queue is empty.")
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as fh:
                fh.write(f"has_recipe={'true' if path else 'false'}\n")
    else:
        print(json.dumps(new(random.Random(), [], args.concept), indent=2))


if __name__ == "__main__":
    main()
