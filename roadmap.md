# Roadmap

What's next for traininglogs and what's still open. What's already done is in `CHANGELOG.md`, and why
things are the way they are is in `docs/decisions.md`. A finished item leaves this file. The older
version, with every phase since August, is in git history before 2026-12-28.

## ▶ Resume here

**2026-12-28.**

- **Live:** 6.0.0 (released 2026-12-26): the exercise library, the picker, custom exercises picked on a
  body, and offline opening.
- **Next:** goals on the Progress tab. Plan and to-do list: `goals-plan.md`. The muscle map, My
  Exercises and the other Progress tiles wait behind it; their designs are in
  `exercise-library-plan.md`.

## Loose ends

- [ ] Release what's on `dev` (#91, #92, #93) to production.
- [ ] Close the issues 6.0.0 fixed: #49, #53, #54. Check each against the code first.
- [ ] Re-check the older open issues: #48, #51, #52, #55, #56, #57, #66.
- [ ] Schema change `0005`: drop the old `alternatives` names and store key lifts as ids
      (`exercise-library-plan.md`, Resume here). Production data, so it needs its own yes.
- [ ] Rewrite `docs/design.html`: every screen and feature of today's app, easy to read, in Apoorva's
      voice. How much to say about AI while it's parked, and whether to add phone screenshots, is
      Apoorva's choice. `README.md` still says there's one user and an API key; fix it with this.

## Gaps in the app

Found by walking through every feature on 2026-12-25 and comparing it with good practice. Everything
else in that run passed or was fixed in 6.0.0. The ones that change a screen need a look approved first.

- [ ] **Fix or delete a saved session.** Log 800 kg instead of 80 and it stays: it becomes a record and
      next time's suggestion. Delete first, then edit, which also gives you a wrong date or duration
      back.
- [ ] **A past session doesn't show everything.** Its warm-up, cool-down, minutes and year are missing,
      though the server sends them.
- [ ] **Starting a second session opens the first one** without saying so. Those buttons should read
      "Resume" while a session is open.
- [ ] **Fix a custom exercise.** No screen can rename, link or remove one (My Exercises,
      `exercise-library-plan.md`).
- [ ] **Log a plank, a carry or a run.** A set only has boxes for weight and reps (`goals-plan.md`).
- [ ] **Say a session is a deload.** The reminder works, but the app can't mark the lighter sessions, so
      their weights come back as next time's numbers and the deload count doesn't restart.
- [ ] A lift with no weighted set says "Not logged yet" even when it was logged.
- [ ] An exercise name in History opens its past, but nothing shows it can be tapped.

## Before friends join

- [ ] Block a disabled account, and enforce the monthly AI limit (#48). Until then sign-up stays closed.
- [ ] A daily backup of production to a private bucket. Backups are made by hand today.
- [ ] A way to delete your account.
- [ ] Pounds, if a friend lifts in pounds.
- [ ] Say how to add the app to the home screen, in the invite.
- [ ] A finished session the server refuses is kept on the phone, but nothing on screen says so.
- [ ] A user guide. It was started and paused: `guide-plan.md` on the `docs/guide` branch.

## Ideas, not scheduled

- **Rest timer:** time since your last ticked set, in the session's header.
- **Log a session for an earlier day.** Nearly free once a session can be edited.
- **Supersets and circuits:** exercises that share a group number are done back to back in rounds.
- **A 1RM per lift**, so warm-ups and working weights can be suggested from it and a program can say
  "5 x 5 at 75%".
- **Voice logging** during a workout (`docs/ai-extraction.md`).
- **AI drafts a program** from a sentence, and you edit it before it's saved.
- **Training by sport:** what to train to move like a sprinter, a climber or a fighter.
- **Leaderboards and local contests**, opt-in, with some check on records so the board isn't typos.
- **Share programs**, and maybe sell them.

## How the work is done

- [ ] The agent that fixes bugs unattended has full GitHub access and could merge its own pull request.
      Only its written rules stop it. A bot account or a GitHub App with fewer permissions would.
- [ ] Bring names in the code in line with `docs/glossary.md`: "workout" for a session in table names
      and in the "Ad-hoc Workout" title, and `warmup_sets`, which is a count on a plan and a list on a
      session. Each rename needs its own yes.
- [ ] Python linting and type checks in CI (`docs/risk-map.md`, 11).
