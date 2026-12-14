# Orbisonic bot

Makes one ~40-second physics-simulation Short a day for the **Orbisonic** YouTube channel
and uploads it. Everything runs in GitHub Actions — nothing on anyone's laptop.

Every frame and every sound is made by code: balls bounce in glowing shapes, their trails
stay on screen, every bounce plays a note, and the count doubles until the screen is a web
of light.

## How it works

| Step | Where |
|---|---|
| Invent video ideas ("recipes"), keep 7 in the queue | `bot/recipes.py` → `recipes/queue/` |
| Simulate the physics exactly | `bot/sim/` (concepts in `bot/sim/concepts/`) |
| Make the sound (a note per bounce) | `bot/sound.py` |
| Draw the frames and encode the MP4 | `bot/render.py` |
| Save to Drive, upload to YouTube, schedule | `bot/make_video.py`, `bot/youtube.py`, `bot/schedule.py` |
| Share the YouTube quota with the sister channel | `bot/quota.py` |
| Daily run | `bot/daily.py`, `.github/workflows/daily-short.yml` |

## Workflows

- **Make test video** — renders test videos (never uploaded). Download from the run page →
  Artifacts.
- **Daily Short** — the daily video. Does nothing until the repo variable `UPLOAD_ENABLED`
  is `true`.
- **Tests** — unit tests on every push.

## Video ideas (concepts)

- `pendulum_wave`
- `spirograph`
- `times_table`
- `double_pendulum`
- `harmonograph`
- `fourier_draw`
- `planet_orbits`
- `chaos_game`
- `sunflower`
- `billiards`
- `lorenz`
- `torus_knot`

Add one: a new module in `bot/sim/concepts/` with `NAME`, `random_params(rng)`,
`final_count(recipe)`, `build(recipe, w, h, fps)`; list it in `concepts/__init__.py`; add
titles/description in `bot/texts.py`.

Setup for the owner: see [SETUP.md](SETUP.md).
