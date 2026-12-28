# scripts/

The scripts you run by hand, run from the repo root with `.venv/bin/python scripts/<name>.py`. Each one's
docstring has the full usage. Anything else gets written when it's needed.

| Script | What it does | Costs money |
|---|---|---|
| `eval_arms.py` | Scores the AI extraction against an answer key: set counts, weights, reps, RPE, warmups. Both come from `eval_data/`, which git ignores: the sessions aren't in the repo. Run it before and after a prompt change to see whether accuracy moved. | Yes |
| `eval_ab.py` | Compares models (Haiku and Groq) on the same sessions. `eval_arms.py` also imports its response cache and cost tracking, so it stays even when you don't use it directly. | Yes, for Haiku |
| `migrate.py` | Shows which schema change files a database hasn't run, and runs them with `--apply`. | No |
| `load_exercise_library.py` | Loads the exercise library and free-exercise-db into a database. Dry run unless `--apply`. | No |
| `copy_prod_to_dev.py` | Copies production into the local dev database or staging, to try the app on real data. Only reads production. | No |
| `changelog.py` | Gathers the fragments in `changelog.d/` into `CHANGELOG.md` at release (`--release <version>`), or shows what the next release would say. | No |

Both eval scripts cache every model response on disk in `eval_runs/.cache/`, so a re-run never
pays twice for the same call. Before any paid run:

1. Run it with `--dry-run`. It lists every call it would make, which ones are already cached,
   and spends nothing.
2. Run it for real with `--max-cost`, which stops before the next call once spending passes the
   cap.

A prompt or schema change changes the cache key, so the next run pays again. Batch prompt
changes into one measurement instead of measuring each one.
