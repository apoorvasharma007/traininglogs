# traininglogs

A web app for logging your training set by set, and seeing whether it's working.

You follow a program, and the app opens its next workout with last time's weights and reps in grey.
Doing the same as last time? Tap the tick. Going heavier? Type over it. The session stays on your phone
until the server has it, so a gym with no signal loses nothing.

- **Programs:** four templates to copy, or build your own.
- **Exercises:** 163 in the library, and you can make your own.
- **Progress:** an estimated max for each lift, from your sets and how hard they were, with records and
  a trend.
- **Your data:** export all of it as CSV or JSON, any day.

The goal is an app that can log any kind of training. Someone who runs, cycles, lifts and practises
skills like reflex drills shouldn't need a different app for each. Today it logs weight and reps. Next
come goals, and with them time and distance ([goals-plan.md](goals-plan.md)).

It runs at https://traininglogs-875429444117.us-east1.run.app. Everyone gets their own account, and for
now it's invite only.

- [docs/design.html](docs/design.html): every screen, and how it's built. GitHub shows the file as code,
  so download it and open it in a browser.
- [docs/architecture.md](docs/architecture.md): the code on one page.
- [roadmap.md](roadmap.md): what's next and what's missing.
- [CHANGELOG.md](CHANGELOG.md): what changed in each version.
