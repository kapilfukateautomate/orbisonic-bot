# Rules for AI agents working on this repo

- Read MEMORY.md first (the handoff file), then README.md and docs/superpowers/specs/.
  With every change, update MEMORY.md's story parts (what changed, rules, open items) in the
  same commit. Never edit its AUTO block: the "Update MEMORY.md" workflow refreshes it.
- Everything runs in GitHub Actions. Never install packages or render videos on the owner's
  laptop; test with the "Tests" and "Make test video" workflows.
- This repo is only Orbisonic. Never change the sister channel's bot (a separate repo).
  The only shared thing is the YouTube quota log in Drive "the sister channel/quota-log.json":
  only append entries, never change its counters.
- Titles, descriptions and on-screen text are Orbisonic's own. Never copy another channel's
  wording.
- Never print or commit secrets. Uploads only when `UPLOAD_ENABLED` is `true`.
- The owner is not a developer: explain manual steps click by click.
