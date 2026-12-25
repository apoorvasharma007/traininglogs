# Improvements from the user stories

Goal: close the gaps the 25 December story run found (`user-stories.md`), one feature branch each,
without holding up Release A. Each branch is cut from `dev` and merged back only with Apoorva's yes.
The look is locked: anything visible is built, screenshotted at 390 px in light and dark, and waits.

## Release A fixes (branch `app/weak-signal`)

- [x] Start Workout opens at once, last time fills in after
- [x] Added, renamed and repeated exercises show their own last time
- [x] A tick with an empty needed box focuses the box
- [x] Requests give up after 30 s (AI 120 s); Delete Workout shows its error
- [x] Independent review, four findings fixed
- [x] Safari: typing over a filled number replaces it
- [x] Merged into `dev` (pull request 81), staging deploy green
- [ ] Apoorva's iPhone checks on staging (list at the top of `user-stories.md`)
- [ ] Release to production, `/release`, each step with a yes

## Nothing new on screen

Built, each on its own branch from `dev`, local only. All four merge cleanly and pass together.

- [x] `app/offline-open`: the app opens without signal (story 21)
- [x] `app/keeps-edits`: unsaved program and workout edits survive the back button (story 4). The
  story asked for a question on back. A browser can't cancel back, so the edit is kept instead.
- [x] `api/export-movements`: the export includes session warm-ups and cool-downs (story 32)
- [x] `app/history-exercise-link`: an exercise name in History opens its past (story 29)
- [ ] Merge the four into `dev`
- Dropped `app/undo-stays`: the review of story 16 already says Undo needs no change.

Wording for `docs/design.html`, waiting for a yes (`.claude/rules/design-doc.md`):

1. `GET /` row: "The web page. It comes from the server each time; with no signal the phone's saved
   copy opens. Its script and style files under `/assets/` carry a hash in their names and are
   cached until a release renames them. Responses over 1 KB are gzip-compressed."
2. `GET /me/export` row: add "session warm-ups and cool-downs" to both formats.
3. The date at the top and bottom: the day of the edit (earlier edits left it at 2026-10-11).

## Visible: build, show screenshots, wait

- [ ] `app/history-detail`: warm-up, cool-down, minutes and year on a past session (story 25)
- [ ] `app/delete-session`: delete a saved session, with a confirm (story 26)
- [ ] `app/resume-label`: say a session is already open before starting another (story 8)

## Seen while building, not started

- The lift page says "Not logged yet" for a logged exercise that has no weighted working set
  (2 of 83 today: Ab Wheel Rollout, Clean).
- A chevron beside an exercise name in History, so the link can be seen. Visible, needs a yes.

## Needs a design decision first

- Fix or remove a custom exercise (story 18)
- Time and distance boxes on a set (story 19)
- How a session gets marked as a deload (story 31)
- Editing a saved session, after delete exists (story 26)

## ▶ Resume here

Release A fixes are on staging. Next: Apoorva's iPhone checks. Then merge the four built branches
or release first. Nothing has touched production.
