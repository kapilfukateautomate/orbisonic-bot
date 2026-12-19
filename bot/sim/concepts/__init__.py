"""All video concepts. Add a new one by writing a module with NAME, FAMILY (pendulums |
gears | numbers | bouncing | space | growth | waves | races | escapes | fractals | light),
FINGERPRINT (recipe keys that make two videos "the same"), random_params(rng),
final_count(recipe) and build(recipe, w, h, fps) -> Scene, then list it here.
Series 2 (owner, 11 Dec 2026) patterns also set FORMAT = "event" (bot/sim/fmt_event.py) and
DURATION (seconds); the others run on the drawing format (bot/sim/fmt.py).
The owner's brief patterns set FORMAT = "script" and SCRIPT + env(recipe) (bot/scripted/).

Every concept must follow a real rule (maths or physics) and have a clear payoff moment."""

from .. import theme
from . import (billiards, caustic_cup, chaos_game, chladni, collatz_coral, color_race, double_pendulum,
               doubling_race, dragon_fold, escape_clone, fourier_draw, gate_maze, gear_bloom, harmonograph,
               hilbert_line, koch_snowflake, langtons_ant, lorenz, melody_escape, newton_cradle,
               pendulum_wave, pi_blocks, planet_orbits, polygon_flips, pythagoras_tree, recaman,
               ring_countdown, ring_tunnel, shape_cages, sierpinski_carpet, snowflake, spirograph, sunflower,
               times_table, torus_knot, tune_rings, ulam_primes)

ALL = {m.NAME: m for m in (pendulum_wave, double_pendulum, harmonograph, spirograph, fourier_draw,
                           planet_orbits, times_table, chaos_game, sunflower, recaman, billiards,
                           lorenz, torus_knot, gear_bloom, snowflake, chladni)}
# Series 2: test videos only until the owner approves them (owner, 11 Dec 2026)
SERIES2 = {m.NAME: m for m in (doubling_race, gate_maze, color_race, melody_escape, shape_cages,
                               escape_clone, polygon_flips, koch_snowflake, sierpinski_carpet,
                               dragon_fold, pythagoras_tree, hilbert_line, pi_blocks, caustic_cup,
                               newton_cradle, collatz_coral, ulam_primes, langtons_ant, ring_tunnel)}
ALL.update(SERIES2)
# The owner's own written designs (briefs, 19 Dec 2026): FORMAT = "script", rendered by
# bot/scripted/ (their own drawing and sound), not by fmt / fmt_event.
SCRIPTED = {m.NAME: m for m in (ring_countdown, tune_rings)}
ALL.update(SCRIPTED)
# The daily videos use only these: complex, satisfying, and each one teaches a real idea
# (owner, 4 Dec 2026; new format from 8 Dec). The others stay for test videos.
ACTIVE = ["sunflower", "billiards", "lorenz", "harmonograph",
          "times_table", "torus_knot", "double_pendulum", "recaman", "planet_orbits",
          "snowflake", "pendulum_wave", "fourier_draw", "chaos_game", "chladni",
          "pythagoras_tree", "doubling_race",
          # owner approved these test videos and started them in the daily cycle (12 Dec 2026)
          "dragon_fold", "koch_snowflake", "color_race", "melody_escape", "shape_cages",
          "polygon_flips", "caustic_cup", "gate_maze", "hilbert_line", "sierpinski_carpet",
          # owner, 17 Dec 2026: "completely awesome, add this type of videos in daily uploads"
          "ring_tunnel",
          # owner, 19 Dec 2026, after the two brief videos: "add this both patterns to our daily uploads"
          "ring_countdown", "tune_rings"]
FAMILIES = sorted({m.FAMILY for m in ALL.values()})


def get(name):
    if name not in ALL:
        raise SystemExit(f"Unknown concept '{name}'. Known: {', '.join(ALL)}")
    return ALL[name]


def build(recipe, w, h, fps):
    theme.use(recipe.get("palette", "glacier"))
    return get(recipe["concept"]).build(recipe, w, h, fps)
