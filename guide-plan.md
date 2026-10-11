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

2026-10-11: paused until the exercise library ships (`exercise-library-plan.md`, on branch
`exercises/library`), because the clips should show its picker. Step 1 (Title Case) is squashed
into `docs/guide` as `41d62c8`, local only, not pushed (the remote `docs/guide` is still equal to
dev). Next: step 2 on `docs/guide-2-captures`.

Approved for step 2:
- Stills look right. Clips: one action each, animated WebP at 3x (1170 px wide), under about
  1.5 MB, frames from Chrome's screencast so the frame never shrinks, no reduced-motion stills.
  Tap marker: a soft dot (small white dot with a shadow, like iPhone's "show touches"), not the
  grey circle. Pace as recorded. Short captions at the bottom of each step, every caption
  approved before recording. Re-confirm every flow with Apoorva before recording.
- Flows: 1 Add to Home Screen (text). 2 Sign in (two screenshots). 3a Train, Start Workout on
  Upper A (clip); 3b Train with no program (screenshot). 4 A complete ad-hoc workout (clip):
  Squat typed, + Set grey fills, edit, check, effort; then Bench Press prefilled from history,
  tap to fill, check, effort; then effort picked in the set menu, Done, check, no question
  (needs the effort fix and the library's prefill). 5 Log from notes with AI, recorded last,
  dry run and cost approved first. 6 Set menu (clip): Working shows effort, Warm-Up shows How
  Many and Work Up To, ladder to 60 kg (example data's last Bench Press is 60 kg), Add Sets,
  then + Set, Remove Set, Undo. 7 Finish (clip). 8 Programs, high level (clip, no templates).
  9 History, Progress, Settings (screenshots). 10 Offline (text). Order may change.

Capture tooling is in the session scratchpad (`guide/serve.py`, `seed.py`, `clips.py`,
Playwright in `capvenv`); it will be gone in a new session, so rebuild it from this: a local
server on port 8020 against `traininglogs_guide` in the test Postgres (port 5433), with the
server's pass check patched to accept a locally signed pass, and the pass put in the browser's
localStorage (`tl_session`).
