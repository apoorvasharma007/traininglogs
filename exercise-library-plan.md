# Exercise library plan

Every exercise someone logs means one thing: a library exercise or one of their own custom exercises,
picked by id. The library knows each one's muscles, joint actions, movement patterns and equipment, so
progress can be read by muscle and not by typed name.

The library, the picker and custom exercises are live since 6.0.0 (`CHANGELOG.md`). This file keeps
what the code still points to: the approved lists (sections 1 to 3), the rules behind what's built
(sections 4 to 8), and the approved designs that aren't built yet (section 9). How it got built, step
by step, is in this file's git history before 2026-12-28.

## ▶ Resume here

Goals come first (`goals-plan.md`). What's left from this plan:

- [ ] Schema change `0005`: drop `program_workout_exercises.alternatives` (the old names) and turn
      `users.key_lifts` into `UUID[]`. The code already stores ids in it. It drops a column, so it runs
      after a deploy that no longer reads it, and production needs its own yes.
- [ ] My Exercises, called F3: edit your custom exercises, link one to a library exercise, unlink it,
      add missing muscles. The server can already do all of it (`PUT /exercises/{custom_exercise_id}`);
      no screen calls it. Its wording and look get approved again before it's built.
- [ ] The Progress tiles and Profile (section 9), after goals.
- [ ] Time and distance boxes in a set (part of `goals-plan.md`). Log in the Custom Exercise sheet
      becomes Measure with that design.
- [ ] Search `free_exercise_db` too (876 exercises, on the server, online only) when nothing in the
      library or the person's own exercises matches. A result that a library exercise links to shows
      that library exercise. A pick is copied into the person's custom exercises, never straight into
      the library; the most picked get reviewed for adding.
- [ ] Trim Apoorva's own spellings out of the shared `other_names` ("bottom half db flye").
- [ ] When the server counts sets by muscle group, it and the app read one list. Today the groups are
      only in `frontend/src/lib/lists.ts`.

## Design

### 1. What an exercise records (approved 2026-10-11)

| Field | How many | Required | Values |
|---|---|---|---|
| Name | one | yes | "Bench Press (Barbell)" |
| Other names | any number | no | how people write it: "bench", "bb bench"; search words only, never used to link (changed 2026-10-11) |
| Equipment | one | yes | barbell, ez bar, trap bar, dumbbell, kettlebell, cable, machine, smith machine, band, medicine ball, sled, box, jump rope, bodyweight, other |
| Measures | one or more | yes | weight, reps, time, distance |
| Compound | one | no | yes (moves two or more joints) or no (isolation); `compound` in the database, renamed from Type 2026-10-11 so it can't be mistaken for movement patterns |
| Primary muscles | one or more | yes | from the muscle list; each counts 1 set |
| Secondary muscles | any number | no | from the muscle list; each counts 0.5 sets |
| Joint actions | any number | no | from the joint action list, e.g. hip extension, knee extension |
| Movement patterns | any number | no | from the movement pattern list (`movement_patterns`, renamed from patterns 2026-10-12); isolation exercises have none |
| free-exercise-db id | one | no | the matching free-exercise-db exercise, "Barbell_Hip_Thrust"; empty when it has none (section 4) |

Library exercises have every field filled; a person's own exercises may leave the optional ones
empty.

**Measures** are which of the set's existing columns (`weight_kg`, reps, `duration_seconds`,
`distance_meters`) the exercise uses: bench press is weight and reps, a weighted plank weight and
time, a farmer carry weight and distance, a run distance and time. The set row shows those boxes
by default; any box can still be filled. Progress picks a headline number per combination
(heaviest set or estimated 1RM, most reps, longest hold, heaviest load over the distance, pace);
the exact rule is decided in step 6.

**Counting sets per muscle:** a set counts 1 for each primary muscle and 0.5 for each secondary
muscle, worked out when read, never stored. 3 sets of bench press give the chest 3 and the
triceps 1.5. This is the "fractional" method that fit best in Pelland et al. (Sports Medicine
2026, meta-regression of 67 studies). Weekly sets per muscle and recovery tracking read these
totals.

**Counting by group (agreed 2026-10-11):** Pelland and Fitbod count chest or triceps as one
muscle. Our groups split some (Upper Chest and Mid/Lower Chest, two triceps muscles), so adding
them would count one set twice: a pressdown would give triceps 2. A group's count for a set is
its highest muscle: 1 if any of its muscles is primary, 0.5 if only secondary, 0 otherwise. So
a bench press set gives chest 1 and triceps 0.5. The per-muscle numbers stay for detail.

### 2. The fixed lists (approved 2026-10-11)

**Muscles (approved 2026-10-11, Glute Med added the same day): 17 groups, 37 muscles.** An exercise's primary and secondary
muscles are muscles; Progress and recovery total them by group. Checked against anatomy
references (StatPearls, Kenhub, TeachMeAnatomy) and EMG studies.

| Group | Muscles |
|---|---|
| Chest | Upper Chest, Mid/Lower Chest |
| Shoulders | Front Delts, Side Delts, Rear Delts, Rotator Cuff |
| Serratus | Serratus |
| Lats | Lats |
| Upper Back | Upper Traps, Mid Traps, Lower Traps, Rhomboids |
| Lower Back | Spinal Erectors, Quadratus Lumborum |
| Biceps | Biceps, Brachialis |
| Triceps | Triceps Long Head, Triceps Lateral/Medial Heads |
| Forearms | Brachioradialis, Forearm Flexors, Forearm Extensors |
| Core | Abs, Obliques, Transverse Abdominis |
| Glutes | Glute Max, Glute Med |
| Hips | Abductors, Adductors, Hip Flexors |
| Quads | Rectus Femoris, Vastus Muscles |
| Hamstrings | Hamstrings |
| Calves | Gastrocnemius, Soleus |
| Shins | Tibialis |
| Neck | Neck Flexors, Neck Extensors |

What each one covers, where it isn't obvious:
- Upper Chest is the clavicular head; Mid/Lower Chest is the sternocostal head (most of the
  muscle) and the small abdominal part.
- Lats include teres major. Rotator Cuff is supraspinatus, infraspinatus, teres minor and
  subscapularis.
- Upper Traps also extend the neck; they stay under Upper Back.
- Brachialis isn't part of the biceps; the group keeps the name people search for.
- Brachioradialis is a forearm muscle that bends the elbow (hammer and reverse curls).
- Glute Max and Glute Med (split out 2026-10-11, since people train the side glute on its own);
  Abductors are what's left of the hip abductors, glute min and TFL. Hip Flexors are iliopsoas and
  sartorius; rectus femoris counts under Quads.
- Triceps Long Head and Rectus Femoris are split out because they cross a second joint
  (shoulder, hip).
- Neck Flexors: sternocleidomastoid. Neck Extensors: splenius and the deep neck extensors.

**Joint actions (approved 2026-10-11): 11 joints, 44 actions.** Plain name, anatomical joint in
brackets.

| Joint | Actions |
|---|---|
| Shoulder (glenohumeral) | flexion, extension, abduction, adduction, horizontal abduction, horizontal adduction, internal rotation, external rotation |
| Shoulder blade (scapulothoracic) | elevation, depression, protraction, retraction, upward rotation, downward rotation |
| Elbow | flexion, extension |
| Forearm (radioulnar) | pronation, supination |
| Wrist | flexion, extension, radial deviation, ulnar deviation |
| Trunk (thoracic and lumbar spine) | flexion, extension, lateral flexion, rotation |
| Neck (cervical spine) | flexion, extension, lateral flexion, rotation |
| Hip | flexion, extension, abduction, adduction, internal rotation, external rotation |
| Knee | flexion, extension, internal rotation, external rotation |
| Ankle (talocrural) | dorsiflexion, plantarflexion |
| Foot (subtalar) | inversion, eversion |

Knee rotation happens only with the knee bent (about 20 to 30° inward, 30 to 40° outward); it's
trained in mobility and knee rehab work, such as seated tibial rotations.

**Movement patterns (approved 2026-10-11): 15.** No single scientific standard exists; this follows
coaching consensus (Dan John, John Rusin) and the anti-movement model for core training.

| Kind | Movement patterns |
|---|---|
| Lower body | Squat, Hinge, Lunge |
| Push | Horizontal Push, Vertical Push |
| Pull | Horizontal Pull, Vertical Pull |
| Whole body | Carry, Jump, Throw |
| Trunk | Rotation, Anti-Rotation, Anti-Extension, Anti-Flexion, Anti-Lateral Flexion |

- Compound or isolation is the Type field, not a pattern. Isolation exercises have no pattern;
  their joint actions describe them (a crunch is trunk flexion).
- An exercise can have more than one pattern: a thruster is Squat and Vertical Push.
- No Locomotion pattern: sprints, crawls and sled pushes have no pattern.

### 3. Variations (approved 2026-10-11)

Grip, stance, arm and angle variations are their own exercises ("Lat Pulldown (Cable, Neutral
Grip)"), as Hevy does. Each variation has its own muscles (incline press: Upper Chest primary).
The family is the name before the brackets, so Progress can show "Lat Pulldown" together or
apart without a parent field (dropped 2026-10-11: it duplicated the name, and grouping
differently named exercises like Preacher Curl and Bayesian Curl would mix loads that don't
compare). It can be added later as one optional column.

Range of motion and pauses are not variations: bottom-half reps are partial reps on the full
exercise, and a pause is tempo. The app has no tempo input yet (`rep_tempo` is free text filled
only by the old text extraction); adding one is a separate change.

### 4. Where the library comes from

free-exercise-db (public domain) gave the starting data. Our library is ours and grown by hand:
`src/traininglogs/db/exercise_library.yaml`, 163 exercises, reviewed by Apoorva, loaded with
`scripts/load_exercise_library.py`. Their 876 rows sit unchanged in their own table,
`free_exercise_db`, from one pinned commit, and `library_exercises.free_exercise_db_id` links ours to
theirs. Their data never fills our columns; it's for cross-checking. No forced matches: an exercise
they don't have stays unlinked. Showing their images or instructions is a visual change and needs
Apoorva's yes.

### 5. A person's own exercises

Custom exercises are for what the library lacks. They belong to the person who made them, nobody else
sees them, and they never change the library. A new one needs a name and a primary muscle; everything
else is optional. They count in Progress like library ones. Old names that became custom exercises may
have no muscle yet; they count nowhere by muscle until the owner adds one. Names people create get
reviewed from time to time and added to the library.

### 6. Logging

The exercise name box searches the library and the person's own exercises on the phone, so it works
offline once the app has loaded the list. A pick sends the exercise's id, never its name. The list
isn't kept on the phone between restarts yet.

### 7. Old logs

Every name from before the library was moved onto it once, with a one-off script and a mapping Apoorva
reviewed. Stored names and sets didn't change, only links. The script is gone; it's in git history
(`scripts/m1_migrate_exercises.py`, called M1).

### 8. Reading by exercise, not by name

History, last time's sets, Progress and Key Lifts match by exercise id. A custom exercise linked to a
library one counts as that library exercise. There is no third kind of exercise and the database
refuses one; why it's built that way is in `docs/decisions.md`.

### 9. Screens

**Built. These rules hold unless Apoorva changes them:**

- Picker: results are library exercises and your custom ones (grey "Custom" tag). Search words are the
  name, the library's other names and your own names for a linked exercise. `Matches "…"` shows only
  when the name itself didn't match. An exact name comes first, and typos are forgiven only when the
  strict search finds nothing. "Custom" is the last row when nothing has exactly the typed name.
- The name box moves to the top of the screen and the list fills the room above the keyboard. Enter
  picks the shaded top row. Leaving the box without picking saves nothing.
- Custom Exercise sheet: a name and a primary muscle, picked on a body figure, front and back side by
  side. A tap on a group whose muscles share a job (Chest, Biceps, Triceps, Quads, Calves, Glutes, Lower
  Back) marks the whole group; the mixed ones (Shoulders, Hips, Neck, Core, Upper Back, Forearms) open
  so you pick. Compound is never asked: it's worked out from the joint movements.
- Muscle groups, the muscles in them and joints run head to toe. Everything else is alphabetical.
- Names on screen: Primary Muscles, Secondary Muscles, Joint Movements (the column is
  `joint_actions`), Movement Patterns.

**Approved, not built.** Only what's written here gets built, never extras copied from a mockup. The
order and shape may change with goals.

- **Progress redesign**: an overview of tiles, each doing one job (strength, volume per muscle
  group, what hasn't been trained, and others), each opening a sub-page. Metrics and visuals
  come from a research pass (2026-10-11), then a mockup approved before building. Agreed so far:
  - Volume per muscle group shows the counts only, no target bands.
  - Strength against bodyweight for the key lifts (deadlift, squat, bench press, pull-up, row)
    and bodyweight maxes such as most pull-ups: "squat 2.2x bodyweight".
    The number is the estimated max (Epley with RPE, as Progress uses now) over the bodyweight
    on that date, with "heaviest lifted 140 kg × 5" underneath. Pull-up (Bodyweight) shows best
    reps only; Pull-up (Weighted) is its own exercise and its estimated max is the added weight
    alone. Bodyweight is never added to a lift's load.
  - A Skills tile: best hold time or best clean reps. Each person picks their skills in
    Settings, like Key Lifts, starting from a default list.
  - A front and back body map, drawn with the figure the Custom Exercise sheet already uses
    (`BodyFigure.tsx`).
  - Left out: recovery percentages, tonnage across exercises, composite scores.
  - Chart details are decided on mockups.
  - Approved on the mockup (2026-10-12, https://claude.ai/artifact/Gv916fCpkybdLy8e9JtPwf;
    its bugs get fixed in the build):
    - Overview, in order: Muscle Volume (full width: total sets this week, one small bar per
      group from Neck to Shins, "Sets per muscle group."), Strength and Skills side by side
      (first three each, then "+N more"), and Not Trained as a small row. No subtitle.
    - Muscle Volume page: week picker at the top (Monday to Sunday, arrows back through earlier
      weeks), the body map follows it. Each group opens to its muscles and an 8-week bar chart
      captioned with its date range; tapping a bar picks that week. Footer: "A set counts 1 for
      its primary muscle group and 0.5 for each secondary one. One set of bench press counts 1
      for Chest and 0.5 each for Triceps and Shoulders."
    - Group rule: a set counts once per group, 1 if any primary muscle is in it, else 0.5 if
      any secondary one is. Muscle rows count per muscle.
    - Not Trained: groups with no sets in the last 20 weeks, with the last date or "Never".
    - Strength page: Key Lifts with an Edit button (reorder, remove, add; moves out of
      Settings), each opening today's lift page. All Exercises is a collapsible list with
      search inside; each row opens the lift page. Other Lifts is gone.
    - Skills page: Edit in the header, same edit list; skills editing lives here, not Settings.
- **Profile**: bodyweight (the person updates it when it changes; each update kept with its
  date, so past ratios use the weight at the time), height, and date of birth (age is worked
  out from it). Approved on the mockup (2026-10-12,
  https://claude.ai/artifact/P6y4a98aj3y6Pir7qDaC5Q); only these parts get built:
  - A Profile row in Settings under Account, subtitle "Bodyweight, height, date of birth",
    current weight on the right. It opens its own page.
  - Bodyweight: current weight large, with the date it was logged. "Update" opens a sheet with
    a kg box and a date (today by default); Save is off until a weight is typed. Entries listed
    newest first; tapping one opens the same sheet to change or delete it. Every change offers
    Undo. No chart.
  - Height (cm) and Date of Birth (shown with the age, "14 Mar 1997 (29)") are rows that open a
    sheet; empty ones show "Add".
  - Units are kg and cm only.
  - A set's ratio uses the latest entry on or before its date; sets older than the first entry
    use the first entry.
  - Strength with no bodyweight logged shows estimated max in kg, plus one row linking to
    Profile: "Add your bodyweight in Profile to see these as ratios."
  - Not decided by the mockup: whether Profile and My Exercises share a card or each get a
    SectionCard. Ask before building.
- **Linking**: past names show the library name once linked (History, Progress, sessions); the
  typed name shows on My Exercises. Linking an own exercise to a library one makes the library's
  muscles, equipment and measures count, past sets included; the own version is kept, so
  unlinking restores it; both show what changes and offer Undo.
- **My Exercises** (mockup, 2026-10-12: https://claude.ai/artifact/84eR4cUKKa8EkYsJfmvHi1; its
  Unrecognized section is out of date, since every name is now a library or a custom exercise): a
  Settings row that opens a page of your custom exercises. "+ Add" opens the Custom Exercise sheet
  empty; tapping one opens it filled, to edit. "Link to a Library Exercise" opens a full-height search
  over the library only and confirms with the session count. Every change offers Undo. No suggested
  matches.
