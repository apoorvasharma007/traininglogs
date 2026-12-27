- The workout files in `inputs/programs/` and `output_training_logs_json/`: the sessions live in the
  database. `scripts/eval_arms.py` now reads its sessions from `eval_data/`, a folder git ignores, and
  the model tests use made-up ones.
