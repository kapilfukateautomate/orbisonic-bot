# Orbisonic bot — design

Date: 2026-12-03 · Status: draft for owner review

## 1. Goal

A fully automatic, cloud-only bot that makes and posts **one ~40-second physics-simulation
YouTube Short per day** to the **Orbisonic** channel (@orbisonic, `UCc-J1Htfr7k4KPcYMuSE4vg`).

Style (owner's reference clips + the genre leader the owner pointed to):
- black background, glowing neon shapes, rainbow-coloured balls whose **trails stay on screen**;
- a question at the top ("Do they all meet at one point?"-type) and a big yellow **ball counter**;
- escalation: the number of balls **doubles** every round until the screen is a bright web,
  ending in a glowing climax;
- **every bounce plays a note** ("sound on" is part of the hook);
- no voice, no stock footage, no face — every frame and every sound is made by code.

Success = a video a day uploads with no owner work, each looks and sounds as good as the
reference clips, and the channel's titles, descriptions and setups are its own (not copied from
any other channel — avoids YouTube's "repetitive / reused content" problem).

## 2. Hard rules (from the owner)

- Everything runs in **GitHub Actions**; nothing is installed or stored on the owner's laptop.
- Repo: **`this repo`, private**, on its own GitHub account (own 2,000
  free Actions minutes; the sister channel's minutes are untouched).
- **the sister channel (`the sister channel's bot (separate repo)`) is never changed.** Code is copied from it once,
  with fresh git history — none of its scripts, reports, stats or history come along.
- Before any upload, the first test videos go to Drive only and the owner approves them.
- Owner is not a developer: every manual step is given click by click, with warnings before any
  screen that shows a secret.

## 3. What is reused from the sister channel bot (copied, then trimmed/renamed)

| Module | Kept for | Changes |
|---|---|---|
| `bot/youtube.py` | connect, resumable upload with retries, publishAt, playlist, comment | category Science & Technology (28); `containsSyntheticMedia: false` (code animation, not realistic AI media); playlists by concept; no captions/localizations |
| `bot/schedule.py` | "book the earliest empty slot of the next 24 h" | one daily slot (time chosen in §7) |
| `bot/quota.py` | daily YouTube quota guard | shared with the sister channel, see §6 |
| `bot/drive.py` | Drive helpers | root folder **"Orbisonic"**, subfolders `finished/`, `temp/` only |
| `bot/uploadlog.py` | never upload the same video twice | log in "Orbisonic/" |
| `bot/cleanup.py` | delete videos confirmed on YouTube after 3 days, folder cap | cap 3 GB (clean from 2.5 GB to 2 GB) |
| `bot/daily.py` + `daily-short.yml` | daily run: pick → render → Drive → upload → mark done | recipes instead of scripts; no voice/footage steps |
| `.github/actions/setup-bot` | Python + ffmpeg setup | no voice models, no extra fonts beyond one bold font |

Removed entirely: scripts and both script writers, voice (Kokoro/Piper/edge-tts/whisper),
stock footage, captions, music, fact-check rules, trending/viral/SEO research, owner uploads,
Mixkit, thumbnails backfill, the dashboard, growth analyst (comes back in phase 2, §9).

## 4. New parts

### 4.1 Recipes (instead of scripts)
`recipes/queue/*.json` → `recipes/done/` (with the YouTube video ID), same flow as scripts.
A recipe = concept name + parameters + seed + text:

```json
{ "concept": "oval_meet", "seed": 48213, "palette": "rainbow", "wall_color": "#ff4fd8",
  "aspect": 1.55, "start_balls": 2, "rounds": 12, "duration_s": 40,
  "question": "Do they all meet at one point?",
  "title": "...", "description": "...", "tags": ["..."] }
```

`bot/recipes.py new --count N` **invents** recipes: picks a concept the channel hasn't used in
its last 2 videos, random-but-valid parameters from that concept's ranges, and a title from
Orbisonic's own title patterns (§4.5). The daily workflow tops the queue up to 7 by itself, so
the queue never runs empty. The owner can also drop hand-written recipes in.

### 4.2 Physics engine (`bot/sim/`)
Event-based and exact (no tiny time steps): balls move in straight lines at constant speed;
for each ball the next wall hit is found analytically (ray vs ellipse / circle-arc / line),
reflected about the wall's normal, and the hit time + position + wall are recorded.
Positions for any frame are interpolated between events. This keeps "they all meet" exact:
in an ellipse every path from one focus to the other has the same length, so all balls arrive
at the same moment however many there are. Output: per-ball list of segments + list of bounce
events (time, x, y, wall id) for the renderer and the sound maker.

### 4.3 Concepts in version 1
1. **`oval_meet`** — balls fan out from the top focus of an oval, bounce once, all meet at the
   bottom focus; each meeting doubles the count (2 → 4 → … → ~8,000) and sends them back.
   Variants: oval shape, colour of the wall, start count, fan angle.
2. **`arc_spiral`** — arcs jump along a number line by a growing rule (Recamán-style
   sequence), then the points wind into a spiral and thousands of dots swirl into the centre
   and burst into light.
3. **`breaking_walls`** — like `oval_meet`, but at each meeting the current mirror/wall cracks
   and falls away and the balls continue into a bigger or differently shaped next room;
   escalation with destruction (the genre's best-performing pattern).

More concepts are added later as new files in `bot/sim/concepts/` without touching the rest.

### 4.4 Renderer (`bot/render.py`)
- 1080×1920, 30 fps, ~40 s, H.264 + AAC, piped straight into ffmpeg (no frame files on disk).
- Layers per frame: persistent **trail canvas** (each frame only the new trail pieces are
  added, so cost doesn't grow with time) + wall + balls with **glow** (blurred copy added on
  top) + text (question in white, counter in yellow, with thousands separators).
- Colour: each ball's hue from its starting angle → rainbow fans like the reference.
- Numpy + OpenCV; ball count capped per frame by drawing the trails of very large rounds as
  one batch of lines.
- Target render time: ≤ 15 min per video on a GitHub runner.

### 4.5 Sound (`bot/sound.py`)
- Every bounce event triggers a short soft pluck/bell note (synthesised with numpy: sine +
  harmonics + fast attack, smooth decay), pitch from a pentatonic scale chosen by where on the
  wall the ball hit, panned left/right by x position.
- When thousands of balls hit at once the notes are grouped per frame and volume-normalised so
  it swells instead of clipping; each meeting gets a deeper "arrival" tone.
- A light limiter on the final mix; loudness around −14 LUFS.

### 4.6 Text for YouTube (Orbisonic's own wording)
Title patterns (rotated, filled from the recipe): e.g. "Every ball starts at one dot. Watch
where they end up", "8,000 balls, one wall, one moment", "The wall breaks every round. Do they
still meet?". Description: 2–3 plain sentences explaining the real maths/physics of that
concept (why they all arrive together) + 5 hashtags (#shorts #physics #satisfying
#simulation #math). No text copied from other channels.

## 5. Daily flow (GitHub Actions, "Daily Short")

1. Cron once a day (plus a "Run workflow" button).
2. Top up `recipes/queue/` to 7 if lower (`bot/recipes.py new`).
3. Pick the oldest recipe → simulate → render → mux sound → MP4.
4. Save MP4 + metadata to Drive "Orbisonic/finished/".
5. Quota check (§6) → upload to Orbisonic with publishAt = next free slot → playlist.
6. Move recipe to `recipes/done/` with the video ID, commit to main.
7. Cleanup old Drive videos.

**Test mode** (`UPLOAD=false`, the default until the owner approves): steps 1–4 and 6 only —
the owner watches the MP4 in Drive. Switching to real uploads is one repo variable
(`UPLOAD_ENABLED=true`).

Failure handling (same as the sister channel): render/upload failure keeps the recipe in the queue
and the MP4 in Drive; the next run retries the upload only.

## 6. Logins, secrets and the shared YouTube quota

- Same Google Cloud project as the sister channel (already allowed to publish public videos; a new
  project would force every upload to private until a weeks-long API audit).
- Its daily quota (10,000 units) is **shared**. To keep the two bots from running each other
  out, Orbisonic writes every unit it spends into the existing quota log
  ("the sister channel/quota-log.json") as ordinary entries (not as "bot videos"), and only uploads
  if the log shows enough spare units. the sister channel's own code already re-reads this file
  before every upload, so it sees Orbisonic's usage without any change to its code.
  Orbisonic's cost: ~1,700 units/day (upload 1,600 + playlist/list calls).
- Secrets in the new repo (set by the owner in GitHub, never shown in chat):
  - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` — the same OAuth client as the sister channel
    (a new client secret can be added to that client in Google Cloud if the old one isn't saved).
  - `GOOGLE_REFRESH_TOKEN_YT` — **new**, made by signing in and choosing the **Orbisonic**
    channel (can only upload to Orbisonic).
  - `GOOGLE_REFRESH_TOKEN_DRIVE` — **new**, Drive permission on the Google account that holds
    the "the sister channel" Drive folder (needed for the shared quota log; Orbisonic's files go
    in a separate "Orbisonic" folder there).
- Owner does two click-throughs (YouTube and Drive) with step-by-step instructions.

## 7. Schedule

One slot per day. Default **1:00 PM India time** is the sister channel's slot, so Orbisonic uses
**6:30 PM India time (8:00 AM US Eastern)** — satisfying-physics audiences are global and
largely US/Europe. Changeable in `bot/schedule.py`.

## 8. Testing

- Unit tests (pytest, run in Actions on every PR): ellipse reflection sends every ray from one
  focus through the other; all balls of a round arrive within one frame of each other; event
  times are monotonic; recipe generator only makes valid recipes; quota guard refuses when
  spare is too low; title length ≤ 100.
- "Make test video" workflow: renders one recipe at full quality, saves to Drive, never uploads,
  reports render time and file size.
- Owner approval of 2–3 test videos before `UPLOAD_ENABLED=true`.

## 9. Later (not in version 1)

Stats + growth analyst adapted to Orbisonic (after ~2 weeks of data), more concepts (orbits,
pendulum waves, music-melody bounces), 2 videos/day if quota and results allow, a second
Google Cloud project if the channel outgrows the shared quota.
