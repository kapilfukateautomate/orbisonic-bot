# Ice & silver theme + a new pattern every video (design, 3 Dec 2026)

Owner's request: "change the colour theme completely, do not use those colours" and "every time
a new pattern, unique, eye-catchy, interesting, and the pattern must make sense". Owner chose
the **Ice & silver** theme, all four pattern families, approach A ("library + fingerprints"),
and said "do it all". Nothing is uploaded until the owner says so.

## Theme (bot/sim/theme.py)
- Teal-black background; lines in cyan / ice blue / white / silver; icy glow; white question,
  cyan counter. No rainbow, no navy, no neon pink/yellow.
- Three ice palettes (glacier, frost, arctic); each recipe picks one (`palette`).
- `geometry.hue_colors` now returns theme colours, so older concepts are re-themed too. The
  focal engine ignores old `wall_color` values and uses the theme wall colour.

## Every video satisfying
Rule stated in the first line -> visible build-up (counter) -> one "click" moment (things line
up / close / complete) on the musical drop -> the finished picture held ~3 s with the answer.

## Patterns (families rotate, never the same family twice in a row)
| family | step 1 (now) | step 2 (after owner approves step 1) |
|---|---|---|
| pendulums | pendulum_wave | double-pendulum chaos, harmonograph |
| gears | spirograph | Fourier circles, planet orbits |
| numbers | times_table, arc_spiral | chaos game, sunflower |
| bouncing | galton_board, oval_meet, breaking_walls | billiards in different shapes |

- **pendulum_wave**: pendulum i makes base+i swings per cycle, so all realign at the end
  (halfway: two rows). Note at each swing turn on the right; countdown before the realign.
- **spirograph**: gear rolls inside a ring with coprime tooth counts, 2-3 layers; each layer
  closes exactly (counter "turn k of r"); notes at petal tips.
- **times_table**: N dots on a circle, dot n joined to dot n*k; k glides between stops
  (counting / fibonacci / primes / odd / doubling, up to x16 so shapes stay clear); x2 heart, x3 kidney, xk = k-1 petals.
- **galton_board**: balls fall through rows of pegs (50/50 or leaning), stacks build a bell
  curve; the expected curve is traced at the end.

## Never the same video twice (bot/recipes.py)
- Each concept lists FINGERPRINT keys; fingerprint = concept + palette + those values.
- `new()` rerolls (up to 200 tries) until the fingerprint is not in recipes/done or queue.
- `choose_concept`: exclude the last video's family; pick the least recently used concept.

## Checks
Unit tests per concept (valid frames, sorted events, payoff property: pendulums realign,
spirograph closes, galton balls all land, times-table stops), fingerprints unique, families
rotate. Then test videos to Drive with links. No upload.

## Step 2 (built 3 Dec 2026, owner: "build step 2 ... complex, dynamic or 3D")
- Owner dropped oval_meet, breaking_walls and arc_spiral ("not making any sense"): deleted
  with the focal engine. 13 concepts remain, 5 families (new family **space** = 3D).
- pendulums: double_pendulum (RK4, real equations; split moment measured), harmonograph (3D).
- gears: fourier_draw (DFT circles, more each round), planet_orbits (real periods; drop at
  every conjunction; text states the real line interval and number of conjunctions).
- numbers: chaos_game (triangle/square/pentagon/hexagon rules; dots splatted to the trail),
  sunflower (angle slides through 4/3/8-arm fractions to the golden angle).
- bouncing: billiards (same balls, circle or ellipse vs stadium: order vs chaos).
- space: lorenz (3D, thousands of points, faint butterfly from frame 0), torus_knot (3D).
- Renderer: FrameSpec.points (vectorised dot splat). bot/sim/view3d.py: orbit camera with
  perspective and depth shading.
