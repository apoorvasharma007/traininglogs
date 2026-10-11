# User guide plan

A guide for people using the app: what each screen does, with screenshots and short looping
clips that show a tap on the screen. It becomes the landing page for the app on GitHub Pages and
links to the design doc for technical readers. The website's traininglogs page links to the guide.

## Blast radius

- `docs/guide.html` and `docs/guide/` (images and clips): new
- `content/tech/traininglogs.md` in the website repo: one link
- Step 1 only: app wording (frontend `lib/`, `screens/`, `components/`), `program_templates.py`,
  their tests, `CHANGELOG.md`

## Steps

Base branch `docs/guide`, one sub-branch per step (`docs/guide-N-<step>`), squashed into the base.

- [x] 0. Outline approved. Deload is left out: the app doesn't show it.
- [x] 1. `docs/guide-1-title-case`: names in Title Case, as approved. Suites green (743 server, 138
      app). Approved from screenshots.
- [ ] 2. `docs/guide-2-captures`: example data, screenshots and one clip per action with a tap
      circle. Apoorva reviews them before any page is written.
- [ ] 3. `docs/guide-3-copy`: the guide's text, section by section, approved.
- [ ] 4. `docs/guide-4-page`: `docs/guide.html`, checked locally; links to `design.html`.
- [ ] 5. Website: the traininglogs page links to the guide.
- [ ] 6. `docs/guide` into dev, then a release.

Sections: Getting started, Train, During a session, Programs, History and Progress, Settings.

## ▶ Resume here

Step 1 is on `docs/guide-1-title-case`, uncommitted until Apoorva checks it on the phone
(local server on port 8010 serves the worktree's build). Capture tooling lives in the session
scratchpad (`guide/serve.py`, `seed.py`, `capture.py`, Playwright in `capvenv`); the guide's
example database is `traininglogs_guide` in the test Postgres on port 5433.
