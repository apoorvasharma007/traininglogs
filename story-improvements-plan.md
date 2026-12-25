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
- [ ] Merge into `dev` (deploys staging)
- [ ] Apoorva's iPhone checks on staging (list at the top of `user-stories.md`)
- [ ] Release to production, `/release`, each step with a yes

## Nothing new on screen

- [ ] `app/offline-open`: the app opens without signal (story 21)
- [ ] `app/back-asks`: the back button asks before dropping unsaved workout edits (story 4)
- [ ] `app/undo-stays`: Undo survives the next change (story 16)
- [ ] `api/export-movements`: the export includes warm-up and cool-down (story 32)
- [ ] `app/history-exercise-link`: an exercise name in History opens its past (story 29)

## Visible: build, show screenshots, wait

- [ ] `app/history-detail`: warm-up, cool-down, minutes and year on a past session (story 25)
- [ ] `app/delete-session`: delete a saved session, with a confirm (story 26)
- [ ] `app/resume-label`: say a session is already open before starting another (story 8)

## Needs a design decision first

- Fix or remove a custom exercise (story 18)
- Time and distance boxes on a set (story 19)
- How a session gets marked as a deload (story 31)
- Editing a saved session, after delete exists (story 26)

## ▶ Resume here

Merging `app/weak-signal` into `dev`. Next: `app/offline-open` from the new `dev`.
