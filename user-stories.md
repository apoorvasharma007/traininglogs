# User stories: test sheet for staging

Each story is one thing you can do from start to finish. Read "Should happen", follow the steps on
your phone, and tick them. "Today" says what the code does now, so a known gap isn't a surprise.

## Before you start

- Stories 6, 7, 9, 10, 11, 14 and 27 were fixed on 25 December. Test them once staging has that code.
- A saved session can't be removed, so the sessions you log here stay in staging.
- Don't press Send on /#/log. It spends AI money.
- "No signal" means Airplane Mode with Wi-Fi off. Stories 2 and 34 need a second invited email.
- "Today" comes from reading the code. Lines marked "Inference" are guesses about how your iPhone
  behaves. Points marked "Hevy, summary" come from search summaries, because Hevy's pages would
  not open.

## Results of the run on 25 December

I performed the steps on a local copy of the app holding your history, in the Safari engine at
iPhone size. 22 stories pass, 11 fall short and 1 needs you.

| Result | Stories |
|---|---|
| Pass | 2, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 17, 20, 22, 23, 24, 27, 28, 30, 33, 34 |
| Fall short | 4, 8, 16, 18, 19, 21, 25, 26, 29, 31, 32 |
| Needs you | 1 (the code arrives in your inbox) |

Seen in the run and not in the first review:

- Story 10. In Safari, typing 100 over a filled 90 gave 9100. Fixed.
- Story 4. The back button drops unsaved workout edits without asking.

Not run: the cool-down half of story 13, and the deload reminder itself in story 31, which your
current data does not trigger.

## Your checks on the iPhone

- [ ] Story 1: sign in with a code from Mail.
- [ ] Story 10: tap a filled weight twice, type a number, tap Done. The old number is replaced.
- [ ] Story 11: tap the tick on a set with no weight. The keypad opens on the weight box.
- [ ] Story 20: switch apps for 10 minutes, swipe the app closed, restart the phone.
- [ ] Story 32: export from the home screen icon and open the file.
- [ ] Story 34: sign in as a second invited person.

## Getting in and getting set up

### 1. Sign in

**Good practice.** A code must be pasteable and fillable by the phone, never typing only ([WCAG 3.3.8](https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html)). When an app restarts, put people back where they were ([Apple, Launching](https://developer.apple.com/design/human-interface-guidelines/launching)).

**Steps.**
- [ ] Open the app signed out. Type your email, tap Email Me a Code.
- [ ] Go to Mail, copy the code, come back.
- [ ] Paste it, tap Sign In.

**Should happen.** The code box is still there when you return; pasting works; wrong codes are explained.

**Today.** One box that accepts paste and is marked as a one-time code. You can ask for a new code or change email. Errors are plain, including not being invited. The email you typed is held only in memory. Inference: if iOS reloads the app while you are in Mail, you are back at the email step and need another code.

**Verdict: meets.**

**Smallest change.** Only if step 3 shows the email step again: keep `sentTo` in session storage. Nothing visible.

### 2. Go from new account to first session with a template

**Good practice.** Let people start straight away with sensible defaults, and teach by doing ([Apple, Onboarding](https://developer.apple.com/design/human-interface-guidelines/onboarding)).

**Steps.**
- [ ] On a new account open Train. Tap Browse Templates.
- [ ] Tap a template, read it, tap Add Program.
- [ ] Tap Follow This Program.
- [ ] Go to Train, tap Start Workout.

**Should happen.** A new friend reaches a session in under a minute without help.

**Today.** Train offers Browse Templates and Create Your Own. The template opens as a preview, then is copied and opened. It is not followed until you tap Follow This Program, and Train shows no next workout until then.

**Verdict: meets.** One step more than needed.

**Smallest change.** Optional: when no program is followed, follow the template as it is added. No new text; the page simply opens already showing Following.

### 3. Build my own program

**Good practice.** Offer choices over typing, and prefill sensible values ([Apple, Entering data](https://developer.apple.com/design/human-interface-guidelines/entering-data)). Nothing should be saved half done without the person knowing.

**Steps.**
- [ ] Programs, New, Create Your Own. Name it, tap Create.
- [ ] Tap + Add Workout, name it, add exercises with sets and target reps.
- [ ] Tap Save Changes. Go back and add a second workout.

**Should happen.** Each workout keeps its exercises; the program lists them in order.

**Today.** Works this way. The workout's name is prefilled as "Workout 2" and so on. Exercises come from the picker. Save Changes is off until something changed.

**Verdict: meets.** No change.

### 4. Change or delete a program or its workouts

**Good practice.** If leaving would lose what someone entered, ask first, however they leave ([Apple, Modality](https://developer.apple.com/design/human-interface-guidelines/modality)). Confirm rare actions that cannot be undone ([Apple, Alerts](https://developer.apple.com/design/human-interface-guidelines/alerts)). Anything done by dragging also needs a tap-only way ([WCAG 2.5.7](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html)).

**Steps.**
- [ ] Open a workout in a program, tap Edit, add an exercise. Do not save.
- [ ] Tap Cancel. You should be asked. Choose to stay.
- [ ] Now swipe in from the left edge, or use the browser's back button.
- [ ] Separately: Edit a program, drag its workouts into a new order, Save Changes. Then Delete Program.

**Should happen.** Step 3 asks the same question as step 2. Delete asks first and keeps your logged sessions.

**Today.** Cancel asks "Discard Your Changes?". Going back does not: the draft is only in the screen's memory and nothing in the app watches for back. Delete Program asks and says sessions stay; it is kept in the database but there is no way to restore it. Reordering is by dragging only.

**Verdict: falls short,** because of step 3.

**Smallest change.** Going back with unsaved changes opens the "Discard Your Changes?" sheet that already exists. No new text. Later, and visible: a tap-only way to reorder.

### 5. Follow, switch or stop following a program

**Good practice.** Say what will happen to the old one, and make it easy to reverse ([Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), user control).

**Steps.**
- [ ] While following one program, open another and tap Follow This Program.
- [ ] Read the question, confirm. Check Train.
- [ ] Open the followed program, tap Stop Following, confirm.

**Should happen.** Train always shows the next workout of the followed program, and no history is lost.

**Today.** Both questions name the program and say its history stays. The next workout is the one after your latest session in that program, so switching back carries on where you left.

**Verdict: meets.** No change.

---

## Starting

### 6. Start the next workout from Train

**Good practice.** The most common task takes one tap from the first screen. Show that something is happening after 1 second ([Nielsen Norman, response times](https://www.nngroup.com/articles/response-times-3-important-limits/)).

**Steps.**
- [ ] Open the app on Train with a followed program.
- [ ] Check the workout named is the right next one.
- [ ] Tap Start Workout.

**Should happen.** The session opens with last time's numbers in grey.

**Verdict: meets** since the 25 December fixes. The session opens at once and the numbers fill in.

### 7. Start a different workout of the program

**Good practice.** Same as story 6. A button that does nothing for seconds gets tapped again.

**Steps.**
- [ ] Programs, open the followed program, open a workout that is not next.
- [ ] Tap Start Workout and watch the button. Try it on weak signal too.

**Should happen.** The button reacts at once, then the session opens. Next time, Train continues after the workout you did.

**Verdict: meets** since the 25 December fixes. The session opens at once.

### 8. Start something while a session is in progress

**Good practice.** The result of a tap must match its label, and the app must show its state ([Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)). I could not verify how Hevy or Strong handle this case.

**Steps.**
- [ ] Start Push. Tap the down arrow to minimise it.
- [ ] Programs, open Pull, tap Start Workout.
- [ ] Minimise again. On Train tap Ad-hoc Workout.
- [ ] Minimise again. History, open any session, tap Repeat.

**Should happen.** You can tell a session is already open before or as you tap, and choose.

**Today.** All three open Push. `startSession` returns the session in progress whatever was asked. Keeping it is right; saying nothing is the problem. Only Train shows Session in Progress, and Ad-hoc Workout stays right under it.

**Verdict: falls short.**

**Smallest change.** While a session is in progress, these buttons read "Resume", the word Train already uses. Visible: label text on three buttons, so it needs your yes. A partial fix with nothing visible: if the open session has no ticked, typed or noted entry, let the new one replace it. That covers opening the wrong workout by mistake.

### 9. Do an ad-hoc session, or add an exercise

**Good practice.** Show the last result for an exercise wherever you log it, so nobody has to remember it ([Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), recognition over recall). Hevy can show the last time you did the exercise whatever the routine ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/36011896355479-How-to-Use-Previous-Workout-Values-to-Improve-Performance-in-Hevy)).

**Steps.**
- [ ] Pick an exercise you have logged before. Note its last weight.
- [ ] Train, Ad-hoc Workout, + Exercise, pick it.
- [ ] Look at the KG and REPS boxes.
- [ ] Repeat with + Exercise inside a program workout.

**Should happen.** Last time's numbers appear in grey, as they do for planned exercises.

**Verdict: meets** since the 25 December fixes. An added exercise shows its last time.

## During a session

### 10. Log a set using last time's numbers

**Good practice.** Prefill likely values ([Apple, Entering data](https://developer.apple.com/design/human-interface-guidelines/entering-data)). Hevy shows a Previous column beside each set in a live workout ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/36011896355479-How-to-Use-Previous-Workout-Values-to-Improve-Performance-in-Hevy)).

**Steps.**
- [ ] Start a planned workout you have done before.
- [ ] Same as last time: tap the tick.
- [ ] Different weight: tap the grey weight (it fills), tap again (keypad opens), type, tap Done on the keypad.
- [ ] Untick a set, change it, tick it again.

**Should happen.** Same again takes one tap. Changing a number never loses the other one.

**Verdict: meets** since the 25 December fixes. One tap logs last time. Typing replaces a filled number.

### 11. Log an exercise for the first time

**Good practice.** Prevent the mistake rather than report it ([Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), error prevention). Required values are given before moving on ([Apple, Entering data](https://developer.apple.com/design/human-interface-guidelines/entering-data)).

**Steps.**
- [ ] Start a workout with a barbell exercise you have never logged. The target reps are grey; the weight box says "kg".
- [ ] Tap the tick without typing a weight.
- [ ] Add an exercise with + Exercise and tick its empty set.
- [ ] Finish, then open the session in History.

**Should happen.** The app does not accept a barbell set with no weight, or any set with no reps.

**Verdict: meets** since the 25 December fixes. A tick with an empty needed box puts the cursor in it. Warm-ups don't need reps.

### 12. Say how hard a set was

**Good practice.** Interrupt only for a clear benefit, keep it short, make leaving obvious ([Apple, Modality](https://developer.apple.com/design/human-interface-guidelines/modality)). In Hevy RPE is off until you turn it on ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/34490600233111)).

**Steps.**
- [ ] Tick a working set. Choose one of the three answers.
- [ ] Tick the next one. Swipe the sheet down.
- [ ] Tap a set's number, choose an exact RPE, tap Done.

**Should happen.** One tap to answer, one gesture to skip, and it can be changed.

**Today.** Yes to all. It asks after every working set, more often than Hevy. That is a fair trade here because Progress needs an RPE to estimate a max. Warm-up sets are not asked.

**Verdict: meets.** No change.

### 13. Warm up and cool down

**Good practice.** Help without blocking. Strong lets sets be tagged as warm-up ([App Store page](https://apps.apple.com/us/app/strong-workout-tracker-gym-log/id464254577)).

**Steps.**
- [ ] Start a session. Tap Start on Warm Up First, or the cross to skip it.
- [ ] Tick a movement in the session warm-up; add one.
- [ ] Exercise menu, Warm-up Set Templates, pick one.
- [ ] At the end tick a cool-down movement.

**Should happen.** All optional; warm-up sets stay apart from working sets.

**Today.** Yes. Templates work from your first working weight and say so when there is none.

**Verdict: meets** for logging. Seeing it afterwards is story 25.

### 14. Swap an exercise with Rename Exercise

**Good practice.** A suggestion must belong to the thing it sits beside. Hevy has a Replace action that picks another exercise from its library ([Hevy, summary](https://www.hevyapp.com/features/exercise-programming-options/)).

**Steps.**
- [ ] Start a planned workout with grey numbers on Bench Press, for example 80 kg.
- [ ] Exercise menu, Rename Exercise, pick a dumbbell exercise.
- [ ] Look at the grey weight and last time's note. Tap the tick on set 1.

**Should happen.** The grey numbers change to the new exercise's last time, or go empty.

**Verdict: meets** since the 25 December fixes. A renamed exercise drops the old weights and shows its own.

### 15. Switch to an alternative

**Good practice.** The machine is taken; switching should take a couple of taps and keep what you have logged.

**Steps.**
- [ ] In a program, give an exercise an alternative and save.
- [ ] Start that workout, tick one set, then open Alternatives and pick it.

**Should happen.** The ticked set stays. The rest show the alternative's last numbers.

**Today.** Yes, and the numbers were loaded at the start, so it works without signal.

**Verdict: meets.** No change.

### 16. Reorder, remove and undo during a session

**Good practice.** Prefer undo over asking for common actions ([Apple, Alerts](https://developer.apple.com/design/human-interface-guidelines/alerts)). Avoid needless limits on undo ([Apple, Undo and redo](https://developer.apple.com/design/human-interface-guidelines/undo-and-redo)).

**Steps.**
- [ ] Remove a set. Tap Undo.
- [ ] Remove an exercise. Tick a set in another exercise. Look for Undo.
- [ ] Exercise menu, Reorder Exercises, drag, Done.

**Should happen.** Step 1 brings it back. In step 2 you still have a fair chance to undo.

**Today.** Undo shows for 6 seconds, but any other change removes it, because undo puts the whole session back as it was.

**Verdict: meets.** One step of undo is modest, but Remove sits in a menu and is hard to hit by accident.

**Smallest change.** None needed.

### 17. Find an exercise, or add a custom exercise

**Good practice.** Tolerate typing mistakes, show close matches, let people add what is missing without leaving. Hevy has custom exercises with a type ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/35700328894103-How-to-Create-Custom-Exercises-in-Hevy)).

**Steps.**
- [ ] + Exercise, type "bech pres".
- [ ] Type something that does not exist, tap Custom, choose a primary muscle, Save.
- [ ] Do step 2 in Airplane Mode.

**Should happen.** Bench Press appears. The new exercise goes straight into the session. Without signal you are told and lose nothing.

**Today.** Yes. The list allows typing mistakes and is kept on the phone while the app is open. Custom needs only a name and a primary muscle; without signal it fails with a clear message and keeps the form.

**Verdict: meets.** No change.

### 18. Fix or remove a custom exercise

**Good practice.** People can correct what they made ([Nielsen Norman heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/), user control). In Hevy you can edit a custom exercise, except its type ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/34264544382615-How-to-Create-Edit-and-Duplicate-Custom-Exercises-in-Hevy)).

**Steps.**
- [ ] Add a custom exercise with a spelling mistake.
- [ ] Try to find any place to rename it, link it to a library exercise, or remove it.

**Should happen.** You can fix it once and it is right everywhere.

**Today.** No screen does this. The server can already rename, change and link one, but nothing in the app calls it. There is no removal on the server either. A second, correctly spelled exercise would split its history.

**Verdict: missing.**

**Smallest change.** Open the existing Custom Exercise sheet, filled in, from somewhere, saving to the existing address. Visible: one new entry point.

### 19. Log a plank, a carry or a run

**Good practice.** The boxes match what the exercise measures. Hevy has exercise types including weight and reps, bodyweight reps and duration ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/35700328894103-How-to-Create-Custom-Exercises-in-Hevy)).

**Steps.**
- [ ] Add Plank to a session. Try to log 60 seconds.
- [ ] Add a custom exercise, set Log to Distance and Time, Save. Look at its boxes.

**Should happen.** A time box; distance and time boxes.

**Today.** Always KG and REPS. The choice you make in Log is sent and then never used by the app. 12 library exercises measure time or distance: 8 time only, 3 weight and distance, 1 reps and distance. The database has columns for both, and `exercise-library-plan.md:304` already plans the boxes.

**Verdict: missing.**

**Smallest change.** Show the boxes the exercise measures, as planned, and send the two values. Visible: column labels and boxes on those exercises only.

### 20. Leave the app mid-session and come back

**Good practice.** Restore where people were ([Apple, Launching](https://developer.apple.com/design/human-interface-guidelines/launching)).

**Steps.**
- [ ] Mid-session, type a weight, go to another app for 10 minutes, come back.
- [ ] Swipe the app closed, reopen it with signal.
- [ ] Restart the phone and reopen.

**Should happen.** Nothing lost, and at most one tap back to your sets.

**Today.** Every change is stored on the phone. After a full restart Train shows Session in Progress with Resume. The time shown counts from the start, so it stays right.

**Verdict: meets** with signal.

---

## Without signal

### 21. Open the app with no signal

**Good practice.** A tracker is used in basements. Keep the app's own files on the phone through a service worker ([web.dev](https://web.dev/learn/pwa/service-workers)) and ask the browser to keep the stored data ([web.dev](https://web.dev/learn/pwa/offline-data)). Fitbod logs without a connection and sends later ([Fitbod, summary](https://help.fitbod.me/hc/en-us/articles/360006572594-Can-I-use-Fitbod-without-an-internet-connection)).

**Steps.**
- [ ] With signal, start a session and tick two sets.
- [ ] Turn on Airplane Mode with Wi-Fi off. Keep logging. This should work.
- [ ] Swipe the app closed. Reopen it.

**Should happen.** The app opens and Resume brings back your two sets.

**Today.** Step 2 works. Step 3 cannot: there is no service worker anywhere in the frontend, and the first page is always checked with the server. The sets are still on the phone, only out of reach. Inference: iOS also closes home screen apps by itself when memory runs low, so step 3 can happen without you swiping. Reports of this exist, for example [WebKit bug 185400](https://bugs.webkit.org/show_bug.cgi?id=185400), seen as search summaries, mostly old. After reopening without signal, the program, the exercise list and last time's numbers would be missing too, since those live only in memory.

On losing stored data: WebKit clears a site's storage after seven days of Safari use without a visit, but counts home screen apps separately and does not expect their data to be deleted ([WebKit](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/)). So use it from the home screen icon, not a Safari tab.

**Verdict: falls short.**

**Smallest change.** Nothing visible in any of these.
1. A service worker that keeps the page and its files, tries the network first for the page, and falls back to the kept copy. Network first matters, because old cached pages have caused trouble here before.
2. Keep the programs, the exercise list and the next workout's last numbers on the phone.
3. Ask for lasting storage with `navigator.storage.persist()`.

Step 1 alone fixes the worst case.

---

## Finishing

### 22. Finish or discard a session

**Good practice.** Confirm what cannot be undone and name the action on the button ([Apple, Alerts](https://developer.apple.com/design/human-interface-guidelines/alerts)). Hevy has a Discard Workout button in the session ([Hevy, summary](https://www.hevyapp.com/features/workout-log/)).

**Steps.**
- [ ] Tick some sets, leave two. Tap Finish. Read the sheet.
- [ ] Tap Keep Going. Tap Finish again, Save Session.
- [ ] In a new session, Finish, Discard Session, confirm.

**Should happen.** You are told the two sets will not be saved. Discard asks once more.

**Today.** Yes: it counts unticked sets, blocks an empty save, and Discard says how many sets go. If you forget to tap Finish, the minutes run on up to a day and cannot be corrected. That belongs to story 26.

**Verdict: meets.** No change.

### 23. Finish with no signal

**Good practice.** Save on the phone, send later, show the state quietly ([Apple, Alerts](https://developer.apple.com/design/human-interface-guidelines/alerts), on missing connections).

**Steps.**
- [ ] In Airplane Mode, finish a session. Read the Done screen, tap Done.
- [ ] See the line on Train. Turn signal on and wait a minute.
- [ ] Check History shows it once.

**Should happen.** It never waits, never doubles, never gets lost.

**Today.** Stored first, then sent. It retries when the app opens, comes back, gets online and every minute. A session the server already has counts as sent. Train shows how many wait, with Send Now.

**Verdict: meets.** The strongest part of the app.

### 24. Update the program from what I did

**Good practice.** After changes, offer to update the plan or leave it. Hevy offers Update Routine or Keep Original Routine ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/38387296276375-Update-Routine-vs-Keep-Original-Routine)).

**Steps.**
- [ ] In a program workout add an exercise, remove another, finish.
- [ ] On Done, look at Update the Program? Tick what you want, Update Program, confirm.
- [ ] Open the workout in Programs.

**Should happen.** Only what you ticked changes.

**Today.** Yes, and finer than Hevy: each change is its own choice, additions ticked and removals not. It survives a restart.

**Verdict: meets.** No change.

---

## Looking back

### 25. Look back at a past session

**Good practice.** Show everything the person logged, in the words they used. MacroFactor shows start time and duration in a workout's details ([MacroFactor](https://help.macrofactorapp.com/en/articles/341-editing-the-date-or-duration-of-a-past-workout)).

**Steps.**
- [ ] Do a session with ticked warm-up and cool-down movements, a set note and an exercise note. Finish.
- [ ] History, open it. Look for the warm-up, cool-down, minutes and notes.
- [ ] Open a session from last year. Can you tell the year?

**Should happen.** All of it is there.

**Today.** Exercises, sets, RPE and notes are. The session warm-up, cool-down and minutes are not, although the server sends all three. The date has no year. Recent sessions are grouped by week and older ones by month; there is no search.

**Verdict: falls short.**

**Smallest change.** Show the minutes, and the ticked warm-up and cool-down movements, on this screen. Visible: new lines. Use existing styles and separate lines or spaces.

### 26. Correct or delete a saved session

**Good practice.** Changes to someone's stored data should be reversible, checked or confirmed ([WCAG 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)). MacroFactor lets you edit [exercises and sets](https://help.macrofactorapp.com/en/articles/340-editing-past-workouts), [date and duration](https://help.macrofactorapp.com/en/articles/341-editing-the-date-or-duration-of-a-past-workout), and [delete](https://help.macrofactorapp.com/en/articles/318-edit-or-delete-a-workout). [StrengthLog](https://help.strengthlog.com/help-article/make-changes-to-a-saved-workout/) lets you edit a saved workout. Hevy edits and deletes too ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/35119576252951-Reset-Data-Duplicate-Exercise-Routines-and-Manual-Deletion)).

**Steps.**
- [ ] Log a set as 800 kg instead of 80. Finish.
- [ ] Open it in History and try to fix it. Try to delete it.
- [ ] Look at that lift in Progress, and at the grey numbers next time.

**Should happen.** You fix it in place; Progress and next time follow.

**Today.** Not possible. The screen is read-only, and the server can only list, save and read sessions. A wrong heavy set becomes a record and next time's suggestion.

**Verdict: missing.**

**Smallest change.** In order:
1. Delete Session, with the confirm sheet the app already has, and a delete on the server.
2. Edit, which opens the saved session in the session screen you already have, keeps its date and minutes, and saves over it.

Visible: two buttons on the past session screen. Both need your yes.

### 27. Repeat a past session

**Good practice.** Anything called last time must be last time.

**Steps.**
- [ ] Open a session from two months ago whose lifts you have done since at higher weights.
- [ ] Tap Repeat. Look at the grey weights. Tap a set's number and read "Last time".

**Should happen.** The same exercises and set counts, with your latest numbers.

**Verdict: meets** since the 25 December fixes. Repeat shows your latest numbers.

### 28. See how a pinned lift is going

**Good practice.** Show the trend first, details below. Strong charts volume and one-rep-max progress ([App Store page](https://apps.apple.com/us/app/strong-workout-tracker-gym-log/id464254577)).

**Steps.**
- [ ] Progress, tap a Key Lifts tile.
- [ ] Change 4 weeks, 12 weeks, All.
- [ ] Tap a session row.

**Should happen.** A clear trend, records marked, each point leads to its session.

**Today.** Yes. Sessions with no RPE are drawn hollow with their heaviest weight, and the page says so. Estimates need an RPE of 6 or more and 12 reps or fewer.

**Verdict: meets.** Hevy also announces records during a workout ([Hevy, summary](https://www.hevyapp.com/features/live-pr/)); here Done says nothing about records. An idea for later, not a gap.

### 29. See the history of any exercise

**Good practice.** From an exercise you can reach everything you did on it. Hevy has a History tab per exercise ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/35382889578135-Exercise-Performance-Tracking-in-Library-Weight-Bodyweight-Cardio-and-Duration-Based-Exercises)).

**Steps.**
- [ ] Do a new exercise once. Look for it in Progress.
- [ ] In History open that session and tap the exercise's name.

**Should happen.** Either way shows its past sets.

**Today.** Progress lists an exercise only after 3 sessions unless it is pinned. The name in a past session is plain text. The lift page itself works for any exercise by its address.

**Verdict: falls short.**

**Smallest change.** Make the exercise name in a past session a link to its lift page. It can look the same as today, though a link nobody can see is easy to miss; showing it as a link would be visible.

### 30. Choose my pinned lifts

**Good practice.** Let people put what they care about first, and undo it easily.

**Steps.**
- [ ] Settings, + Add Lift, pick one. Drag it to the top. Check Progress.
- [ ] Remove it, confirm.

**Should happen.** Progress follows your order.

**Today.** Yes, up to 12. Only exercises with 3 or more sessions can be added.

**Verdict: meets.** No change.

### 31. Take a deload

**Good practice.** A reminder should lead to the action. I found no help page from Hevy or Strong on deloads, so I cannot say what is usual.

**Steps.**
- [ ] With a program due for a deload, open Train and read Deload Due. Tap OK.
- [ ] Do the next sessions with lighter weights.
- [ ] Start the week after and look at the grey numbers.

**Should happen.** The lighter sessions are known to be a deload: the count starts again and the grey numbers go back to normal weights.

**Today.** The reminder works, and OK hides it for another stretch, on this phone only. There is no way to say a session is a deload: the app always sends no. So the light weights become next time's grey numbers. Unless you take a week off, the server's count never starts again.

**Verdict: falls short.**

**Smallest change.** Needs a decision on how you say "this is a deload", for example a choice on the reminder. Then send it (the server already accepts it) and skip deload sessions when finding last time. Visible: one control.

---

## Settings

### 32. Export my data

**Good practice.** It contains what it promises. Strong exports CSV ([App Store page](https://apps.apple.com/us/app/strong-workout-tracker-gym-log/id464254577)).

**Steps.**
- [ ] Settings, Export as CSV. Save it to Files. Repeat with JSON. Do this from the home screen icon.
- [ ] Look for a session with a ticked warm-up and cool-down.

**Should happen.** A file that opens, with everything you logged.

**Today.** Sets, reps, RPE, notes, minutes and program names are there. The session warm-up and cool-down are not, though the card says "Everything you've logged". Inference: saving a file this way can behave differently from a home screen icon than in Safari, so step 1 matters.

**Verdict: falls short,** by a little.

**Smallest change.** Add both to the export. Nothing visible.

### 33. Send feedback

**Good practice.** Short form, clear result, nothing lost on failure.

**Steps.**
- [ ] Settings, Send Feedback, pick a kind, write a line, send.
- [ ] Try again in Airplane Mode.

**Should happen.** A thank you; without signal, an error with your text still there.

**Today.** Yes.

**Verdict: meets.** No change.

### 34. Sign out, or change account

**Good practice.** Say what happens to unsent work, and never show one person's data to another.

**Steps.**
- [ ] In Airplane Mode finish a session, then Settings, Sign Out. Read the question.
- [ ] Turn signal on. Sign in as someone else and look at Train and History.
- [ ] Sign back in as yourself.

**Should happen.** The other person sees nothing of yours. Your session sends once you are back.

**Today.** Yes. The question counts unsent sessions and says they stay. They are stored per email, and loaded data is cleared on sign out.

**Verdict: meets.** Without signal at step 1 you cannot sign back in until it returns, which is expected.

---

## Whole journeys that are missing

**For you**
- **Rest timer.** Hevy starts one when you tick a set ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/35385404949143-Rest-Timer-Default-Rest-Timer-How-to-Add-Adjust-Volume-and-Sound)); [StrengthLog](https://help.strengthlog.com/help-article/how-to-use-the-timer) and [Strong](https://apps.apple.com/us/app/strong-workout-tracker-gym-log/id464254577) have one. Smallest version: time since the last ticked set in the session header, next to the minutes. Visible. Inference: a web app cannot be trusted to sound an alert with the phone locked.
- **Log a session for an earlier day.** [StrengthLog](https://help.strengthlog.com/help-article/backdating-a-workout/) has it. Today the date is always the day you start. If Edit in story 26 can change the date, this comes nearly free.
- **Find an old session** by exercise or date. Fine without it at today's volume.
- **Restore a deleted program.** It is only marked as removed in the database, so a restore is possible later.
- **Supersets, bodyweight and measurements.** Common elsewhere, but I would not build them without a need of your own.

**Before friends join**
- **Delete my account.** Apple expects apps that create accounts to let people delete them ([Apple, Managing accounts](https://developer.apple.com/design/human-interface-guidelines/managing-accounts)). A web app is not bound by App Store review, but friends should have it. An email to you is enough at first.
- **Pounds.** Hevy and Strong offer both units ([Hevy, summary](https://help.hevyapp.com/hc/en-us/articles/34953292892823-How-to-change-the-measurement-units-Single-exercise-or-all-exercises)). Only matters if a friend lifts in pounds.
- **Adding it to the home screen.** Nothing in the app explains it. From iOS 26 any site added there opens as an app by default ([WebKit](https://webkit.org/blog/16993/news-from-wwdc25-web-technology-coming-this-fall-in-safari-26-beta/)). On older iPhones it needs a manifest or a tag, and `frontend/index.html` has neither. Adding the tag changes nothing inside the app, but on those phones it opens without Safari's bars. Tell friends in the invite rather than on screen.

## Sources

**Opened:** Nielsen Norman (heuristics, response times). Apple Human Interface Guidelines (launching, onboarding, entering data, modality, alerts, undo and redo, managing accounts). W3C (1.4.3, 2.5.7, 3.3.4, 3.3.8). WebKit (storage clearing, [storage policy](https://webkit.org/blog/14403/updates-to-storage-policy/), Safari 26). web.dev (service workers, offline data). MacroFactor (three pages). StrengthLog (three pages). Strong's App Store page.

**Search summaries only:** all Hevy pages, Fitbod, WebKit bug 185400.

**Could not verify:** Strong's own help pages. How Hevy or Strong handle starting a second workout, empty sets at finish, or deloads. Whether Hevy works without signal.
