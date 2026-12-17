"""Orbisonic's own YouTube titles, descriptions and tags (never copied from other channels)."""

import random
import re

from .sim import concepts

HASHTAGS = "#shorts #physics #satisfying #simulation #math"
CONCEPT_TAGS = {        # search words per pattern (the general TAGS are added after these)
    "recaman": ["recaman sequence", "unsolved math problem", "math mystery", "number sequence",
                "math visualization"],
    "spirograph": ["spirograph", "hypotrochoid", "gears", "geometry art", "math art"],
    "planet_orbits": ["planets", "solar system", "orbits", "space", "astronomy", "venus", "earth"],
    "chaos_game": ["fractal", "chaos game", "sierpinski triangle", "chaos theory", "math art"],
    "pendulum_wave": ["pendulum wave", "pendulum", "physics", "harmonic motion", "satisfying"],
    "fourier_draw": ["fourier series", "epicycles", "fourier transform", "math art", "satisfying"],
    "times_table": ["times tables", "multiplication", "cardioid", "modular arithmetic", "math art"],
    "gear_bloom": ["satisfying", "oddly satisfying", "relaxing", "spirograph", "gears",
                   "satisfying patterns", "calm", "asmr visuals"],
    "sunflower": ["sunflower", "golden angle", "fibonacci", "phyllotaxis", "golden ratio",
                  "nature math"],
    "billiards": ["billiards", "bouncing ball", "chaos", "dynamical billiards", "geometry",
                  "physics"],
    "lorenz": ["lorenz attractor", "butterfly effect", "chaos theory", "strange attractor",
               "physics"],
    "harmonograph": ["harmonograph", "pendulum art", "lissajous", "pendulum", "physics art"],
    "torus_knot": ["torus knot", "knot theory", "topology", "3d geometry", "math art"],
    "double_pendulum": ["double pendulum", "chaos theory", "butterfly effect", "pendulum",
                        "physics"],
    "snowflake": ["snowflake", "snow crystal", "ice crystal", "crystal growth",
                  "physics", "satisfying"],
    "chladni": ["chladni plate", "chladni figures", "cymatics", "sound waves",
                "physics", "satisfying"],
}
CONCEPT_HASHTAGS = {
    "recaman": "#shorts #math #satisfying #recaman #unsolved",
    "spirograph": "#shorts #satisfying #spirograph #math #geometry",
    "planet_orbits": "#shorts #space #planets #solarsystem #satisfying",
    "chaos_game": "#shorts #fractal #math #chaos #satisfying",
    "pendulum_wave": "#shorts #physics #pendulum #satisfying #science",
    "fourier_draw": "#shorts #fourier #math #satisfying #mathart",
    "times_table": "#shorts #math #satisfying #multiplication #geometry",
    "gear_bloom": "#shorts #satisfying #relaxing #oddlysatisfying #spirograph",
    "sunflower": "#shorts #satisfying #fibonacci #goldenratio #nature",
    "billiards": "#shorts #satisfying #physics #chaos #math",
    "lorenz": "#shorts #chaostheory #butterflyeffect #physics #satisfying",
    "harmonograph": "#shorts #satisfying #pendulum #physics #art",
    "torus_knot": "#shorts #satisfying #math #topology #3d",
    "double_pendulum": "#shorts #chaostheory #physics #pendulum #satisfying",
    "snowflake": "#shorts #snowflake #satisfying #physics #winter",
    "chladni": "#shorts #cymatics #chladni #physics #satisfying",
}
TAGS = ["satisfying", "oddly satisfying", "math", "science", "educational", "relaxing",
        "math animation", "orbisonic", "simulation"]

TITLES = {
    "chladni": [
        "Chladni Plate: Sound Draws With Sand",
        "Cymatics: Sand Finds The Silent Lines",
        "Sound Turns Sand Into This Pattern",
        "Chladni Figure From {final:,} Grains Of Sand",
    ],
    "snowflake": [
        "Snowflake Growing From One Simple Rule ❄️",
        "Why Every Snowflake Has Six Arms",
        "Snowflake Simulation: {final:,} Ice Cells",
        "How A Snowflake Grows Six Arms",
    ],
    "gear_bloom": [
        "Spirograph Gears Draw {final} Petals 😳",
        "Satisfying Gear Flower: {final} Petals",
        "Two Gears Draw This Perfect Flower",
        "Spirograph Flower: Wait For The Last Petal",
    ],
    "pendulum_wave": [
        "Pendulum Wave: {final} Pendulums Line Up",
        "Pendulum Wave: From Chaos Back To Order",
        "{final} Pendulums Drift Apart, Then Line Up",
        "Satisfying Pendulum Wave In Perfect Sync",
    ],
    "double_pendulum": [
        "Double Pendulum: Tiny Change, Total Chaos",
        "Why Nobody Can Predict A Double Pendulum",
        "{final} Double Pendulums Split Into Chaos",
        "Double Pendulum Chaos From One Start",
    ],
    "harmonograph": [
        "Harmonograph: Swinging Pendulums Draw This",
        "Harmonograph Art From Swinging Pendulums",
        "Pendulum Drawing Machine Makes This",
        "How Swinging Pendulums Draw A Pattern",
    ],
    "spirograph": [
        '{final} Waves From Just Two Gears 🤯',
        'Why Every Spirograph Closes Perfectly',
        'Two Gears Draw a {final}-Wave Lace',
        'Watch Until the Very Last Turn ⚙️',
    ],
    "fourier_draw": [
        "Fourier Series: Spinning Circles Draw This",
        "Fourier Epicycles: {final} Circles Draw",
        "How Spinning Circles Can Draw Anything",
        "Fourier Circles Draw A Perfect Shape",
    ],
    "planet_orbits": [
        "Planet Orbits Draw This Hidden Pattern 🪐",
        "Planet Orbits: {final} Years Draw This",
        "Solar System Pattern From Two Real Orbits",
        "Two Real Planets Draw This Pattern",
    ],
    "times_table": [
        "Times Table Circle Draws This 🤯",
        "Times Tables Hide This Shape",
        "Multiplication Circle With {final} Dots",
        "Times Table Art From One Simple Rule",
    ],
    "recaman": [
        "Recamán Sequence: Math Nobody Can Solve 🤯",
        "Recamán Sequence: {final} Jumps, Still Unsolved",
        "This Simple Math Rule Is Still Unsolved",
        "Recamán Sequence: Go Back If You Can",
    ],
    "chaos_game": [
        "Chaos Game: Random Jumps Make A Fractal 🤯",
        "Fractal From {final:,} Random Dots",
        "Chaos Game: Pure Chance Draws This",
        "Fractal Made By Pure Chance",
    ],
    "sunflower": [
        "Sunflower Pattern: Why 137.5 Degrees",
        "Why Sunflowers Use 137.5 Degrees",
        "Golden Angle: {final:,} Seeds, One Rule",
        "Fibonacci Spirals In A Sunflower",
    ],
    "billiards": [
        "Chaos Billiards: Circle vs Stadium Table",
        "Billiards Chaos: Same Balls, Two Tables",
        "Why A Table's Shape Creates Chaos",
        "{final} Billiard Balls: Order vs Chaos",
    ],
    "lorenz": [
        "Lorenz Attractor: The Butterfly Of Chaos",
        "Butterfly Effect In 3D: Lorenz Attractor",
        "Lorenz Attractor From {final:,} Points",
        "Chaos Theory: Tiny Difference, Same Shape",
    ],
    "torus_knot": [
        "Torus Knot: A Line Around A Donut",
        "Torus Knots: {final} Knots On A Donut In 3D",
        "Knot Theory: Whole Numbers Tie These Knots",
        "Wind A Line Around A Donut And Watch",
    ],
}

DESCRIPTIONS = {
    "chladni": (
        "Headphones on. A Chladni figure, first shown by Ernst Chladni in 1787. A square plate "
        "rings at one of its natural tones: some parts of it shake hard, while thin lines on it "
        "stay perfectly still. Sand is shaken off the moving parts and comes to rest only on the "
        "still lines, so the sound itself draws the pattern. This is a simulation of the classic "
        "square-plate pattern; bright grains are the ones at rest."
    ),
    "snowflake": (
        "Headphones on. This is a real model of snow crystal growth (Clifford Reiter's "
        "cellular model). Water vapour drifts across a hexagonal grid, the same shape as "
        "ice's own crystal lattice, and it freezes only where it touches ice that is already "
        "there. Nothing tells the crystal to grow six arms: the vapour runs out in the gaps "
        "between the tips, so the tips race ahead and branch, the same way in all six "
        "directions."
    ),
    "pendulum_wave": (
        "Headphones on. Each pendulum is a little shorter than the one before, so in the same "
        "time it makes exactly one more swing. They drift into waves, then two lines, then what "
        "looks like chaos, until every one of them is back in line at the same moment."
    ),
    "double_pendulum": (
        "Headphones on. Hundreds of double pendulums are released from almost exactly the same "
        "angle. For a while they move as one, but the double pendulum is chaotic: the tiny "
        "differences grow until every pendulum follows its own path. Real equations of motion."
    ),
    "harmonograph": (
        "Headphones on. A harmonograph: pendulums swinging in three directions move one pen. "
        "Their swings are in a simple rhythm but slightly out of tune, so the figure slowly turns, "
        "and friction makes it shrink until the pen comes to rest."
    ),
    "spirograph": (
        "Headphones on. A gear rolls around the outside of a ring while a pen on the gear draws. "
        "When the tooth counts share no common factor, the pen makes one wave per ring tooth and "
        "closes exactly after as many trips as the gear has teeth. Then a second gear adds its lace."
    ),
    "fourier_draw": (
        "Headphones on. Each circle spins at a whole-number speed and rides on the one before. "
        "Add enough of them and they can draw any closed shape: this is a Fourier series, the same "
        "maths used to compress sound and images."
    ),
    "planet_orbits": (
        "Headphones on. Two real planets orbit the Sun (real orbit times, circular orbits for "
        "drawing) and a line is drawn between them at regular intervals. Their orbit times set the "
        "pattern: Earth and Venus make a 5-fold rose, because 8 Earth years are almost exactly "
        "13 Venus years."
    ),
    "times_table": (
        "Headphones on. Put dots around a circle and join every dot n to dot n \u00d7 k. Times 2 "
        "draws a cardioid (a heart shape), times 3 a nephroid, and times k a curve with k \u2212 1 "
        "points. Nothing but multiplication."
    ),
    "recaman": (
        "Headphones on. Recam\u00e1n's sequence: start at 0. On step n, jump back n if that lands on "
        "a new number above 0; otherwise jump forward n. Each jump is drawn as a half circle. "
        "Nobody knows if every number shows up: 852,655 is still missing after 10^230 steps."
    ),
    "chaos_game": (
        "Headphones on. The chaos game: pick a corner at random, jump part of the way to it, "
        "leave a dot, repeat. The first jumps look random, but after thousands of dots a perfect "
        "fractal appears, such as the Sierpinski triangle."
    ),
    "sunflower": (
        "Headphones on. Each seed is turned by the same angle from the last. Simple fractions of "
        "a turn make straight arms with gaps between them; the golden angle (about 137.5 degrees) "
        "is as far from any simple fraction as possible, so the seeds pack with no gaps, as in "
        "real sunflowers."
    ),
    "billiards": (
        "Headphones on. The same balls start at the same spot with almost the same direction in "
        "two rooms. In the round room they stay together (order); in the stadium, a rectangle "
        "with round ends, they scatter everywhere (chaos). Only the shape of the room differs."
    ),
    "lorenz": (
        "Headphones on. The Lorenz system, Edward Lorenz's 1963 simplified model of convection in "
        "the air. Thousands of points start almost at the same place; they soon split up, the "
        "hallmark of chaos, but they all stay on the same butterfly-shaped attractor. In 3D."
    ),
    "gear_bloom": (
        "Two gears roll inside a ring while a pen draws. It starts with one slow petal, then "
        "hundreds bloom, and the finished flower comes alive. Because the tooth counts share no "
        "common factor, every petal lands exactly and the curve always closes. Headphones on, "
        "relax and watch."
    ),
    "torus_knot": (
        "Headphones on. A line winds p times around a donut and q times through its hole. When "
        "p and q share no common factor the line comes back to its start and ties a knot: 2 and 3 "
        "make the trefoil. Shown in 3D."
    ),
}

# series 2 (owner, 11 Dec 2026): the event videos keep their texts in their own file
from .texts_series2 import S2_DESCRIPTIONS, S2_HASHTAGS, S2_TAGS, S2_TITLES  # noqa: E402

TITLES.update(S2_TITLES)
DESCRIPTIONS.update(S2_DESCRIPTIONS)
CONCEPT_TAGS.update(S2_TAGS)
CONCEPT_HASHTAGS.update(S2_HASHTAGS)


def _fill(pattern, recipe):
    mod = concepts.get(recipe["concept"])
    extra = mod.text_fields(recipe) if hasattr(mod, "text_fields") else {}
    return pattern.format(final=mod.final_count(recipe), **extra)


def make_title(recipe, rng=None):
    rng = rng or random.Random(recipe.get("seed", 0))
    title = _fill(rng.choice(TITLES[recipe["concept"]]), recipe)
    return fit_title(title)


def fit_title(title):
    """A clean title: no hashtags at all (owner, 9 Dec 2026: no #shorts in titles; YouTube knows a
    vertical video under 3 minutes is a Short, and hashtags in a title weaken the hook).
    #shorts stays first in the description's hashtags."""
    title = re.sub(r"\s*#\w+", "", title.replace("<", "").replace(">", "")).strip()
    if len(title) > 100:
        title = title[:100].rstrip(" ,.:")
    return title


def package(recipe):
    """{title, description, tags} for the upload. A recipe may carry its own title."""
    title = fit_title(recipe["title"]) if recipe.get("title") else make_title(recipe)
    body = recipe.get("description") or DESCRIPTIONS[recipe["concept"]]
    concept = recipe["concept"]                          # a recipe may carry its own SEO
    tags = recipe.get("tags") or (CONCEPT_TAGS.get(concept, []) + TAGS)[:30]
    hashtags = recipe.get("hashtags") or CONCEPT_HASHTAGS.get(concept, HASHTAGS)
    ask = "" if "\U0001F447" in body else "\n\nWhat should we simulate next? Comment below \U0001F447"
    description = f"{body}{ask}\n\nA new simulation every day. Subscribe to Orbisonic.\n\n{hashtags}"
    return {"title": title, "description": description[:4900], "tags": tags}
