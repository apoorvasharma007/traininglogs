# Decisions

Why the app is built the way it is, for the choices that still hold and that the code alone doesn't
explain. What changed in each version is in `CHANGELOG.md`; how it works today is in
`docs/architecture.md` and `docs/design.html`. When a decision changes, change it here in the same
pull request.

The plan files these came from were removed on 2026-12-28. Their full text is in git history. The
schema change files can't be edited once they've run, so `0001` still names two of the old files:
`db-redesign-plan.md` is the Database part below, and `scripts/migrate_to_accounts.py` did its one job
for 5.0.0.

## Database

Designed for a million users while serving ten (2026-10-06), because changing it was cheap then.

- **Keys mean nothing.** Every `id` is a time-ordered UUID (version 7) made by our code. No id is built
  from data or chosen by the phone. A rule like "the same note twice" is a unique constraint per user,
  not a key.
- **Every row has an owner.** Everything except shared reference data has `user_id`, and a child points
  at its parent by `(user_id, parent_id)`. So the database itself refuses a row whose owner differs
  from its parent's. Every index on owned data leads with `user_id`, which also lets the data be split
  by user later without a redesign.
- **Row-level security is on with no policies.** Supabase's automatic web API can't reach any row;
  only the server's own connection reads data.
- **The app has its own `users`**, mapped to the sign-in account by `auth_id`. Changing the sign-in
  service would touch one table. The private account is `users`; the public-facing part is `profiles`.
- **Dates that are the person's data come from their phone.** Counts of days (deload, trends) use the
  server's UTC date, where a day either way around midnight doesn't matter.
- **Confirmation cards are only for notes.** A live session is saved straight from what you logged.
  Every session links to the input it came from.
- **Mark, don't delete.** A deleted program or workout is marked `archived_at`, so it can be restored.
- **Schema changes run by hand**, with `scripts/migrate.py`, and `schema_migrations` records which have
  run. Before that, nothing recorded which database had which change, and four columns once went
  missing in production.
- **Staging's `users.timezone` defaults to `Asia/Kolkata`**, production's and the file's to `UTC`.
  Staging is test data and nothing reads the column, so it was left alone.

## Exercises

The lists, the counting rule and the screens are in `exercise-library-plan.md`.

- **An exercise is picked, never matched by name.** Two spellings used to be two exercises, and
  nothing knew that a cable fly works the chest.
- **Two tables, not one.** `library_exercises` is written only by the loader, and `custom_exercises`
  belong to a person. A session or plan exercise has a column for each and a check that exactly one is
  set. One table was tried on a scratch database (2026-10-26): with an empty owner for the library, one
  person's session could point at another's custom exercise; with a "library" owner, a loader update
  missing one filter renamed a person's exercise.
- **Saving a session never creates an exercise.** Making a custom one is always its own tap.
- **Other names are search words and never link.** "Shoulder press" and "calf raise" each fit several
  library exercises, so a silent link would guess wrong.
- **Key Lifts are a list of ids on `users`**, not a table of their own: a pin is a display choice, and a
  stale id only hides a tile.

## The app

- **A session never waits for the network.** It lives on the phone, every change is saved there, and
  Finish puts it in an outbox that keeps it until the server has it.
- **AI never runs inside a session.** A session has to work offline, instantly and for free. AI is for
  turning free text into structured data, or for something you ask for once and check yourself. Never
  where a simple rule is reliable.
- **Weights are kilograms.** A switch to pounds would convert every weight on screen; it waits until
  someone needs it.
- **Estimated max uses a formula, not an RPE chart**, because published charts disagree with each
  other. A set without an RPE gives no estimate, since nobody knows how many reps were left.
- **Pull-ups show reps**, because the app stores no bodyweight.
- **A browser can't cancel the back button**, so unsaved changes to a program are kept instead of asked
  about.
- **The look** (locked 2026-10-04) is Geist and Geist Mono, Lucide icons, and the colours in
  `frontend/src/index.css`. Light and dark follow the phone. Motion is off when the phone asks for
  less.

## Hosting

- **Google Cloud Run in `us-east1`**, because its free tier covers this app and applied only in North
  America when it was picked (2026-10-03). Fly, the first plan, has no free tier. The database is on Supabase in Singapore, so
  every query crosses the Pacific.
- **Terraform owns the setup and the deploy owns which version runs.** Secrets are created empty and
  filled in by hand, so none is ever in Terraform's state. GitHub signs in with short-lived tokens, so
  no key file exists.
- **Staging is its own Google Cloud project and database.** `dev` deploys there.
- **Releases are merge commits.** Squashing into `dev` or `main` splits their history from the branches.

## AI reading notes

Parked since 2026-10-28. What was learned, and how it comes back, is in `docs/ai-extraction.md`.
