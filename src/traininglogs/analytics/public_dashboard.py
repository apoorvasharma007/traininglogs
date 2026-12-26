"""What the public dashboard on Apoorva's website shows: the best of a fixed list of lifts, and the
date and focus of every session. Nothing else leaves the server without a sign-in pass.

Pure: takes the rows `db.fetch.get_working_set_rows` and `db.fetch.get_sessions` return for the one
owner whose dashboard is public (PUBLIC_DASHBOARD_USER_ID), and picks each field by name, so a
column added to those rows later stays private.
"""
from __future__ import annotations

from dataclasses import dataclass

from traininglogs.analytics.progress import to_set_rows
from traininglogs.analytics.strength import SetRow, set_reps


@dataclass(frozen=True)
class PublicLiftName:
    """A library exercise the dashboard shows, and the plain name it shows it under."""

    exercise: str
    label: str
    # The weight is what was added on top of bodyweight, shown with a plus.
    added: bool = False


# In the order the dashboard shows them. Library exercises by name, which is the same in every
# database (its id isn't). Agreed with Apoorva on 2026-12-27: adding one makes it public.
PUBLIC_LIFTS: tuple[PublicLiftName, ...] = (
    PublicLiftName("Pull-up (Weighted)", "Weighted pull-up", added=True),
    PublicLiftName("Squat (Barbell)", "Squat"),
    PublicLiftName("Deadlift (Barbell)", "Deadlift"),
    PublicLiftName("Bench Press (Barbell)", "Bench press"),
    PublicLiftName("Overhead Press (Barbell)", "Overhead press"),
    PublicLiftName("Chin-up (Weighted)", "Weighted chin-up", added=True),
    PublicLiftName("Pull-up (Bodyweight)", "Pull-up"),
    PublicLiftName("Romanian Deadlift (Barbell)", "Romanian deadlift"),
    PublicLiftName("Pendlay Row (Barbell, Deficit)", "Pendlay row"),
    PublicLiftName("Leg Press (Machine)", "Leg press"),
    PublicLiftName("Lat Pulldown (Cable, Neutral Grip)", "Lat pulldown"),
    PublicLiftName("Leg Extension (Machine)", "Leg extension"),
)


def _score(s: SetRow) -> float:
    """What a set counts for: its reps for a bodyweight lift, its weight for any other."""
    return float((set_reps(s) if s.bodyweight else s.weight_kg) or 0)


def _best(lift: PublicLiftName, sets: list[SetRow]) -> dict | None:
    """The heaviest set with a full rep (most reps, then earliest, on a tie), or the most reps for
    a lift done at bodyweight. None when no set counts."""
    done = [s for s in sets if set_reps(s) and _score(s) > 0 and not (s.bodyweight and s.weight_kg)]
    if not done:
        return None
    top = min(done, key=lambda s: (-_score(s), -(set_reps(s) or 0), s.date))
    first_day = min(s.date for s in done)
    first = max(_score(s) for s in done if s.date == first_day)
    return {
        "name": lift.label,
        "best": _score(top),
        "unit": "reps" if top.bodyweight else "kg",
        "reps": None if top.bodyweight else set_reps(top),
        "date": top.date,
        "first": first if first < _score(top) else None,
        "added": lift.added,
    }


def public_dashboard(set_rows: list[dict], sessions: list[dict]) -> dict:
    by_exercise: dict[str, list[SetRow]] = {}
    for s in to_set_rows(set_rows):
        # Only library exercises: a custom exercise's name is the person's own words.
        if s.library_exercise_id is not None:
            by_exercise.setdefault(s.exercise, []).append(s)
    bests = (_best(lift, by_exercise.get(lift.exercise, [])) for lift in PUBLIC_LIFTS)
    return {
        "lifts": [best for best in bests if best is not None],
        "workouts": [
            {"date": s["date"], "focus": s["focus"] or ""} for s in sorted(sessions, key=lambda s: s["date"])
        ],
    }
