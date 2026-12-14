# Orbisonic: the "satisfying" video format (6 Dec 2026)

Owner's brief, in their words: show a 2–4 s glimpse of the finished complex, dynamic pattern
first; then start simple and build step by step to a complex AND moving structure; satisfying
and relaxing first (the maths stays behind it); proper calm music; the picture must not look
dull; the pattern sits higher on the screen; short, simple, curiosity titles (reference style:
"Can the Ball Escape All 1991 Rings? 😳", in our own words). Recamán-style videos are retired.
Owner's choices: approach B (each pattern designed on its own), calm piano + soft pads made in
code, 40 s videos. Daily uploads stay paused (UPLOAD_ENABLED=false) until the owner approves a
test video.

## Timeline of every video (40 s)

| time | part | rule |
|---|---|---|
| 0–3 s | hook | the FINISHED pattern, complex and moving (3D turn + light wave); teaser line |
| 3–4 s | reset | soft fade to the empty start |
| 4–30 s | build | starts with one line / dot; speeds up step by step; counter climbs |
| 30–37 s | alive | finished structure tilts and turns in 3D, a light wave runs along it, it breathes |
| 37–40 s | ending | short line; music resolves |

## Shared parts (built once)

- **Picture**: render 1440×2560 at 60 fps (YouTube streams higher-resolution uploads at better
  quality). Thicker lines (scale with width), brighter exposure, richer ice-blue colours, a less
  murky background; x264 crf 17. Pattern centre at ~45 % of the height (was ~57 %).
- **Music** (bot/sound.py, style "piano"): warm pads + a soft piano melody (new melody per
  seed, from a calm major/lydian scale), quiet at the start, growing with the build, fullest in
  the "alive" part, resolving at the end. Pattern events add soft piano notes, never clicks.
  No booms, risers or noise.
- **3D finale helper** (bot/sim/alive.py): takes the finished drawing as polylines (and/or
  points) in 2D, places it on a plane, tilts/turns it in 3D with perspective and depth shading,
  adds a travelling light wave along each line and a gentle breathing scale. Used by the hook
  and the finale of every pattern.
- **Titles**: short curiosity titles per pattern, plus per-pattern tags and hashtags (kept).

## The four patterns

1. **Gear Bloom** (spirograph): one gear draws one petal slowly; it speeds up; petals multiply;
   a second gear layers a new lace; counter of petals (100–240). Finale: the lace tilts and
   turns in 3D, breathing, with a light wave.
2. **Planet Flower** (planet_orbits): two real planets orbit the Sun; one line joins them;
   lines are added every few days and pile into a flower. Finale: orbits fade; the flower lifts
   and spins in 3D.
3. **Morphing Times Table** (times_table): dots on a circle; the first lines form a heart; the
   multiplier then flows smoothly (heart → kidney → flowers with more petals), always moving.
   Finale: it keeps morphing while tilted in 3D.
4. **Fractal from Chaos** (chaos_game): one dot jumps; dots speed up until a fractal appears.
   Finale: the fractal tilts in 3D with layers at different depths, turning slowly.

## Order of work and checks

1. Shared parts + Gear Bloom → one test video → owner checks.
2. After approval: the other three, each previewed before the owner sees it.
3. Owner approves → ACTIVE list = the four patterns → UPLOAD_ENABLED=true.

Every pattern keeps: exactly one "burst" event (the finale start), contiguous music sections,
a non-empty first frame (the hook), question/counter text on every frame, and the existing
tests; new tests cover the hook (first frame already shows the finished drawing), the 3D
helper (finite output, depth shading in range) and the piano music (no silence after 0.5 s,
no clipping).
