# Goals plan

Progress is the most important part of the app: it's where your training turns into insight. A chart
of past sessions can't say whether you're getting anywhere, because it doesn't know where you want to
go. So Progress gets goals first, and everything else on that tab hangs off them.

## ▶ Resume here

**2026-12-28.** Direction agreed with Apoorva, nothing designed or built. Next: the first box under
To do. The muscle map and My Exercises wait until goals have been tried.

## The idea (Apoorva, 2026-12-28)

1. You set a goal for a month, or any length of time.
2. It breaks into a target for each week.
3. Progress shows where you stand: how much of this week's target you've hit and how far behind you
   are.
4. Session after session, week after week, you see small progress add up.
5. You reach the goal, set the next one, and the cycle repeats.

Goals should cover:

- strength
- calisthenics
- isometrics (holds)
- plyometrics
- mobility
- cardio: running, VO2 max, sprints, pace over a distance

Recovery comes later. Once there's enough data on how a person performs and adapts to their workouts,
AI can give recovery insights for that person.

## What the app has today (checked in the code, 6.0.0)

| Kind of goal | What a set can log now | Missing |
|---|---|---|
| Strength | weight, reps, RPE | nothing |
| Calisthenics and plyometrics counted in reps | reps, RPE | nothing |
| Isometrics, mobility holds | nothing useful | a time box on the set row |
| Running, sprints | nothing useful | time and distance boxes on the set row |
| VO2 max | nothing | how to measure it, not decided |

The database already has columns for a set's time and distance (`duration_seconds`,
`distance_meters`), so those boxes are app work. Bodyweight isn't stored anywhere, so a goal like
"squat twice my bodyweight" needs that first.

## Not decided

- What a goal holds: an exercise, a number and a date, or something looser like "run three times a
  week".
- How a goal turns into weekly targets: you set them, or the app works them out.
- What "behind" means halfway through a week, and what happens to a week you miss.
- How many goals can run at once.
- What Progress shows first, and where Key Lifts goes.

Proposal from Claude, not agreed: try it with one strength goal first, since strength needs no new
input.

## To do

A mockup comes before any code, and each step needs Apoorva's yes.

- [ ] Pick one real strength goal for January and talk through how it should behave, using the
      questions above.
- [ ] A small mockup of that one goal on Progress. Approve the look.
- [ ] Design the data: a table for goals, with its schema change file. Approve it before code.
- [ ] Build it for strength, try it on staging, release it.
- [ ] Use it for a month, then change what didn't work.
- [ ] Time and distance boxes on the set row.
- [ ] Goals for isometrics, mobility and running.
- [ ] Recovery insights, once there's enough data.

## On hold until goals have been tried

- **Muscle map** (Muscle Volume): sets per muscle group each week on the body figure. Design approved
  2026-10-12 (`exercise-library-plan.md`, section 9). Newer mockup:
  https://claude.ai/artifact/CZY2Jgh25EouPnbZNTo4cC. It needs no schema change. It may end up as a view
  inside a goal.
- **My Exercises** (F3): edit your custom exercises and link them to the library. Its look needs
  approving again.
- **The other Progress tiles**: Strength against bodyweight, Skills, Not Trained, and Profile with
  bodyweight. Designs are in the same section 9.
