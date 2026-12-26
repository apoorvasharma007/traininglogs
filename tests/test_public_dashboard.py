"""GET /public/dashboard, the one endpoint that shows training without a sign-in: what it shows, and
that nothing else about its owner, and nothing at all about anyone else, can come out. Against the
real test DB."""
from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from signed_in import TEST_DB_URL, USER_A, USER_A_AUTH, USER_B, auth, clean_test_data, exercise_ref, save_session
from traininglogs.analytics.public_dashboard import PUBLIC_LIFTS, public_dashboard
from traininglogs.api.schemas import PublicDashboard, PublicLift, PublicSession
from traininglogs.db.db import apply_schema, get_connection
from traininglogs.db.ids import new_id

URL = "/public/dashboard"
PRIVATE = "sore wrist, skipped the last set"


def lift_set(weight: float | None, reps: int, **more) -> dict:
    return {"weight_kg": weight, "rep_count": {"full": reps, "partial": 0}, **more}


def session(day: str, focus: str, *exercises: tuple[str, list[dict]], **more) -> dict:
    return {
        "date": day, "focus": focus, **more,
        "exercises": [
            {"number": n, "name": name, "notes": PRIVATE, "sets": [{"number": i, **s} for i, s in enumerate(sets, 1)]}
            for n, (name, sets) in enumerate(exercises, 1)
        ],
    }


@pytest.fixture()
def conn():
    c = get_connection(TEST_DB_URL)
    apply_schema(c)
    clean_test_data(c)
    yield c
    clean_test_data(c)
    c.close()


@pytest.fixture()
def client(conn, monkeypatch):
    from traininglogs.api import app as server

    monkeypatch.setattr(server, "_public_dashboard", None)
    monkeypatch.setenv("PUBLIC_DASHBOARD_USER_ID", USER_A)
    with TestClient(server.app) as c:
        yield c


def test_shows_the_best_of_each_lift_and_every_session_oldest_first(client, conn) -> None:
    save_session(conn, session("3002-01-08", "Upper", ("Squat (Barbell)", [
        lift_set(102.5, 2), lift_set(102.5, 3), lift_set(110, 0)]), ("Pull-up (Weighted)", [lift_set(15, 4)])))
    save_session(conn, session("3002-01-01", "Lower", ("Squat (Barbell)", [lift_set(80, 5), lift_set(90, 1)]),
                               ("Pull-up (Bodyweight)", [lift_set(None, 8), lift_set(None, 11)])))
    save_session(conn, session("3002-01-15", "Lower", ("Squat (Barbell)", [lift_set(102.5, 3)])))

    r = client.get(URL)
    assert r.status_code == 200
    assert r.json() == {
        "lifts": [
            {"name": "Weighted pull-up", "best": 15.0, "unit": "kg", "reps": 4, "date": "3002-01-08", "first": None, "added": True},
            {"name": "Squat", "best": 102.5, "unit": "kg", "reps": 3, "date": "3002-01-08", "first": 90.0, "added": False},
            {"name": "Pull-up", "best": 11.0, "unit": "reps", "reps": None, "date": "3002-01-01", "first": None, "added": False},
        ],
        "workouts": [
            {"date": "3002-01-01", "focus": "Lower"}, {"date": "3002-01-08", "focus": "Upper"},
            {"date": "3002-01-15", "focus": "Lower"},
        ],
    }


def test_no_note_id_or_user_detail_comes_out(client, conn) -> None:
    session_id = save_session(conn, session(
        "3002-01-01", "Upper", ("Bench Press (Barbell)", [lift_set(60, 5, notes=PRIVATE, rpe=8.0)]),
        notes=PRIVATE, program="Private program"), text=PRIVATE)
    body = client.get(URL).text
    assert "Bench press" in body
    for secret in (PRIVATE, "wrist", "Private program", session_id, USER_A, USER_A_AUTH, "@"):
        assert secret not in body


def test_someone_elses_training_never_shows(client, conn) -> None:
    save_session(conn, session("3002-01-01", "A's day", ("Squat (Barbell)", [lift_set(60, 5)])))
    save_session(conn, session("3002-01-02", "B's day", ("Squat (Barbell)", [lift_set(200, 5)]),
                               ("Deadlift (Barbell)", [lift_set(250, 1)])), user=USER_B)
    mine = client.get(URL).json()
    assert [(lift["name"], lift["best"]) for lift in mine["lifts"]] == [("Squat", 60.0)]
    assert [w["focus"] for w in mine["workouts"]] == ["A's day"]


def test_nothing_in_a_request_can_name_another_person(client, conn) -> None:
    from signed_in import USER_B_AUTH

    save_session(conn, session("3002-01-02", "B's day", ("Squat (Barbell)", [lift_set(200, 5)])), user=USER_B)
    nothing = {"lifts": [], "workouts": []}
    for name in ("user_id", "user", "owner", "PUBLIC_DASHBOARD_USER_ID"):
        assert client.get(URL, params={name: USER_B}).json() == nothing
    assert client.get(URL, headers=auth(USER_B_AUTH)).json() == nothing
    assert client.get(f"{URL}/{USER_B}").status_code == 404
    assert client.post(URL, json={"user_id": USER_B}).status_code == 405


@pytest.mark.parametrize("setting", [None, "", "not-an-id"])
def test_there_is_none_unless_the_server_names_an_owner(client, conn, monkeypatch, setting) -> None:
    save_session(conn, session("3002-01-01", "Upper", ("Squat (Barbell)", [lift_set(60, 5)])))
    if setting is None:
        monkeypatch.delenv("PUBLIC_DASHBOARD_USER_ID")
    else:
        monkeypatch.setenv("PUBLIC_DASHBOARD_USER_ID", setting)
    assert client.get(URL).status_code == 404


def test_the_other_endpoints_still_need_a_pass(client) -> None:
    for path in ("/sessions", "/progress/lifts", "/exercises", "/me/export"):
        assert client.get(path).status_code == 401


def test_other_lifts_and_custom_exercises_stay_private(client, conn) -> None:
    """A lift that isn't on the list doesn't show, and neither does a custom exercise, even one named
    like a lift that is. A custom exercise linked to a listed lift counts as that lift."""
    squat = exercise_ref(conn, "Squat (Barbell)")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO custom_exercises (id, user_id, name, linked_library_exercise_id) VALUES (%s, %s, %s, %s)",
            (new_id(), USER_A, "My secret squat", squat["library_exercise_id"]),
        )
    conn.commit()
    save_session(conn, session("3002-01-01", "Upper", ("Clean (Barbell)", [lift_set(70, 1)]),
                               ("My secret curl", [lift_set(20, 8)]), ("My secret squat", [lift_set(95, 2)])))
    body = client.get(URL)
    assert [(lift["name"], lift["best"]) for lift in body.json()["lifts"]] == [("Squat", 95.0)]
    assert "secret" not in body.text and "Clean" not in body.text


def test_a_website_may_read_it_and_it_is_kept_a_while(client, conn) -> None:
    save_session(conn, session("3002-01-01", "Upper", ("Squat (Barbell)", [lift_set(60, 5)])))
    first = client.get(URL, headers={"Origin": "https://example.com"})
    assert first.headers["access-control-allow-origin"] == "*"
    assert first.headers["cache-control"] == "public, max-age=300"
    # A second request inside the five minutes gets the same answer without reading every set again.
    save_session(conn, session("3002-01-02", "Lower", ("Squat (Barbell)", [lift_set(70, 5)])))
    assert client.get(URL).json() == first.json()


def test_every_listed_lift_is_in_the_library(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT name FROM library_exercises WHERE name = ANY(%s)", ([lift.exercise for lift in PUBLIC_LIFTS],))
        assert {row[0] for row in cur.fetchall()} == {lift.exercise for lift in PUBLIC_LIFTS}


def test_a_column_added_to_the_sessions_read_later_stays_private() -> None:
    row = {"date": date(3002, 1, 1), "focus": None, "notes": PRIVATE, "user_id": USER_A}
    assert public_dashboard([], [row]) == {"lifts": [], "workouts": [{"date": date(3002, 1, 1), "focus": ""}]}


LIFT = {"name": "Squat", "best": 100.0, "unit": "kg", "reps": 3, "date": "3002-01-01", "first": 80.0, "added": False}


def test_the_models_round_trip() -> None:
    whole = {"lifts": [LIFT], "workouts": [{"date": "3002-01-01", "focus": "Upper"}]}
    assert PublicDashboard.model_validate(whole).model_dump(mode="json") == whole


@pytest.mark.parametrize(("model", "value"), [
    (PublicLift, {**LIFT, "notes": PRIVATE}),
    (PublicLift, {**LIFT, "best": 0}),
    (PublicLift, {**LIFT, "unit": "lb"}),
    (PublicSession, {"date": "3002-01-01", "focus": "Upper", "session_id": "x"}),
    (PublicDashboard, {"lifts": [], "workouts": [], "user": "x"}),
])
def test_the_models_refuse_anything_else(model, value) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(value)
