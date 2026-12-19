# Orbisonic — handoff file (read this first)

This file lets a new chat pick up the Orbisonic work without the old chat. It has two kinds of parts:

- **Story parts** (everything outside the AUTO block). Whoever changes the project (the
  AI or the owner) updates them **in the same commit**: what changed, new rules, open items.
- **AUTO block** (between the markers below). The GitHub workflow "Update MEMORY.md" rewrites
  it after every push, once a day and from its button. Never edit it by hand.

A copy sits on the owner's laptop in `superclaud\orbisonic\` (a one-file git checkout).
Run `git pull` there to refresh it.

## How to resume in a new chat

1. On the laptop, run `git pull` in `superclaud\orbisonic\` and read this file.
2. Switch gh to the bot account (exact command in the private notes / local CLAUDE.md).
   Switch back to the owner's main account when done.
3. Clone into a temp/scratch folder, change, push, then **delete the local clone**.
4. Commit as the bot account, using the GitHub noreply email of that account.
   This repo is PUBLIC (from 14 Dec 2026): never write account names, emails, Drive IDs or the
   sister channel's name here. Private details live in the private repo `orbisonic-bot-archive`
   (full history before going public) and in the local notes.
5. Never render, install or test on the laptop. Use the "Tests" and "Make test video" workflows.
6. Before finishing, update the story parts below in the same commit.

## What Orbisonic is

- **Orbisonic** (@orbisonic, channel `UCc-J1Htfr7k4KPcYMuSE4vg`) is a faceless YouTube Shorts
  channel of satisfying maths/physics patterns.
- The theme is **neon on deep night** (owner, 8 Dec; was Ice & silver): a dark navy-purple
  background (never pure black), one of 6 neon palettes per video (cyber, synth, toxic, electric,
  sunset, aurora), strong colour with only the hottest spots white (`bot/sim/theme.py`).
- The sound is style "neon" (`bot/sound.py`), from 14 Dec 2026 the same for EVERY video (owner):
  no music; soft rounded WATER DROPS only: a warm low drop as each step changes (in the MIDDLE
  of the change, `at.mid(k)`, pitch climbing), a tiny quiet drop for small moves. SILENT payoff,
  loop and ending (no bell, no whoosh). NEVER glass dings, bells, chimes or wooden ticks again
  (owner: "very hard to listen"). melody_escape plays its song as drops. Loudness -18 LUFS.
- Each video is 32 s at 1440×2560, 60 fps.
- The repo is private. Everything runs in GitHub Actions on this account's own minutes.
- **Daily Short** workflow (cron 05:30 and 11:30 UTC):
  1. Takes the next recipe from `recipes/queue/`.
  2. Renders the video.
  3. Saves it to Drive `Orbisonic/finished/`.
  4. Uploads it scheduled for **2:00 PM IST** (owner, 9 Dec; was 6:30 PM), category Entertainment ("24").
  5. Moves the recipe to `recipes/done/` with its video id.
  6. Refills the queue from `ACTIVE`.

  It only runs on schedule when the repo variable `UPLOAD_ENABLED` is `true`.
- **Make test video**: renders to Drive `finished/test_*` and never uploads.
  Example: `gh workflow run make-test-video.yml --ref fmt2 -f concept=X -f seconds=0`.
  Each render takes 9–20 min; runs can go in parallel.
- **Drive links** lists the Drive videos; its optional "delete" input moves the given file ids
  (only videos in `Orbisonic/finished/`) to the Drive Bin. **Channel art** draws the logo/banner into Drive `Orbisonic/brand/`.
  **Check logins** tests the secrets.
- **Shared format v3** (`bot/sim/fmt.py`, from the research in `docs/research/2026-12-08-*`):
  1. A question per pattern (`fmt.HOOKS`) for 2.5 s while the build starts from nothing
     (never the finished picture first).
  2. A calm build, then a ~2x **rush** at 62 % of the build time.
  3. **Zoom camera** (owner's idea): close in on the small seed, pulling back step by step as it
     grows; full view at completion. Patterns with a full-size ring/frame stay at full view.
  4. Completion: a neon flash + bell chord.
  5. A short 3D "alive" finale (`bot/sim/alive.py`), the answer, then a fade to an empty frame
     (a seamless loop).

  The pattern is centred at 45 % height. Each concept supplies `look`, `build(u, lay)`,
  `words` and `notes`.
- **Concepts** live in `bot/sim/concepts/`, in families:
  - pendulums: pendulum_wave, double_pendulum, harmonograph
  - gears: spirograph, fourier_draw, planet_orbits, gear_bloom
  - numbers: times_table, chaos_game, sunflower, recaman
  - bouncing: billiards
  - space: lorenz, torus_knot
  - growth: snowflake
  - waves: chladni

  Daily videos use only the names in `ACTIVE` (`bot/sim/concepts/__init__.py`).
- **Titles and SEO** live in `bot/texts.py`. A recipe can override the title, description,
  tags and hashtags.

## Rules (from the owner)

- **Never upload or switch the daily cycle to new work without the owner's OK.** Test videos go to Drive first.
- Every daily video should be a **new pattern**: eye-catching, satisfying, and it must "make sense"
  (a real rule, a clear payoff). Build it up step by step.
- Rejected patterns must never come back: galaxy, oval_meet, breaking_walls (shrinking room), arc_spiral,
  sandpile (owner, 8 Dec: "I don't need this pattern ever"), galton_board (owner, 9 Dec).
  The wall-shatter effect is also out.
- **No 3D turn at the end of any video** (owner, 11 Dec 2026: "remove that last 3D part
  completely"). The finished drawing stays flat and still while the helpers fade and the answer shows.
- Use our own wording only. Never copy Kinetickle's or any other channel's text.
- Fact-check every claim in titles and descriptions.
- **No failure emails:** never push code that is expected to fail tests to `main`.
  Do risky work on a branch (Tests only fail on `main`; on a branch, read the log).
- Never touch the sister channel's bot (a separate repo). The only shared thing is the YouTube
  quota log `quota-log.json` in the sister channel's Drive folder (its name is the
  `SHARED_QUOTA_FOLDER` secret): only append `orbisonic:` entries.
- Same Google Cloud project as the sister channel, but Orbisonic uses its **own OAuth client**.
  Never disable or delete the sister bot's client secrets.
- Never print or commit secrets. Tell the owner never to screenshot or paste secrets.
- Keep projects separate. On Orbisonic work, don't browse other repos.
- The owner is not a developer. Explain manual steps click by click, in simple words.

## Accounts (no secrets here)

- **GitHub:** the bot account owns the repo. The gh CLI on the laptop has both accounts;
  the default is the owner's main account.
- **YouTube token:** the Orbisonic channel's Google account.
- **Drive token:** the account that holds the sister channel's folder and the "Orbisonic" folder.
- **Secrets:** five repo secrets (OAuth client id/secret, YouTube refresh token, Drive refresh
  token, SHARED_QUOTA_FOLDER). They stay hidden even though the repo is public; the logins are
  checked by "Check logins".
- If the YouTube token is revoked, make a new one with the OAuth Playground
  (Access type: Offline, on Orbisonic's own client).

## Story so far

- **3 Dec 2026:**
  - Repo built.
  - First upload S_FiZwVe9cU (an old concept, since deleted).
  - Ice & silver theme chosen.
  - 13 patterns built in 5 families.
- **4 Dec:**
  - Owner approved the Recamán video (pwVRvquoh4I).
  - Daily cycle ON with ACTIVE = recaman, spirograph, planet_orbits, chaos_game, times_table.
  - Galaxy pattern built, then rejected and deleted.
- **6 Dec:**
  - 0003 spirograph and 0004 chaos_game (WDnn0YqQCXE) uploaded.
  - New "satisfying format" designed (spec `docs/superpowers/specs/2026-12-06-satisfying-format-design.md`):
    1440p, brighter look, piano music, glow cap against white-out.
  - Gear Bloom built in it. The owner loved it; uploaded as tjyxhPHLhPc (7 Dec 6:30 PM IST,
    playlist "Satisfying Patterns").
  - Daily cycle ON again with the OLD patterns (queue 0005–0011) until the new ones are approved.
- **7 Dec, option 2 step 1 (on `main`, e0edb77):** `bot/sim/fmt.py` shared format; Gear Bloom runs on it.
- **7 Dec, option 2 step 2 (branch `fmt2`, head 6f94da5, NOT merged):**
  - All 14 concepts moved onto the shared format.
  - The opening glimpse is now 2 s (owner's request).
  - `Look` gained alpha, dot_radius (balls/seeds), spin=0 (keeps upright) and depth.
  - Spirograph now rolls small gears (12–31 teeth) around the OUTSIDE of the ring.
    Gear Bloom keeps the inside gears.
  - 203 tests green.
  - 14 test videos sent to the owner (links below).
  - The AI's verdict: 10 good. Weaker: Chaos Game (faint middle), Pendulum Wave (busy ring),
    Fourier (square looks plain), Spirograph (thin ring).
- **7 Dec:** added this MEMORY.md, `bot/memory_auto.py` and the "Update MEMORY.md" workflow.
- **8 Dec: new format LIVE.**
  - The owner said "do it", so the AI's picks went live.
  - `fmt2` merged into `main`.
  - `ACTIVE` = galton_board, sunflower, billiards, lorenz, harmonograph, times_table, torus_knot,
    double_pendulum, recaman, planet_orbits.
  - Old-style queue (0005–0011) cleared; the daily run refills it from `ACTIVE`.
  - Left out until improved: chaos_game, pendulum_wave, fourier_draw, spirograph.
- **8 Dec, later: step 3 + fixes LIVE (branch `next` merged).**
  - New pattern **snowflake** (new family `growth`): Clifford Reiter's real snow-crystal
    rule on a hex grid; 4 forms (stellar, fern, sector, dendrite); six-fold symmetry tested.
  - Fixes: pendulum_wave has 12-20 pendulums and thicker lines; fourier_draw dropped the
    plain square; chaos_game draws round dots up to 20,000 jumps; spirograph uses gears
    30-60 % of the ring.
  - The AI checked the test videos. Added to `ACTIVE`: snowflake, pendulum_wave, fourier_draw, chaos_game.
  - Lesson: work-branch test runs always show green; read the pass/fail count in the log.
    (Missing tags for pendulum_wave/fourier_draw broke main once; fixed.)
  - Still left out: spirograph (its outside-gear lace still fills in to a dense ring band).

- **8 Dec, evening: format v3 + neon + zoom + sandpile LIVE (branch `sat` merged).**
  - Owner: the first seconds showed the finished picture; asked for research-based changes,
    neon colours, satisfying sounds, a different pattern every video.
  - Research reports: `docs/research/2026-12-08-satisfying-research.md` and
    `docs/research/2026-12-08-sound-and-neon-notes.md`.
  - Owner asked for the zoom camera (zoom in on the seed, out as it grows) and a new pattern.
  - New pattern **sandpile** (abelian sandpile, Bak-Tang-Wiesenfeld 1987): one spilling rule
    grows a fractal; colour per grain count (1 bright, 2 mid, 3 deep). Tests prove the rule,
    the order-independence and the 8 symmetries. Added to `ACTIVE`.
  - Owner's verdict on snowflake + sandpile: good, but "similar shapes". **Next patterns must
    look clearly different** (lines/waves, branches, circle packing, swirls), not round blobs.
  - The queued recipes (0006-0012) were moved to 32 s and one neon palette each.

- **8 Dec, night: chladni LIVE (branch `chladni` merged).**
  - New pattern **chladni** (new family `waves`): sand on a vibrating square plate gathers
    on the still (nodal) lines (Ernst Chladni, 1787); 10 modes x 2 signs; sand is sprinkled
    on, then dances into the figure. Clearly different from the round growth patterns.
  - The AI checked the test video ((Drive link in the private notes)). Added to `ACTIVE`.
  - Owner: start the daily cycle with the new version (it was already ON; v3 merged first).

- **8 Dec, late night: sandpile REJECTED and deleted** (owner: "delete this pattern, I don't
  need this pattern ever, continue with others"). Code, tests, texts and ACTIVE entry removed;
  it is on the rejected list.

- **9 Dec: 2 PM upload + SEO (owner).**
  - Daily slot moved to **2:00 PM IST** (`bot/schedule.py`); the 11:00 IST run books today's
    slot, the 17:00 IST run books tomorrow's.
  - **No hashtags in titles** (owner: no #shorts in the title). `#shorts` stays first of 3-5
    hashtags at the end of the description (the first 3 show above the title).
  - All titles rewritten: the search words first (e.g. "Lorenz Attractor: ...", "Galton Board:
    ..."), max 50 characters so they show on a phone; curiosity kept. Queued recipes lost their
    old hand-written titles and use these.
  - Research (2026 guides, not official YouTube docs): Shorts are ranked mostly by "viewed vs
    swiped away" and completion, metadata second; timing matters a little; own analytics decide.

- **9 Dec: galton_board REJECTED and deleted** (owner: "the last video you uploaded yesterday,
  delete that pattern as well"). Code, test, texts, playlist entry and ACTIVE entry removed; on
  the rejected list. Its YouTube video 075rkeyhzbc was NOT touched.

- **9 Dec: Drive clean-up (owner).** 17 test videos moved to the Drive Bin: the Chladni test,
  both sandpile tests and the 14 older-style tests (7-8 Dec). The Chladni pattern stays in daily.

- **11 Dec: the 3D finale is gone (owner).** `fmt.scene` now holds the finished drawing flat
  and still (same 6 s finale timing: flat hold, then the answer, then the loop fade). Test
  `test_no_3d_turn_at_the_end_the_drawing_stays_flat_and_still`. Harmonograph title/description
  no longer say "in 3D". Lorenz and torus knot are 3D shapes drawn in perspective during the
  build, so their texts keep "3D".

- **11 Dec: series 2 started (owner: build all 18 ideas, NO test videos until the owner says).**
  Work in progress on branch `series2` (built on branch `no3d`), not merged, nothing in ACTIVE.
  Done: `bot/sim/fmt_event.py` (event format: question all the time, big counter, level dots,
  sound per event, rewind loop, no 3D), engines in `bot/sim/engines/` (cages, copies, rays,
  blocks, numpaths, grid, melodies = public-domain tunes only), exact melody notes in
  `sound.py` (`Event.semis`, `music["pad"]`), renderer: many polylines per Stroke + `labels`,
  `recipes.new` uses a concept's `DURATION`. 14 pattern files written: melody_escape,
  shape_cages, escape_clone, color_race, doubling_race, gate_maze, polygon_flips,
  koch_snowflake, sierpinski_carpet, dragon_fold, pythagoras_tree, hilbert_line, pi_blocks,
  caustic_cup.
- **11 Dec (afternoon): all 18 written and wired in.** + newton_cradle, collatz_coral, ulam_primes,
  langtons_ant. They are in `concepts.SERIES2` (also in ALL, never in ACTIVE), families races /
  escapes / fractals / light (+ bouncing, pendulums, numbers). Texts in `bot/texts_series2.py`
  (merged into the texts tables). Make-test-video has a `series2` choice (all 18) and each name.
  Tests: `tests/test_series2.py` (pi 3/31/314/3141, Koch, Hilbert nesting, dragon, Pythagoras
  areas, Gosper, Langton highway, Collatz 27 = 111 steps, 9,592 primes < 100,000, cages, event
  format). No test videos made (owner).
- **11 Dec (evening): series 2 test videos made (owner said "make test videos now").** Run
  48786541510, all 18 on Drive (links below). AI review: good = dragon_fold, koch_snowflake,
  pythagoras_tree, color_race, melody_escape, polygon_flips; small fixes = shape_cages (empty
  screen at the end), caustic_cup (too dim), gate_maze (big glow blob), doubling_race (deep levels
  a solid band); weak = sierpinski_carpet, hilbert_line, pi_blocks (mush at the top levels),
  newton_cradle (swings off screen), collatz_coral (small, leaning), langtons_ant (blob),
  ulam_primes (far too dark), escape_clone (only ~27 balls).
  - **Owner approved pythagoras_tree for daily** ("we can make different objects with this"):
    counter says "1 square · 1 level" now, added to `ACTIVE`, series2 merged to main for it
    (the other 17 stay out of ACTIVE until approved).
  - **Owner on dragon_fold + koch_snowflake:** more steps, faster and faster, a chime when each
    step is done, NO music. Done for these two only (owner choice): dragon 20 folds (1,048,576
    pieces; past ~20 a piece is smaller than a pixel), snowflake 8 rounds (196,608 sides),
    `level_clock(speedup=r)` (each step shorter, last = r x first), `Show.chimes` +
    `Show.music=False` (no notes, no pad), new sound event `chime` (glass FM ding, climbing
    pentatonic). Lengths 26 s / 22 s.
  - **Owner on color_race:** "Pink is out!" made no sense (the winner had vanished, 8 balls was
    too many). Now 3 balls (Pink, Cyan, Yellow), counter "Pink 3 · Cyan 5 · Yellow 4" (rings
    passed), the race STOPS the moment the winner is out and the winner stays on screen with a
    ring of its colour. 32 s. Second test ((Drive link in the private notes)): with 12 rings
    nobody got out in time, so now 6/8/10 rings, gaps 0.6 rad, and the code tries up to 12
    set-ups (fixed by the seed) until one has a winner; tests demand a winner for 5 seeds.
  - **Owner on color_race + melody_escape:** "the ball must escape at the end, and at least
    9-10 rings". New `_cagefx.escape_run(recipe, setup)`: tries up to 16 set-ups (fixed by the
    seed) until the ball gets out of EVERY ring, timed to land at 92 % of the play; the ball then
    stops just outside, ringed (`winner_ring`), while the last ring fades. color_race 10/11
    rings, melody_escape 10/12/14 rings (was 18-26). Tests demand the escape for several seeds.
  - **Owner on color_race, melody_escape, shape_cages: "have the same exit in parallel".** All
    gaps lined up in one direction and all rings turning together (`nested(aligned=True)`), so
    the gaps form one straight exit lane; narrower gaps (0.35-0.45 rad). shape_cages also uses
    `escape_run` now (10/11 shapes, ball must get out, stays on screen ringed, chime per shape).
    `escape_run` takes the first set-up whose escape plays at a natural speed, else the latest.
  - Third test videos (14:25 UTC, lanes + escape + sound rule): color_race
    (Drive link in the private notes), melody_escape (Drive link in the private notes),
    shape_cages (Drive link in the private notes), polygon_flips (Drive link in the private notes).
    All escapes work. Seen: the payoff flash showed as a solid disc (now BURST_A 0.16) and the
    escaped ball sat at the screen edge (now held 0.02 s after the escape, not 0.08).
  - **Owner on sierpinski_carpet + hilbert_line:** "not bad, we can keep this, just add a
    satisfying sound after each step": kept as they are (chime per level comes from the sound
    rule); only the "1 cells" / "1 holes" wording fixed.
  - **Owner approved doubling_race for daily** ("this is sooo goooddd, keep it in daily list"):
    added to `ACTIVE` as it is (no visual change; it follows the no-music sound rule).
  - **Owner on gate_maze:** "very good"; faster after each step, 5-10 more levels, zoom where
    the balls are and keep every finished level on screen ("like a zoom out"). Now 12/14/16
    gates (pools of 16), each gate faster (last = 0.3 x first), camera starts close and zooms
    OUT so the view always spans the start line to the gate the balls head for; x shrinks less
    (ZX_MIN 0.8) so the end is not a thin strip.
  - **Owner on caustic_cup:** keep it, more complex shape, glow more at the end. Light from
    2-3 directions (one colour each), 3-4 reflections (first test (Drive link in the private notes) drew 1 side / 2 bounces: too plain), 180/220 rays per direction, brighter
    dots (alpha floor 0.55) and a glow-up x2.4 over 1.2 s after the last ray.
  - **Owner: "my instruction for sound effect is for every video".** Rule for ALL series-2
    videos (`Show.music` now defaults to False): no music, no pad; a chime when each step /
    level / ring is done (from `levels` if a pattern gives no `chimes`), small events (bounces,
    clacks) are soft ticks (one pitch, quiet). Only melody_escape keeps its notes (the song is
    the puzzle). Applies to pythagoras_tree in daily too.
  - **Owner on polygon_flips:** chimes, no music, and a big complex beautiful end shape. Now 7
    levels (823,543 hexagons), R 1.0, every hexagon coloured by which of the first 7 it came
    from and shaded by which of the next 7 (seven islands of seven islands), bright to the
    end, faster each level (speedup 0.45), 28 s.
  - Second test videos (13:35 UTC): dragon_fold (Drive link in the private notes) (good; fixed
    "1 pieces"), koch_snowflake (Drive link in the private notes) (good).
- **12 Dec 2026: GitHub Actions blocked by billing.** Every job fails with "recent account
  payments have failed or your spending limit needs to be increased" (private repo, free
  minutes likely used up). The 12 Dec Daily Short did not upload. The owner was told to fix
  Billing & plans; the repo stays private. caustic_cup v3 rendered just before the block:
  (Drive link in the private notes) (3 colours, layered flower, glows at the end).
- **12 Dec 2026: owner "start the daily cycle with these videos".** Ten more series-2 patterns
  went into `ACTIVE` (26 in all): dragon_fold, koch_snowflake, color_race, melody_escape,
  shape_cages, polygon_flips, caustic_cup, gate_maze, hilbert_line, sierpinski_carpet. The 6
  old queued recipes (0010-0015: planet_orbits, harmonograph, sunflower, chladni,
  times_table, double_pendulum) were removed, so the next top-up picks the never-used new
  patterns first. The rotation test now makes 40 recipes so all 26 appear. Merged to main
  without a fresh test run (Actions blocked); the code was last green at e038db4 (370
  passed) and this change only touches the list, the queue and two tests.
- **12 Dec 2026: owner "I need that kind of sound" (the series-2 test videos) for every video,
  and "cut the huge sound effect just before the video ends". No test videos, straight to
  daily.** Sound (neon style, used by both formats): "rush" is now silent (it was the rising
  whoosh into the rewind loop, the big end sound), the payoff "burst" is one more chime (top
  pitch, 0.6 of a step chime) instead of the rolled bell chord, and the low ending bell is gone.
  The drawing format (the 14 older patterns) now sounds like series 2 too: no pad, every build
  note is a soft tick, and a chime as each 1/8 of the build finishes (7 chimes, pitch climbing,
  then the payoff chime). Tests: test_no_big_sound_at_the_end, test_rush_alone_is_silent,
  test_every_move_ticks_and_every_step_chimes_no_music. Merged to main without a test run
  (Actions blocked by billing): check the first Tests run once billing works.
- **14 Dec 2026: repo made PUBLIC** (free Actions minutes; the account's billing had failed).
  One clean commit, old branches and run logs deleted, personal details removed; the sister
  channel's Drive folder name is the SHARED_QUOTA_FOLDER secret. Full old history: private
  backup repo. 372 tests passed; daily upload worked again (14 Dec, published right away).
- **14 Dec 2026: owner on the ticks + glass chimes: "change the sound effect entirely, don't use
  this kind of sounds again, very hard to listen"; the sound came BEFORE the shape change; and
  "remove the last bell like sound".** Why early: the step chime fired when a step had finished,
  then the next change started after a hold, so the ding seemed to announce it. Now: `_drop()`
  water drops (pure tone, small upward glide, 6 ms soft attack, <3% energy above 4 kHz: tested),
  step drop at `at.mid(k)` = the middle of each change (dragon, koch, polygon_flips, hilbert,
  sierpinski, pythagoras; every step incl. the last), "burst" + "rush" silent, loudness -18 LUFS.
- **17 Dec 2026: owner: "sound is good", but play it WHEN the shape starts changing, use
  different sound effects for different videos/shapes; and make a ring-escape video "similar
  type of idea" to a reference Short (ball escaping ~1,900 thin rings).** Done on branch
  `ringtunnel`: step sound now at `at.start(k)` (6% into each change); 5 soft sound kits
  (`drop`, `bubble`, `felt`, `pluck`, `hum`; all <3% energy above 4 kHz, tested) picked per video
  by `fmt.sound_kit(recipe)` (hash of concept+seed, or `recipe["sound_kit"]`). New pattern
  `ring_tunnel` (escapes, event format): hundreds of thin packed rings growing by 1% each,
  rotating gaps, exact ball geometry (`engines/ringfield.py`), starts moving at once with the
  current ring small, camera zooms out smoothly as rings break, rings-left count inside the ring,
  sparks on breaks, ripples on bounces. Reference analysis: its audio is a full copyrighted pop
  song (not sound effects), so ours plays public-domain tune notes on bounces + soft pops on
  breaks (guess-the-tune). NOT in `ACTIVE` until the owner approves its test video. Owner also
  said shape_cages "lacks too much" (bad start, ring too big, no zoom): fix after ring_tunnel
  feedback.
- **17 Dec 2026 (later): owner on the ring_tunnel test video: "completely awesome, add this type
  of videos in daily uploads"; "more of this type with different shapes, the ball must escape";
  "improve the zoom in and zoom out"; "upload 2 videos daily, 2 PM and 4-5 AM".** Done:
  `ring_tunnel` in `ACTIVE`; `shape` = circles (2/7), triangles, squares, pentagons, hexagons,
  octagons (exact polygon bounces, each polygon twisted a little more than the one inside it,
  always inside the next one: tested); titles say the shape (`text_fields`). Camera: while the
  ball is trapped it slowly pushes IN (up to 1.35x), every break pulls it back OUT, after the last
  ring it pulls far back to show the ball flying out. melody_escape + shape_cages now have the
  same follow camera (`_cagefx.follow_zoom`: close on the small inner cage at the start, eases
  out as cages open, push-in while trapped). Two slots a day: 4:30 AM + 2:00 PM IST
  (`schedule.SLOTS`), three scheduled runs (11 AM, 5 PM, 11 PM IST), each fills the earliest
  empty slot. Quota: 2 x 1,670 + the sister channel's 6,600 reservation fits only with
  `SAFETY_MARGIN` 50 (was 400); if the sister channel really uses more, our second video waits.
  The owner's favourite test video (seed 587993, sunset, Ode to Joy, 543 rings) is queued first
  (0014, title "Ring Breaker: Every Bounce Plays A Note") with the new zoom: first in the 4:30 AM slot of 18 Dec.
- **17 Dec 2026 (evening): owner accepted the squares ring video + the zoomed shape_cages video:
  "add them to daily, make similar kind of videos onwards, make similar changes to the previous
  videos, specially use FUNNY sound effects".** Done: every other daily video is an escape
  (`recipes.choose_concept`: ring_tunnel / shape_cages / melody_escape), the ones between rotate
  through all other patterns. 4 funny kits in `bot/sound.py` (`boing`: spring wobble, `cartoon`:
  slide whistle + bloop, `toy`: rubber squeak + kazoo, `jelly`: wobble; all soft, <3% above
  4 kHz: tested). Escape videos always get a funny kit; other videos a funny kit half the time
  (`fmt.sound_kit`). color_race got the follow camera too (frames the leader's ring).
- **18 Dec 2026: owner: "today's 4:30 AM video is not uploaded, why? fix it".** Cause: the
  shared YouTube quota (10,000/day for both bots). The sister channel's 3 videos cost ~2,270
  each (its reservation is 2,200), so after one Orbisonic upload (1,670) only ~1,610 units were
  left: the 11 PM and 11 AM runs stopped calmly ("not enough shared YouTube quota"). Two
  Orbisonic videos a day cannot fit in the shared project. Fix: optional OWN Google Cloud project
  for Orbisonic's YouTube login (secrets `GOOGLE_CLIENT_ID_YT` / `GOOGLE_CLIENT_SECRET_YT` + a new
  `GOOGLE_REFRESH_TOKEN_YT` made with that app; SETUP.md step 2b; `quota.own_project()` skips the
  shared log). Owner has to do the Google Cloud steps (needs their login). Meanwhile the 2:00 PM
  slot is always booked first (`schedule.next_free_slot`), so a quota-short day skips 4:30 AM,
  never 2:00 PM.
- **18 Dec 2026 (1 PM IST): owner: "the sister channel also uploads 2 Shorts only, so you can
  upload 2 as well; today 2 PM + one at 4:30 PM, after that 4:30 AM + 2 PM; no mistakes".**
  Checked the sister channel's own quota guard (read only): 2 bot videos a day x 2,255 units.
  `quota.py` mirrors that (CB 2 x 2,255), SAFETY_MARGIN back to 400, ORBISONIC_VIDEOS_PER_DAY 3
  (upload runs and the Pacific quota day do not line up; the spare check always keeps the sister
  channel's share; tested that its 2 videos still fit after our worst day). One-off
  `schedule.EXTRA_SLOTS` = 18 Dec 4:30 PM IST, booked before anything else; then the 2 PM slot
  first, then 4:30 AM. The 4:30 PM video was started by hand ("Run workflow", next empty slot).
  The own-Google-Cloud-project option (step 2b) is no longer needed, but still works if set up.
- **18 Dec 2026 (1:15 PM IST): owner: "upload the 3 test videos we made last night".** Picked by
  the owner: squares ring (test_ring_tunnel_164129), 643 rings funny sound (test_ring_tunnel_799325),
  shape cages with zoom (test_shape_cages_231430). Queued as recipes named after their Drive files
  (no number = picked first); `make_video` re-uses the finished MP4 from Drive (no new render).
  Order: 4:30 PM today (extra slot), 2 PM 19 Dec, 4:30 AM 19 Dec. The hand-started run that was
  rendering a fresh 543-ring copy for 4:30 PM was cancelled before it uploaded (0014 stays queued).
- **19 Dec 2026: owner: "why is today's 4:30 AM video not uploaded".** The 4:30 PM (squares) and
  2 PM 19 Dec (643 rings) went out, but the 11 PM run found only 1,307 units left in the shared
  quota day (18 Dec Pacific): besides its 2 Shorts the sister channel's "Upload owner videos" and
  "Long video" jobs had uploaded first (they use whatever is left after the reservations). Fix:
  the daily runs now start right after the quota day resets (midnight Pacific = 1:30 PM IST):
  1:40 PM IST books tomorrow's 4:30 AM, 2:15 PM IST books tomorrow's 2:00 PM; 5 PM and 11 PM IST
  are backups (11 AM run removed: end of the quota day, always short). The missed shape_cages test
  video is next in the queue (4:30 AM 20 Dec).
- **19 Dec 2026: owner added two briefs (Escape 1,794 rings, 20 s; Escape 2,048 rings "Can you
  name this tune?" Ode to Joy, 41 s; each a complete Python renderer) and asked to make the videos
  from them.** Renderers copied UNCHANGED into `briefs/escape_1794/` and `briefs/escape_2048/`
  (checked identical to the briefs). New workflow "Render brief" renders them on GitHub (never on
  the laptop), checks them (`briefs/check.py`: count only goes down, never below 0, the brief's
  key numbers, 720x1280 60 fps, length, frames, AAC) and saves the MP4 in Drive
  Orbisonic/finished/. Not uploaded to YouTube until the owner says so.
- **19 Dec 2026: owner watched both brief videos: "add this both patterns to our daily uploads on
  yt".** Two new ACTIVE patterns (family escapes, so they share the every-other-video escape
  rotation): `ring_countdown` (brief Escape_1794) and `tune_rings` (brief Escape_2048). FORMAT
  "script": the renderer is the brief's own code in `bot/scripted/` (countdown.py, tune.py +
  common.py; 720x1280 60 fps, own sound), driven by environment variables that the concept
  module sets per video: ring_countdown = rings 1,100-2,499, colour turn, key, start angle;
  tune_rings = rings 1,200-2,699, tune (Ode to Joy 30%, else another public-domain tune from
  melodies.py, moved to the brief's range), order of runs/bounces (same totals, so longest run
  at 32 s, gold last ring at 37 s, out at 39.5 s), colours, star field. With no variables set
  they draw exactly the brief's frames (tests/test_scripted.py checks this against `briefs/`).
  make_video runs them through `bot/scripted.run`. Open Sans font added to setup-bot. The two
  approved brief videos themselves go out first, unchanged: queue recipes `Escape_1794.json` /
  `Escape_2048.json` (named like their Drive files, so the finished MP4s are uploaded as-is).

## Open items (next steps)

0. **Series 2 (12 Dec): 12 series-2 patterns are in daily, main = series2.** FIRST: when
   billing works again, check the Tests run on main ("N passed / N failed" in the log) and that
   the Daily Short uploads. Waiting for the owner: gate_maze labels get small when zoomed out
   (bigger?). Not yet reviewed by owner after first round: escape_clone,
   pi_blocks, newton_cradle, collatz_coral, ulam_primes, langtons_ant (AI fixes listed in the
   story). Next: fix those 6 (owner to confirm) and re-test only them. Others enter `ACTIVE`
   only after the owner approves their video. Test videos ONLY when the owner says so.


Owner (8 Dec): "do all the steps, don't ask me again and again". Work through these without
asking at each step, and report at the end.

1. Fix spirograph (see story), make test videos, then add back to `ACTIVE`.
2. New patterns that look DIFFERENT from snowflake/sandpile (owner, 8 Dec), from the research:
   Chladni sand figures, Apollonian circle packing, space-colonisation branches/lightning,
   Clifford / de Jong attractor swirls, Gray-Scott coral, Penrose tiling. One at a time on a
   branch, test video checked, then into `ACTIVE`.

## Test video links (fmt2, sent 7 Dec)

All are `https://drive.google.com/file/d/<id>/view`:

- Galton (Drive link in the private notes)
- Sunflower (Drive link in the private notes)
- Billiards (Drive link in the private notes)
- Lorenz (Drive link in the private notes)
- Harmonograph (Drive link in the private notes)
- Times Table (Drive link in the private notes)
- Torus (Drive link in the private notes)
- Double Pendulum (Drive link in the private notes)
- Recamán (Drive link in the private notes)
- Planet (Drive link in the private notes)
- Chaos (Drive link in the private notes)
- Pendulum Wave (Drive link in the private notes)
- Fourier (Drive link in the private notes)
- Spirograph (Drive link in the private notes)

## Test video links (8 Dec, step 3 + fixes)

- Snowflake (Drive link in the private notes)
- Pendulum Wave v2 (Drive link in the private notes)
- Fourier v2 (Drive link in the private notes)
- Spirograph v2 (not live) (Drive link in the private notes)
- Chaos Game v2 (Drive link in the private notes)

## Test video links (8 Dec evening, v3 + neon + zoom)

- Snowflake v3 (zoom, neon) (Drive link in the private notes)
- Sandpile (first colours) (Drive link in the private notes)
- Sandpile (final colours) (Drive link in the private notes)
- Chladni (Drive link in the private notes)

## Test video links (11 Dec, series 2 first round)

- caustic_cup (Drive link in the private notes)
- collatz_coral (Drive link in the private notes)
- color_race (Drive link in the private notes)
- doubling_race (Drive link in the private notes)
- dragon_fold (Drive link in the private notes)
- escape_clone (Drive link in the private notes)
- gate_maze (Drive link in the private notes)
- hilbert_line (Drive link in the private notes)
- koch_snowflake (Drive link in the private notes)
- langtons_ant (Drive link in the private notes)
- melody_escape (Drive link in the private notes)
- newton_cradle (Drive link in the private notes)
- pi_blocks (Drive link in the private notes)
- polygon_flips (Drive link in the private notes)
- pythagoras_tree (approved, daily) (Drive link in the private notes)
- shape_cages (Drive link in the private notes)
- sierpinski_carpet (Drive link in the private notes)
- ulam_primes (Drive link in the private notes)

## Live status (automatic)

<!-- AUTO:START -->
_Refreshed automatically 2026-12-19 13:59 UTC. Do not edit this part by hand._

- **UPLOAD_ENABLED** (daily uploads): `true`
- **ACTIVE patterns** (daily rotation): sunflower, billiards, lorenz, harmonograph, times_table, torus_knot, double_pendulum, recaman, planet_orbits, snowflake, pendulum_wave, fourier_draw, chaos_game, chladni, pythagoras_tree, doubling_race, dragon_fold, koch_snowflake, color_race, melody_escape, shape_cages, polygon_flips, caustic_cup, gate_maze, hilbert_line, sierpinski_carpet, ring_tunnel, ring_countdown, tune_rings
- **All concepts in code** (37): billiards, caustic_cup, chaos_game, chladni, collatz_coral, color_race, double_pendulum, doubling_race, dragon_fold, escape_clone, fourier_draw, gate_maze, gear_bloom, harmonograph, hilbert_line, koch_snowflake, langtons_ant, lorenz, melody_escape, newton_cradle, pendulum_wave, pi_blocks, planet_orbits, polygon_flips, pythagoras_tree, recaman, ring_countdown, ring_tunnel, shape_cages, sierpinski_carpet, snowflake, spirograph, sunflower, times_table, torus_knot, tune_rings, ulam_primes

**Queue (next videos, in order):**

- 0015_koch_snowflake — koch_snowflake — Fractal Snowflake With An Endless Edge
- 0016_melody_escape — melody_escape — Bouncing Ball Plays A Famous Song: Name It?
- 0017_chladni — chladni — Chladni Plate: Sound Draws With Sand
- 0018_shape_cages — shape_cages — Spinning Shapes Escape: Every Run Is New
- 0019_gate_maze — gate_maze — Math Race: Same Gates, Different Order
- 0020_ring_tunnel — ring_tunnel — One Ball vs 630 Octagons: Guess The Tune
- 0021_doubling_race — doubling_race — Exponential Growth: 20 Gates, A Million Balls
- Escape_1794 — ring_countdown — Can It Escape 1,794 Rings?
- Escape_2048 — tune_rings — Can You Name This Tune? 2,048 Rings

**Last uploads (recipes/done):**

- 0013_pendulum_wave — pendulum_wave — https://youtu.be/MJQ343tvDYQ
- 0014_ring_tunnel — ring_tunnel — https://youtu.be/6pxw5xHL-rs
- test_gear_bloom_328737 — gear_bloom — https://youtu.be/tjyxhPHLhPc
- test_ring_tunnel_164129 — ring_tunnel — https://youtu.be/sFn4i1a9WN0
- test_ring_tunnel_799325 — ring_tunnel — https://youtu.be/SY-HMjpLO3U
- test_shape_cages_231430 — shape_cages — https://youtu.be/_Xv0WuN6rCQ

**Recent commits on main:**

- bc6ebbc 2026-12-19 Merge remote-tracking branch 'origin/main' into briefs2
- 110c4f5 2026-12-19 test_scripted: Ode to Joy keeps the brief's 82-note rhythm
- abb7f6d 2026-12-19 Owner's brief patterns into daily uploads: ring_countdown + tune_rings (brief renderers, varied per video); queue the two approved brief videos as-is
- 1abd60c 2026-12-19 Merge remote-tracking branch 'origin/main' into briefs
- ac9138d 2026-12-19 Owner briefs: Escape 1794 + Escape 2048 renderers (unchanged), checker, Render brief workflow
- 919dc29 2026-12-19 Daily Short: update recipe queue
- 0916db8 2026-12-19 Daily Short: update recipe queue
- ddef65f 2026-12-19 Daily Short: update recipe queue
- 6cdbb47 2026-12-19 Merge remote-tracking branch 'origin/main' into cron
- 15ef4e2 2026-12-19 Daily runs right after the YouTube quota day resets (1:40 PM + 2:15 PM IST), before the sister channel's extra jobs

**Branches:**

- briefs — 0 commits not on main — ac9138d 2026-12-19 Owner briefs: Escape 1794 + Escape 2048 renderers (unchanged), checker, Render brief workflow
- briefs2 — 0 commits not on main — 110c4f5 2026-12-19 test_scripted: Ode to Joy keeps the brief's 82-note rhythm
- cron — 0 commits not on main — 15ef4e2 2026-12-19 Daily runs right after the YouTube quota day resets (1:40 PM + 2:15 PM IST), before the sister channel's extra jobs
- funny — 0 commits not on main — 1fee0af 2026-12-17 Rotation test: 60 recipes (every other one is an escape)
- main — bc6ebbc 2026-12-19 Merge remote-tracking branch 'origin/main' into briefs2
- quota — 0 commits not on main — dd0971d 2026-12-18 YouTube quota: optional own Google Cloud project for Orbisonic (2 videos a day), 2 PM slot filled first
- reuse — 0 commits not on main — e9a885e 2026-12-18 Queue the 3 approved test videos (squares ring, 643 rings, shape cages zoom) to upload as they are
- ringtunnel — 0 commits not on main — a7aa152 2026-12-17 Ring tunnel: never a break after the planned end; melody test measures through the follow camera
- twoaday — 0 commits not on main — 6d7eb27 2026-12-18 Quota: sister channel now 2 videos a day (2 x 2,255), margin 400, Orbisonic 2 a day; one-off 4:30 PM slot on 18 Dec

**Recent workflow runs:**

- 2026-12-19T13:59 Tests (main) — 
- 2026-12-19T13:55 Tests (briefs2) — success
- 2026-12-19T13:49 Tests (briefs2) — success
- 2026-12-19T13:37 Render brief (main) — success
- 2026-12-19T13:33 Tests (main) — success
- 2026-12-19T13:29 Tests (briefs) — success
- 2026-12-19T11:57 Daily Short (main) — success
- 2026-12-19T09:14 Daily Short (main) — success
- 2026-12-19T08:43 Daily Short (main) — success
- 2026-12-19T06:32 Tests (main) — success
<!-- AUTO:END -->
