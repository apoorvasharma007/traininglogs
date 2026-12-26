from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from traininglogs.agent.card_edits import CardEdit, CardOp


class ExerciseRef(BaseModel):
    """Which exercise: a library exercise or one of the person's custom exercises, exactly one."""

    library_exercise_id: Optional[UUID] = None
    custom_exercise_id: Optional[UUID] = None

    @model_validator(mode="after")
    def exactly_one(self) -> ExerciseRef:
        if (self.library_exercise_id is None) == (self.custom_exercise_id is None):
            raise ValueError("pick an exercise: send library_exercise_id or custom_exercise_id, exactly one")
        return self


class NamedExercise(ExerciseRef):
    name: str = Field(description="The exercise's name now, for showing.")


class SessionSummary(BaseModel):
    session_id: str
    date: date
    program: Optional[str]
    phase: Optional[int]
    week: Optional[int]
    focus: Optional[str]
    duration_minutes: Optional[int]
    is_deload_week: Optional[bool]
    weight_unit: str
    exercises: list[str] = Field(default_factory=list, description="Exercise names, in order.")
    # The program workout it was done as, when it was: History names it after the workout.
    program_name: Optional[str] = None
    workout_position: Optional[int] = None
    workout_name: Optional[str] = None
    source_kind: str = Field(description="text (a note), manual (logged in the app) or import.")


class MovementOut(BaseModel):
    number: int
    name: str
    reps: Optional[int]
    duration_seconds: Optional[int]
    notes: Optional[str]


class WarmupSetOut(BaseModel):
    number: int
    weight_kg: Optional[float]
    rep_count: Optional[int]
    notes: Optional[str]


class WorkingSetOut(BaseModel):
    number: int
    weight_kg: Optional[float]
    reps_full: Optional[int]
    reps_partial: Optional[int]
    left_reps_full: Optional[int]
    left_reps_partial: Optional[int]
    right_reps_full: Optional[int]
    right_reps_partial: Optional[int]
    rpe: Optional[float]
    rep_quality: Optional[str]
    rest_minutes: Optional[float]
    rest_seconds: Optional[int]
    duration_seconds: Optional[int]
    distance_meters: Optional[float]
    heart_rate_bpm: Optional[int]
    notes: Optional[str]
    failure_technique: Optional[Any]


class ExerciseOut(BaseModel):
    number: int
    library_exercise_id: Optional[str]
    custom_exercise_id: Optional[str]
    name: str = Field(description="The exercise's name on the day of the session.")
    notes: Optional[str]
    warmup_notes: Optional[str]
    form_cues: Optional[list[str]]
    goal_weight_kg: Optional[float]
    goal_sets: Optional[int]
    goal_rep_min: Optional[int]
    goal_rep_max: Optional[int]
    goal_rest_min: Optional[int]
    goal_rest_seconds: Optional[int]
    goal_distance_meters: Optional[float]
    goal_target_duration_sec: Optional[int]
    sets: list[WorkingSetOut] = []
    warmup_sets: list[WarmupSetOut] = []


class SessionDetail(BaseModel):
    session_id: str
    date: date
    program: Optional[str]
    program_author: Optional[str]
    program_length_weeks: Optional[int]
    phase: Optional[int]
    week: Optional[int]
    is_deload_week: Optional[bool]
    focus: Optional[str]
    duration_minutes: Optional[int]
    weight_unit: str
    user_id: Optional[str]
    user_name: Optional[str]
    source_file: Optional[str]
    notes: Optional[str] = None
    program_name: Optional[str] = None
    workout_position: Optional[int] = None
    workout_name: Optional[str] = None
    source_kind: Optional[str] = Field(None, description="text (a note), manual (logged in the app) or import.")
    warmup: list[MovementOut] = []
    cooldown: list[MovementOut] = []
    exercises: list[ExerciseOut] = []


class CaptureIn(BaseModel):
    content: str = Field(min_length=1, description="The session text, as written.")
    date: date  # today on the phone: the session's date when the note doesn't give one
    source_kind: Literal["text"] = Field(
        default="text", description="Always text: this endpoint is for notes the model reads."
    )
    source_file: Optional[str] = None


class CaptureOut(BaseModel):
    raw_input_id: str
    extraction_id: Optional[str] = None
    error: Optional[str] = None


class ConfirmIn(BaseModel):
    extract: Optional[dict[str, Any]] = Field(
        default=None,
        description=(
            "The final extract to write, if it differs from the extraction's own stored "
            "reading -- e.g. after one or more /correct calls. Omit to accept the reading "
            "as-is."
        ),
    )
    corrections: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="The corrections that produced `extract`, recorded alongside the "
        "extraction. Omit if none were applied.",
    )
    program_workout_id: Optional[str] = Field(
        default=None,
        description="The planned workout this session counts as, so the program moves on to "
        "the next one. Omit when it isn't part of a program.",
    )


class ConfirmOut(BaseModel):
    session_id: str


class CorrectIn(BaseModel):
    extract: Optional[dict[str, Any]] = Field(
        default=None,
        description=(
            "The extract to correct, if it differs from the extraction's own stored reading "
            "-- the `extract` field from a prior /correct call, when applying a second "
            "correction on top of the first. Omit on the first correction."
        ),
    )
    instruction: str = Field(min_length=1, description="What's wrong, in plain language.")


class CorrectOut(BaseModel):
    """Returned by both /correct and /edit, so a client handles either reply the same way."""

    extract: dict[str, Any] = Field(
        description="The corrected extract, in full -- round-trip this back as `extract` on "
        "the next /correct or /edit call, or as `extract` on /confirm once done."
    )
    card: dict[str, Any] = Field(description="The same state, rendered as a card for display.")
    correction: dict[str, Any] = Field(
        description="{at, source, edits} plus `instruction` when source is \"ai\", or `op` "
        "and `path` for an add/remove -- accumulate these into a list to pass as "
        "`corrections` on /confirm."
    )
    created_path: Optional[str] = Field(
        default=None,
        description="The new line's path after an add (/edit with `op`), so the client can open "
        "it for editing; null otherwise.",
    )


class EditIn(BaseModel):
    extract: Optional[dict[str, Any]] = Field(
        default=None,
        description=(
            "The extract to edit, if it differs from the extraction's own stored reading -- "
            "the `extract` from a prior /correct or /edit call. Omit on the first change."
        ),
    )
    edits: list[CardEdit] = Field(
        default_factory=list,
        description="Values changed on the card: each card element's own `path`, the card "
        "field name, and the new value. An empty string clears a value.",
    )
    op: Optional[CardOp] = Field(
        default=None,
        description="Add or remove one line instead: `add_set`, `add_warmup_set`, "
        "`add_exercise` or `remove`, on the `path` of the line it applies to.",
    )

    @model_validator(mode="after")
    def edits_or_op(self) -> EditIn:
        if bool(self.edits) == (self.op is not None):
            raise ValueError("send either `edits` or `op`, exactly one")
        return self


class KeyLiftsIn(BaseModel):
    """The lifts to show first in Progress, in order: up to 12, each once."""

    lifts: list[ExerciseRef] = Field(max_length=12)

    @field_validator("lifts")
    @classmethod
    def _once_each(cls, lifts: list[ExerciseRef]) -> list[ExerciseRef]:
        if len({(lift.library_exercise_id, lift.custom_exercise_id) for lift in lifts}) != len(lifts):
            raise ValueError("a lift is listed twice")
        return lifts


class FeedbackIn(BaseModel):
    """A message from Settings: what kind, and what it says (up to 2000 characters)."""

    kind: Literal["feature", "bug", "other"]
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, message: str) -> str:
        if not message.strip():
            raise ValueError("the message is empty")
        return message.strip()


class AiUsage(BaseModel):
    total_usd: float  # every AI call so far: reading notes and AI fixes


class LiftSummary(NamedExercise):
    """A lift: the exercise its sets count as. A custom exercise linked to a library exercise counts
    as that one."""

    metric: Literal["estimated_max", "bodyweight_reps"] = Field(
        description="What latest and best are: an estimated max in kg, or best reps for a lift done "
        "at bodyweight."
    )
    sessions: int
    latest: Optional[float]
    best: Optional[float]
    last_date: Optional[date]
    trend: Optional[Literal["up", "flat", "down"]]


class LiftsOut(BaseModel):
    key_lifts: list[LiftSummary]
    other_lifts: list[LiftSummary]


class LiftSet(BaseModel):
    number: int
    weight_kg: Optional[float]
    reps_full: Optional[int]
    left_reps_full: Optional[int]
    right_reps_full: Optional[int]
    rpe: Optional[float]


class LiftBestSet(BaseModel):
    number: int
    weight_kg: Optional[float]
    reps: Optional[int]
    rpe: Optional[float]


class LiftPoint(BaseModel):
    session_id: str
    date: date
    value: Optional[float] = Field(
        description="Best estimated max (kg), or best reps at bodyweight; null for a bodyweight "
        "lift's session with only weighted sets"
    )
    method: Optional[Literal["rpe"]]
    heaviest_kg: Optional[float]
    goal_weight_kg: Optional[float]
    records: list[str]
    best_set: LiftBestSet
    sets: list[LiftSet]


class LiftDetail(LiftSummary):
    points: list[LiftPoint]


class PlanTargets(BaseModel):
    """How many sets and the target reps of one exercise in a workout's plan. No weights."""

    warmup_sets: int = Field(default=0, ge=0, le=20)
    working_sets: int = Field(default=1, ge=0, le=20)
    target_reps: Optional[int] = Field(default=None, gt=0, le=100)
    amrap: bool = Field(default=False, description="As many reps as you can.")


class PlanExercise(PlanTargets, ExerciseRef):
    """One exercise in a workout's plan, as the app sends it."""

    alternatives: list[ExerciseRef] = Field(
        default_factory=list,
        description="Other exercises that can take this one's place. A workout starts with the "
        "first; the session can switch to an alternative.",
    )

    @model_validator(mode="after")
    def drop_repeated_alternatives(self) -> PlanExercise:
        # Repeated, or the same as the exercise itself: dropped.
        seen = {(self.library_exercise_id, self.custom_exercise_id)}
        kept = []
        for alt in self.alternatives:
            key = (alt.library_exercise_id, alt.custom_exercise_id)
            if key not in seen:
                seen.add(key)
                kept.append(alt)
        self.alternatives = kept
        return self


class PlanExerciseOut(PlanTargets, NamedExercise):
    """One exercise in a workout's plan, with its name and its alternatives' names."""

    alternatives: list[NamedExercise] = []


class Movement(BaseModel):
    """A warm-up or cool-down movement: reps, a duration, or neither ("easy walk")."""

    name: str = Field(min_length=1)
    reps: Optional[int] = Field(default=None, ge=0, le=100000)  # metres too
    duration_seconds: Optional[int] = Field(default=None, ge=0, le=86400)

    @model_validator(mode="after")
    def strip_name(self) -> Movement:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("name can't be blank")
        return self


class WorkoutOut(BaseModel):
    id: str
    position: int
    name: Optional[str]
    last_done: Optional[date]
    exercises: list[PlanExerciseOut]
    warmup: list[Movement] = []
    cooldown: list[Movement] = []


class TemplateWorkout(BaseModel):
    name: str
    exercises: list[PlanExerciseOut]


class ProgramTemplate(BaseModel):
    """A ready-made program to copy into your own programs."""

    id: str
    name: str
    days: str = Field(description='How often it is run, e.g. "3 days a week".')
    workouts: list[TemplateWorkout]


class WorkoutMovementsIn(BaseModel):
    warmup: list[Movement] = []
    cooldown: list[Movement] = []


class DeloadStatus(BaseModel):
    days_since: int = Field(description="Days of training counted toward the next deload.")
    due: bool = Field(description="days_since has reached the program's deload_after_days.")
    in_progress: int = Field(description="How many of the latest sessions in a row were deloads.")


class ProgramOut(BaseModel):
    id: str
    name: str
    deload_after_days: int
    following: bool
    following_since: Optional[date]
    workouts: list[WorkoutOut]
    next_workout_id: Optional[str] = Field(
        description="The workout after the one in the program's latest session; workout 1 when "
        "there is none or after the last. Null when the program has no workouts."
    )
    deload: DeloadStatus


class ProgramIn(BaseModel):
    name: str = Field(min_length=1)


class ProgramPatch(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1)
    deload_after_days: Optional[int] = Field(default=None, gt=0, le=365)


class WorkoutIn(BaseModel):
    name: Optional[str] = None


class WorkoutOrderIn(BaseModel):
    workout_ids: list[str] = Field(description="Every workout of the program, once each, in the new order.")


class WorkoutExercisesIn(BaseModel):
    exercises: list[PlanExercise]


# Far above anything real, and low enough that the database can always store it.
MOST = 100_000


class ManualWarmupSet(BaseModel):
    weight_kg: float = Field(ge=0, le=MOST)
    reps: Optional[int] = Field(default=None, ge=0, le=MOST)
    notes: Optional[str] = None


class ManualSet(BaseModel):
    weight_kg: Optional[float] = Field(default=None, ge=0, le=MOST)
    reps: Optional[int] = Field(default=None, ge=0, le=MOST)
    rpe: Optional[float] = None
    notes: Optional[str] = None


class ManualExercise(ExerciseRef):
    notes: Optional[str] = None
    warmup_sets: list[ManualWarmupSet] = []
    sets: list[ManualSet] = []

    @model_validator(mode="after")
    def has_a_set(self) -> ManualExercise:
        if not self.warmup_sets and not self.sets:
            raise ValueError("each exercise needs at least one set")
        return self


class ManualMovement(Movement):
    notes: Optional[str] = None


class ManualSessionIn(BaseModel):
    """A session entered set by set in the app. Only the sets the person ticked are sent."""

    client_id: str = Field(
        pattern=r"^[0-9a-f]{32}$",
        description="Made by the phone when the session starts. Sending the same session again "
        "returns the one already saved.",
    )
    date: date
    focus: Optional[str] = Field(default=None, description="What History shows as its title, e.g. \"1 · Bench\".")
    duration_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    program_workout_id: Optional[str] = None
    is_deload: bool = False
    notes: Optional[str] = None
    started_at: Optional[datetime] = Field(default=None, description="When the session started, from the phone.")
    ended_at: Optional[datetime] = Field(default=None, description="When Finish was tapped.")
    warmup: list[ManualMovement] = []
    cooldown: list[ManualMovement] = []
    exercises: list[ManualExercise] = Field(min_length=1)

    @model_validator(mode="before")
    @classmethod
    def drop_nul_characters(cls, value):
        """A pasted note can carry one; the database can't store it."""
        return _without_nul(value)


def _without_nul(value):
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, list):
        return [_without_nul(v) for v in value]
    if isinstance(value, dict):
        return {k: _without_nul(v) for k, v in value.items()}
    return value


class SessionSaved(BaseModel):
    session_id: str
    created: bool = Field(description="False when this session had already been saved.")


class LastSet(BaseModel):
    weight_kg: Optional[float]
    reps: Optional[int]
    rpe: Optional[float] = None
    notes: Optional[str]


class LastExercise(BaseModel):
    """The most recent session that had this exercise, whatever program it was in, under the
    exercise it was asked for."""

    library_exercise_id: Optional[str]
    custom_exercise_id: Optional[str]
    name: str
    date: date
    session_id: str
    notes: Optional[str]
    warmup_sets: list[LastSet]
    sets: list[LastSet]


class ExerciseFields(BaseModel):
    """What an exercise records, in the library or someone's own (exercise-library-plan.md,
    section 1). The database refuses a value that isn't on the approved lists."""

    measures: list[str] = ["weight", "reps"]
    compound: Optional[bool] = None
    primary_muscles: list[str] = []
    secondary_muscles: list[str] = []
    joint_actions: list[str] = []
    movement_patterns: list[str] = []


class LibraryExercise(ExerciseFields):
    id: str
    name: str
    other_names: list[str]
    equipment: str


class MyExercise(ExerciseFields):
    """One of the person's custom exercises; linked when `linked_library_exercise_id` names a
    library exercise, which it then counts as."""

    id: str
    name: str
    linked_library_exercise_id: Optional[str]
    equipment: Optional[str]
    equipment_other: Optional[str]


class ExercisesOut(BaseModel):
    library: list[LibraryExercise]
    mine: list[MyExercise]


class MyExerciseIn(ExerciseFields):
    """Adds or changes one of the person's custom exercises. `linked_library_exercise_id` links it
    to a library exercise; without a link it needs a primary muscle."""

    name: str = Field(min_length=1, max_length=80)
    linked_library_exercise_id: Optional[str] = None
    equipment: Optional[str] = None
    equipment_other: Optional[str] = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def _check(self) -> MyExerciseIn:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("an exercise needs a name")
        if self.linked_library_exercise_id is None and not self.primary_muscles:
            raise ValueError("choose a primary muscle")
        if self.equipment != "other":
            self.equipment_other = None
        return self


class PublicLift(BaseModel):
    """One lift's best on the public dashboard. Extra fields are refused, so nothing else can be
    sent by mistake; the same goes for the two models below."""

    model_config = ConfigDict(extra="forbid")

    name: str
    best: float = Field(gt=0, description="The heaviest working set in kg, or the most reps for a lift done at bodyweight.")
    unit: Literal["kg", "reps"]
    reps: Optional[int] = Field(description="Reps done at the best weight; null when best is reps.")
    date: date
    first: Optional[float] = Field(description="The best on the first day it was logged; null until that is beaten.")
    added: bool = Field(description="The weight was added on top of bodyweight.")


class PublicSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    focus: str


class PublicDashboard(BaseModel):
    """Everything the public dashboard shows. Anyone can read it."""

    model_config = ConfigDict(extra="forbid")

    lifts: list[PublicLift]
    workouts: list[PublicSession]
