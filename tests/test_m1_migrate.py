"""M1 (scripts/m1_migrate_exercises.py) against the real test DB. Delete with the script."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

from signed_in import TEST_DB_URL, USER_A, USER_B, clean_test_data, save_session
from traininglogs.db import library
from traininglogs.db.db import get_connection
from traininglogs.db.ids import new_id
from traininglogs.db.programs import create_program

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import m1_migrate_exercises as m1  # noqa: E402

MAPPING = {"Squat": "Squat (Barbell)", "My Thing": None}


@pytest.fixture()
def conn():
    c = get_connection(TEST_DB_URL)
    clean_test_data(c)
    yield c
    c.rollback()
    clean_test_data(c)
    c.close()


def _rows(conn, sql: str, *args) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _library_id(conn, name: str) -> str:
    return _rows(conn, "SELECT id::text FROM library_exercises WHERE name = %s", name)[0][0]


def _old_data(conn) -> None:
    """A session, a plan with alternative names and a pinned lift, as they are just after 0004."""
    save_session(conn, {"date": "2026-01-01", "exercises": [
        {"name": name, "number": i, "sets": [{"number": 1, "weight_kg": 60, "rep_count": {"full": 5, "partial": 0}}]}
        for i, name in enumerate(("Squat", "My Thing"), start=1)
    ]})
    squat = _rows(conn, "SELECT id::text FROM custom_exercises WHERE name = 'Squat'")[0][0]
    create_program(conn, USER_A, "Plan", [{"name": "Day 1", "exercises": [{
        "library_exercise_id": None, "custom_exercise_id": squat, "warmup_sets": 0, "working_sets": 3,
        "target_reps": 5, "amrap": False, "alternatives": [],
    }]}])
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE program_workout_exercises SET alternatives = %s",
            (["My Thing", "Bench Press (Barbell)", "Brand New"],),
        )
        cur.execute("UPDATE users SET key_lifts = %s WHERE id = %s", (["Squat"], USER_A))
    conn.commit()


def _session_exercises(conn) -> list[tuple]:
    return _rows(
        conn,
        "SELECT e.name, l.name, c.name FROM workout_session_exercises e"
        " LEFT JOIN library_exercises l ON l.id = e.library_exercise_id"
        " LEFT JOIN custom_exercises c ON c.id = e.custom_exercise_id ORDER BY e.position",
    )


def test_every_exercise_in_the_mapping_file_is_in_the_library() -> None:
    mapped = {v for v in yaml.safe_load(m1.MAPPING_FILE.read_text()).values() if v}
    assert mapped <= {e["name"] for e in library.read_library()}


def test_moves_linked_names_to_the_library_and_keeps_the_stored_names(conn) -> None:
    _old_data(conn)
    with conn.cursor() as cur:
        m1.migrate(cur, USER_A, MAPPING)

    assert _session_exercises(conn) == [("Squat", "Squat (Barbell)", None), ("My Thing", None, "My Thing")]
    assert _rows(
        conn,
        "SELECT coalesce(l.name, c.name), l.name IS NOT NULL FROM program_workout_exercise_alternatives a"
        " LEFT JOIN library_exercises l ON l.id = a.library_exercise_id"
        " LEFT JOIN custom_exercises c ON c.id = a.custom_exercise_id ORDER BY a.position",
    ) == [("My Thing", False), ("Bench Press (Barbell)", True), ("Brand New", False)]
    assert _rows(conn, "SELECT key_lifts FROM users WHERE id = %s", USER_A)[0][0] == [_library_id(conn, "Squat (Barbell)")]


def test_a_second_run_changes_nothing(conn) -> None:
    _old_data(conn)
    with conn.cursor() as cur:
        m1.migrate(cur, USER_A, MAPPING)
        again = m1.migrate(cur, USER_A, {**MAPPING, "Brand New": None})

    assert again["links"] == []
    assert again["alternatives"] == again["key_lifts"] == 0
    assert set(again["repointed"].values()) == {0}


def test_someone_else_links_only_on_an_exact_library_name(conn) -> None:
    with conn.cursor() as cur:
        for name in ("squat (barbell)", "Squat"):
            cur.execute("INSERT INTO custom_exercises (id, user_id, name) VALUES (%s, %s, %s)", (new_id(), USER_B, name))
        m1.migrate(cur, USER_A, MAPPING)

    assert _rows(
        conn,
        "SELECT c.name, l.name FROM custom_exercises c LEFT JOIN library_exercises l"
        " ON l.id = c.linked_library_exercise_id WHERE c.user_id = %s ORDER BY c.name",
        USER_B,
    ) == [("Squat", None), ("squat (barbell)", "Squat (Barbell)")]


def test_the_owners_exact_library_name_needs_no_line_in_the_file(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO custom_exercises (id, user_id, name) VALUES (%s, %s, %s)",
            (new_id(), USER_A, "Front Squat (Barbell)"),
        )
        report = m1.migrate(cur, USER_A, MAPPING)

    assert report["links"] == ["Front Squat (Barbell): custom -> Front Squat (Barbell)"]


def test_an_old_built_in_pin_nobody_logged_becomes_its_library_exercise(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("UPDATE users SET key_lifts = %s WHERE id = %s", (["Pull-up", "Sled Push"], USER_B))
        report = m1.migrate(cur, USER_A, MAPPING)
        cur.execute("SELECT key_lifts FROM users WHERE id = %s", (USER_B,))
        pins = cur.fetchone()[0]

    assert report["created"] == ["Sled Push"]
    assert pins[0] == _library_id(conn, "Pull-up (Bodyweight)")


@pytest.mark.parametrize("mapping, message", [
    ({"Squat": "Squat (Barbell)"}, "doesn't list: My Thing"),
    ({**MAPPING, "Squat": "Squat (Imaginary)"}, "Not library exercises: Squat \\(Imaginary\\)"),
])
def test_refuses_an_incomplete_or_wrong_mapping(conn, mapping, message) -> None:
    _old_data(conn)
    with conn.cursor() as cur, pytest.raises(m1.MigrationError, match=message):
        m1.migrate(cur, USER_A, mapping)


def test_refuses_if_anything_but_an_exercise_id_changed(conn, monkeypatch) -> None:
    _old_data(conn)
    repoint = m1._repoint

    def also_edits_a_set(cur):
        cur.execute("UPDATE workout_session_sets SET weight_kg = weight_kg + 1")
        return repoint(cur)

    monkeypatch.setattr(m1, "_repoint", also_edits_a_set)
    with conn.cursor() as cur, pytest.raises(m1.MigrationError, match="workout_session_sets"):
        m1.migrate(cur, USER_A, MAPPING)
