"""M1: move everyone's existing exercise names onto the library (exercise-library-plan.md,
"Migration of existing logs"). A one-off: delete it, its mapping and its test after the
production run.

The owner's custom exercises link by the reviewed mapping file, which must list every one of
their names that isn't exactly a library name; everyone else's link only on an exact library name. Then every session, plan and
alternative that used a linked custom exercise points at the library exercise, plan alternative
names become rows, and Key Lift names become ids. No stored name or set changes: the script
compares every row before and after, and rolls back if anything but the exercise ids moved.

Runs after 0004 and the library load. One transaction; without --apply it rolls back at the end.

    .venv/bin/python scripts/m1_migrate_exercises.py --database-url "$URL" --owner <users.id>
    .venv/bin/python scripts/m1_migrate_exercises.py --database-url "$URL" --owner <users.id> --apply

Production only with Apoorva's approval in the same session, and a backup first.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

import psycopg2
import yaml
from psycopg2.extensions import cursor as Cursor

from traininglogs.db.ids import new_id
from traininglogs.db.insert import name_key

MAPPING_FILE = Path(__file__).parent / "m1_mapping.yaml"
EXERCISE_TABLES = ("workout_session_exercises", "program_workout_exercises", "program_workout_exercise_alternatives")
# What must read the same before and after, without the columns M1 is there to set.
UNCHANGED = {
    "workout_sessions": "to_jsonb(t)",
    "workout_session_exercises": "to_jsonb(t) - 'library_exercise_id' - 'custom_exercise_id'",
    "workout_session_sets": "to_jsonb(t)",
    "program_workout_exercises": "to_jsonb(t) - 'library_exercise_id' - 'custom_exercise_id'",
}


# The old app's built-in Key Lifts, saved as pins by these names; a person may never have logged one.
OLD_BUILT_IN_LIFTS = {
    "squat": "Squat (Barbell)", "bench press": "Bench Press (Barbell)",
    "shoulder press": "Overhead Press (Barbell)", "deadlift": "Deadlift (Barbell)",
    "barbell clean": "Clean (Barbell)", "pull-up": "Pull-up (Bodyweight)",
}


class MigrationError(Exception):
    """Nothing was written; the message says why."""


def _fingerprints(cur: Cursor) -> dict[str, tuple]:
    out = {}
    for table, row in UNCHANGED.items():
        cur.execute(f"SELECT count(*), md5(coalesce(string_agg(({row})::text, '' ORDER BY id), '')) FROM {table} t")
        out[table] = cur.fetchone()
    return out


def _link(cur: Cursor, owner: str, mapping: dict[str, str | None]) -> list[str]:
    cur.execute("SELECT id::text, name FROM library_exercises")
    library = {name: id_ for id_, name in cur.fetchall()}
    unknown = sorted({v for v in mapping.values() if v and v not in library})
    if unknown:
        raise MigrationError(f"Not library exercises: {', '.join(unknown)}")
    # A library exercise's own name needs no line in the file; a line for it still wins.
    wanted = {name_key(name): id_ for name, id_ in library.items()}
    wanted.update({name_key(old): library[new] if new else None for old, new in mapping.items()})

    cur.execute(
        "SELECT c.id::text, c.name, c.linked_library_exercise_id::text, l.name FROM custom_exercises c"
        " LEFT JOIN library_exercises l ON l.id = c.linked_library_exercise_id WHERE c.user_id = %s ORDER BY c.name",
        (owner,),
    )
    mine = cur.fetchall()
    missing = [name for _, name, _, _ in mine if name_key(name) not in wanted]
    if missing:
        raise MigrationError(f"Names the mapping file doesn't list: {', '.join(missing)}")

    names = {id_: name for name, id_ in library.items()}
    changes = []
    for id_, name, linked, linked_name in mine:
        new = wanted[name_key(name)]
        if new != linked:
            cur.execute(
                "UPDATE custom_exercises SET linked_library_exercise_id = %s, updated_at = now() WHERE id = %s",
                (new, id_),
            )
            changes.append(f"{name}: {linked_name or 'custom'} -> {names.get(new, 'custom')}")
    cur.execute(
        "UPDATE custom_exercises c SET linked_library_exercise_id = l.id, updated_at = now() FROM library_exercises l"
        " WHERE c.user_id <> %s AND c.linked_library_exercise_id IS NULL AND lower(l.name) = c.name_key"
        " RETURNING c.name, l.name",
        (owner,),
    )
    return changes + [f"{name}: custom -> {new} (someone else's, exact name)" for name, new in cur.fetchall()]


def _ref(cur: Cursor, user_id: str, name: str, created: list[str]) -> tuple[str | None, str | None]:
    """(library_exercise_id, custom_exercise_id) for a stored name: the person's custom exercise
    of that name (its library exercise if linked), else the library exercise with exactly that
    name or that an old built-in lift meant, else a new custom exercise, noted in `created`."""
    cur.execute(
        "SELECT id::text, linked_library_exercise_id::text FROM custom_exercises WHERE user_id = %s AND name_key = %s",
        (user_id, name_key(name)),
    )
    row = cur.fetchone()
    if row:
        return (row[1], None) if row[1] else (None, row[0])
    cur.execute("SELECT id::text FROM library_exercises WHERE lower(name) = %s", (name_key(OLD_BUILT_IN_LIFTS.get(name_key(name), name)),))
    row = cur.fetchone()
    if row:
        return row[0], None
    custom = new_id()
    cur.execute("INSERT INTO custom_exercises (id, user_id, name) VALUES (%s, %s, %s)", (custom, user_id, name))
    created.append(name)
    return None, custom


def _repoint(cur: Cursor) -> dict[str, int]:
    counts = {}
    for table in EXERCISE_TABLES:
        cur.execute(
            f"UPDATE {table} t SET library_exercise_id = c.linked_library_exercise_id, custom_exercise_id = NULL"
            " FROM custom_exercises c WHERE c.user_id = t.user_id AND c.id = t.custom_exercise_id"
            " AND c.linked_library_exercise_id IS NOT NULL"
        )
        counts[table] = cur.rowcount
    return counts


def _alternatives(cur: Cursor, created: list[str]) -> int:
    cur.execute(
        "SELECT p.user_id::text, p.id::text, p.alternatives FROM program_workout_exercises p"
        " WHERE cardinality(p.alternatives) > 0 AND NOT EXISTS (SELECT 1 FROM program_workout_exercise_alternatives a"
        " WHERE a.program_workout_exercise_id = p.id)"
    )
    added = 0
    for user_id, plan_exercise, names in cur.fetchall():
        for position, name in enumerate(names, start=1):
            library, custom = _ref(cur, user_id, name, created)
            cur.execute(
                "INSERT INTO program_workout_exercise_alternatives (id, user_id, program_workout_exercise_id,"
                " position, library_exercise_id, custom_exercise_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (new_id(), user_id, plan_exercise, position, library, custom),
            )
            added += 1
    return added


def _key_lifts(cur: Cursor, created: list[str]) -> int:
    cur.execute("SELECT id::text FROM library_exercises UNION SELECT id::text FROM custom_exercises")
    ids = {r[0] for r in cur.fetchall()}
    cur.execute("SELECT id::text, key_lifts FROM users WHERE key_lifts IS NOT NULL")
    changed = 0
    for user_id, lifts in cur.fetchall():
        new = []
        for lift in lifts:
            library, custom = (lift, None) if lift in ids else _ref(cur, user_id, lift, created)
            if (library or custom) not in new:
                new.append(library or custom)
        if new != lifts:
            cur.execute("UPDATE users SET key_lifts = %s WHERE id = %s", (new, user_id))
            changed += 1
    return changed


def migrate(cur: Cursor, owner: str, mapping: dict[str, str | None]) -> dict:
    """Does the whole migration in the caller's transaction; raises MigrationError to abandon it."""
    cur.execute("SELECT 1 FROM users WHERE id = %s", (owner,))
    if not cur.fetchone():
        raise MigrationError(f"No user {owner}")
    before = _fingerprints(cur)
    report = {"links": _link(cur, owner, mapping)}
    report["created"] = []
    report["alternatives"] = _alternatives(cur, report["created"])
    report["key_lifts"] = _key_lifts(cur, report["created"])
    report["repointed"] = _repoint(cur)
    after = _fingerprints(cur)
    moved = [table for table in UNCHANGED if before[table] != after[table]]
    if moved:
        raise MigrationError(f"More than exercise ids changed in: {', '.join(moved)}")
    report["rows"] = {table: count for table, (count, _) in after.items()}
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--owner", required=True, help="users.id of the person the mapping file is for")
    parser.add_argument("--apply", action="store_true", help="commit; without it, roll back")
    args = parser.parse_args()

    url = urlparse(args.database_url)
    print(f"Target: {url.hostname} {url.path.lstrip('/')}  ({'APPLY' if args.apply else 'dry run'})\n")
    conn = psycopg2.connect(args.database_url)
    try:
        with conn.cursor() as cur:
            report = migrate(cur, args.owner, yaml.safe_load(MAPPING_FILE.read_text()))
    except MigrationError as err:
        conn.rollback()
        print(f"Nothing changed. {err}")
        return 1

    print(f"links changed: {len(report['links'])}")
    for line in report["links"]:
        print(f"  {line}")
    print(f"custom exercises created: {len(report['created'])}")
    for name in report["created"]:
        print(f"  {name}")
    for table, count in report["repointed"].items():
        print(f"{table} pointed at the library: {count}")
    print(f"alternative rows added: {report['alternatives']}")
    print(f"people whose Key Lifts became ids: {report['key_lifts']}")
    print("unchanged apart from exercise ids:", ", ".join(f"{t} {n}" for t, n in report["rows"].items()))

    if args.apply:
        conn.commit()
        print("\nCommitted.")
    else:
        conn.rollback()
        print("\nDry run: rolled back, nothing changed. Run again with --apply to write it.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
