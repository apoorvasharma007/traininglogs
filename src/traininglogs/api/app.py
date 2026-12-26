import logging
import os
import re
import threading
import time
import sys
from contextlib import asynccontextmanager
from datetime import date
from importlib.metadata import version
from pathlib import Path
from typing import Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import psycopg2
from psycopg2.pool import ThreadedConnectionPool

from traininglogs.api.auth import bearer, user_for, verify
from traininglogs.db.fetch import get_session, get_sessions
from traininglogs.db.insert import UnknownExercise
from traininglogs.api.schemas import (
    AiUsage,
    CaptureIn,
    CaptureOut,
    ConfirmIn,
    ConfirmOut,
    CorrectIn,
    CorrectOut,
    EditIn,
    ExercisesOut,
    LastExercise,
    LiftDetail,
    FeedbackIn,
    KeyLiftsIn,
    LiftsOut,
    ManualSessionIn,
    MyExercise,
    MyExerciseIn,
    ProgramIn,
    ProgramOut,
    ProgramPatch,
    ProgramTemplate,
    PublicDashboard,
    SessionDetail,
    SessionSaved,
    SessionSummary,
    WorkoutExercisesIn,
    WorkoutIn,
    WorkoutMovementsIn,
    WorkoutOrderIn,
)

load_dotenv()

ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "").split(",")

# FastAPI runs each plain `def` endpoint on a thread of its own, so the pool is shared between
# threads. A request waits up to POOL_WAIT_SECONDS for a free connection rather than failing.
MAX_CONNECTIONS = 10
POOL_WAIT_SECONDS = 10.0
_pool: ThreadedConnectionPool | None = None
_pool_lock = threading.Lock()
_free_connections = threading.BoundedSemaphore(MAX_CONNECTIONS)


def _get_pool() -> ThreadedConnectionPool:
    global _pool
    with _pool_lock:
        if _pool is None:
            db_url = os.environ["DATABASE_URL"]
            # Keepalives stop an idle connection from being dropped along the way; the name lets
            # the tests find this pool's connections in pg_stat_activity.
            _pool = ThreadedConnectionPool(
                minconn=1, maxconn=MAX_CONNECTIONS, dsn=db_url, application_name="traininglogs-api",
                keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3,
            )
    return _pool


# A connection idle longer than this is checked before use; Supabase closes idle ones.
IDLE_CHECK_SECONDS = 60.0
_last_used: dict[int, float] = {}


def _live_connection(pool: ThreadedConnectionPool):
    """A connection from the pool that the server hasn't closed. Reusing a closed one made every
    request fail until a restart. One that sat idle gets a `SELECT 1` first; a failure replaces
    it. Connections in steady use skip the check."""
    for _ in range(pool.maxconn + 1):
        conn = pool.getconn()
        idle = time.monotonic() - _last_used.get(id(conn), 0.0)
        try:
            if not conn.closed:
                if idle > IDLE_CHECK_SECONDS:
                    with conn.cursor() as cur:
                        cur.execute("SELECT 1")
                    conn.rollback()
                return conn
        except psycopg2.Error:
            pass
        _last_used.pop(id(conn), None)
        pool.putconn(conn, close=True)
    raise HTTPException(status_code=503, detail="Couldn't reach your data. Try again in a minute.")


def _db():
    if not _free_connections.acquire(timeout=POOL_WAIT_SECONDS):
        raise HTTPException(status_code=503, detail="The server is busy. Try again in a minute.")
    try:
        pool = _get_pool()
        conn = _live_connection(pool)
        try:
            yield conn
        finally:
            # A connection pool reuses the same physical connection across unrelated requests.
            # Without this, a request that opens a transaction and never explicitly commits or
            # rolls back (every GET endpoint; the early "already exists" return in
            # insert_session()) hands the connection back to the pool mid-transaction. The next
            # request to get that connection then runs inside that leftover transaction and sees
            # its uncommitted writes as if they were its own -- invisible to every other
            # connection, including a test's own, but very visible to itself. Rollback is a safe
            # no-op when everything was already committed.
            if conn.closed:
                # Lost mid-request: don't hand a dead connection to the next one.
                pool.putconn(conn, close=True)
            else:
                try:
                    conn.rollback()
                    _last_used[id(conn)] = time.monotonic()
                    pool.putconn(conn)
                except psycopg2.Error:
                    pool.putconn(conn, close=True)
    finally:
        _free_connections.release()


def _user(conn=Depends(_db), token: str = Depends(bearer)) -> str:
    """The signed-in person's users.id, from the pass on the request (api/auth.py). Every
    endpoint but the app's own files needs it; nothing the phone sends can name another user."""
    return user_for(conn, verify(token))


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    missing = [name for name in ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY") if not os.environ.get(name)]
    if missing:
        print(
            f"ERROR: {' and '.join(missing)} not set: sign-in goes through that Supabase project. "
            "Set them in .env before starting the server.",
            file=sys.stderr,
        )
        sys.exit(1)
    global _pool
    _get_pool()
    yield
    if _pool:
        _pool.closeall()
        # Forget it, so a later startup in the same process (a second TestClient) builds a new
        # pool instead of handing out connections from this closed one.
        _pool = None


app = FastAPI(title="traininglogs", lifespan=lifespan)

# Compress responses over 1 KB when the browser accepts it: the app's JS goes from ~250 KB to ~70 KB.
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != [""] else [],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, error: RequestValidationError):
    """FastAPI's usual answer, after logging which fields were wrong (never their values), so a
    workout a phone can't send can be traced and fixed."""
    fields = ", ".join(f"{'.'.join(str(p) for p in e['loc'][1:])} {e['type']}" for e in error.errors())
    client_id = error.body.get("client_id") if isinstance(error.body, dict) else None
    # Logged only when it's the id the app makes: anything else could be someone's own text.
    if not (isinstance(client_id, str) and re.fullmatch(r"[0-9a-f]{32}", client_id)):
        client_id = None
    logger.warning("refused %s %s client_id=%r: %s", request.method, request.url.path, client_id, fields)
    return await request_validation_exception_handler(request, error)


@app.exception_handler(UnknownExercise)
def unknown_exercise(request, error: UnknownExercise):
    """Any save that names an exercise by an id that isn't the library's or the person's."""
    logger.warning("refused %s %s: %s", request.method, request.url.path, error)
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.get("/config")
def public_config():
    """What the app needs before anyone signs in: this environment's Supabase project, its
    publishable key and the app version. All public by design (the key can do only what row-level
    security allows, which is nothing); one build of the app then works in every environment."""
    return {
        "supabase_url": os.environ["SUPABASE_URL"],
        "supabase_publishable_key": os.environ["SUPABASE_PUBLISHABLE_KEY"],
        "version": version("traininglogs"),
    }


# The public dashboard is worked out at most this often, however many people open it, since every
# request for it reads all of one person's sets.
PUBLIC_DASHBOARD_SECONDS = 300
_public_dashboard: tuple[str, float, PublicDashboard] | None = None  # owner, when, answer


def _public_owner() -> str:
    """The one person whose dashboard is public, from the server's own settings. Nothing in a
    request can name them or anyone else. Without the setting there is no public dashboard."""
    owner = os.environ.get("PUBLIC_DASHBOARD_USER_ID", "")
    if not _is_id(owner):
        raise HTTPException(status_code=404, detail="Not found")
    return owner


@app.get("/public/dashboard", response_model=PublicDashboard)
def get_public_dashboard(response: Response, owner: str = Depends(_public_owner), conn=Depends(_db)):
    """The best lifts and the session dates on Apoorva's website, for anyone, without signing in.
    Any page may read it: it's public, and the answer is the same for everyone."""
    global _public_dashboard
    from traininglogs.analytics.public_dashboard import public_dashboard
    from traininglogs.db.fetch import get_working_set_rows

    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Cache-Control"] = f"public, max-age={PUBLIC_DASHBOARD_SECONDS}"
    now = time.monotonic()
    kept = _public_dashboard
    if kept is None or kept[0] != owner or now - kept[1] > PUBLIC_DASHBOARD_SECONDS:
        answer = public_dashboard(get_working_set_rows(conn, owner), get_sessions(conn, owner))
        kept = _public_dashboard = (owner, now, PublicDashboard.model_validate(answer))
    return kept[2]


@app.get("/sessions", response_model=list[SessionSummary])
def list_sessions(
    phase: int | None = Query(None),
    week: int | None = Query(None),
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    limit: int | None = Query(None, ge=1, le=500),
    conn=Depends(_db),
    user: str = Depends(_user),
):
    return get_sessions(conn, user, phase=phase, week=week, from_date=from_date, to_date=to_date, limit=limit)


NO_WORKOUT = "That workout doesn't exist or was removed."


def _check_workout(conn, user: str, workout_id: str | None, removed: bool = False) -> None:
    """422 when a request names a workout the person doesn't have."""
    from traininglogs.db.programs import workout_program_id

    if workout_id is not None and (not _is_id(workout_id) or workout_program_id(conn, user, workout_id, removed) is None):
        logger.warning("refused a save: no workout %r", workout_id)
        raise HTTPException(status_code=422, detail=NO_WORKOUT)


@app.post("/sessions", response_model=SessionSaved, status_code=201)
def save_session(body: ManualSessionIn, response: Response, conn=Depends(_db), user: str = Depends(_user)):
    """Saves a session logged in the app, with no AI. Sending the same `client_id` again returns the
    session already saved, with 200 instead of 201."""
    from traininglogs.ingest.confirm import AlreadySaved
    from traininglogs.ingest.manual import save_manual_session

    # A session already logged is kept even if its workout was removed meanwhile.
    _check_workout(conn, user, body.program_workout_id, removed=True)
    try:
        session_id, created = save_manual_session(conn, user, body.model_dump(mode="json"))
    except AlreadySaved:
        raise HTTPException(status_code=409, detail="This session is already saved. Find it in History.")
    if not created:
        response.status_code = 200
    return SessionSaved(session_id=session_id, created=created)


@app.get("/exercises/last", response_model=list[LastExercise])
def last_exercises(
    library_exercise_id: list[UUID] = Query(default=[]),
    custom_exercise_id: list[UUID] = Query(default=[]),
    conn=Depends(_db),
    user: str = Depends(_user),
):
    """Last time for each exercise asked for: the latest session that had it, from any program."""
    from traininglogs.db.fetch import get_last_exercises

    refs = [{"library_exercise_id": str(i)} for i in library_exercise_id]
    refs += [{"custom_exercise_id": str(i)} for i in custom_exercise_id]
    return get_last_exercises(conn, user, refs)


NO_LIBRARY_EXERCISE = "No library exercise with that id."


@app.get("/exercises", response_model=ExercisesOut)
def exercises(conn=Depends(_db), user: str = Depends(_user)):
    """The exercise library and the person's own exercises, for the phone to keep and search."""
    from traininglogs.db.fetch import get_exercises

    return get_exercises(conn, user)


@app.post("/exercises", response_model=MyExercise, status_code=201)
def my_exercise_add(body: MyExerciseIn, conn=Depends(_db), user: str = Depends(_user)):
    """Adds one of the person's own exercises."""
    return _save_my_exercise(conn, user, body)


@app.put("/exercises/{custom_exercise_id}", response_model=MyExercise)
def my_exercise_change(custom_exercise_id: str, body: MyExerciseIn, conn=Depends(_db), user: str = Depends(_user)):
    """Changes one of the person's own exercises: its name, what it records, or its link."""
    saved = _save_my_exercise(conn, user, body, custom_exercise_id) if _is_id(custom_exercise_id) else None
    if saved is None:
        raise HTTPException(status_code=404, detail="No exercise with that id.")
    return saved


def _save_my_exercise(conn, user: str, body: MyExerciseIn, custom_exercise_id: str | None = None) -> dict | None:
    from traininglogs.db.insert import NameTaken, save_my_exercise

    if body.linked_library_exercise_id is not None and not _is_id(body.linked_library_exercise_id):
        raise HTTPException(status_code=422, detail=NO_LIBRARY_EXERCISE)
    try:
        return save_my_exercise(conn, user, body.model_dump(), custom_exercise_id)
    except NameTaken as e:
        raise HTTPException(status_code=409, detail=str(e))
    except psycopg2.errors.CheckViolation:
        raise HTTPException(status_code=422, detail="Choose each value from its list.")
    except psycopg2.errors.ForeignKeyViolation:
        raise HTTPException(status_code=422, detail=NO_LIBRARY_EXERCISE)


@app.get("/sessions/{session_id}", response_model=SessionDetail)
def session_detail(session_id: str, conn=Depends(_db), user: str = Depends(_user)):
    session = get_session(conn, user, session_id) if _is_id(session_id) else None
    if session is None:
        raise HTTPException(status_code=404, detail="Couldn't find this session.")
    return session


def _is_id(value: str) -> bool:
    """Whether a path's id could be one of ours, so a malformed one is a plain 404, not a database
    error."""
    import uuid

    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


@app.get("/progress/lifts", response_model=LiftsOut)
def progress_lifts(conn=Depends(_db), user: str = Depends(_user)):
    """Key lifts, then other lifts trained in 3 or more sessions: each with its latest and best
    estimated max (or best reps at bodyweight), and the trend over the last 4 weeks."""
    from traininglogs.analytics.progress import lift_summaries
    from traininglogs.db.fetch import get_key_lifts, get_working_set_rows
    from traininglogs.db.programs import utc_today

    return lift_summaries(get_working_set_rows(conn, user), utc_today(), get_key_lifts(conn, user))


@app.put("/me/key-lifts", response_model=LiftsOut)
def put_key_lifts(body: KeyLiftsIn, conn=Depends(_db), user: str = Depends(_user)):
    """Saves which lifts Progress shows first, in this order, and returns Progress's lifts."""
    from traininglogs.analytics.progress import lift_summaries
    from traininglogs.db.fetch import get_key_lifts, get_working_set_rows
    from traininglogs.db.insert import set_key_lifts
    from traininglogs.db.programs import utc_today

    set_key_lifts(conn, user, [lift.model_dump(mode="json") for lift in body.lifts])
    return lift_summaries(get_working_set_rows(conn, user), utc_today(), get_key_lifts(conn, user))


@app.get("/progress/lift", response_model=LiftDetail)
def progress_lift(
    library_exercise_id: UUID | None = None,
    custom_exercise_id: UUID | None = None,
    conn=Depends(_db),
    user: str = Depends(_user),
):
    """One lift's sessions, oldest first: the value, the set behind it, records and goal. The lift
    is the exercise a LiftSummary names."""
    from traininglogs.analytics.progress import lift_detail
    from traininglogs.db.fetch import get_key_lifts, get_working_set_rows
    from traininglogs.db.programs import utc_today

    ref = (_text(library_exercise_id), _text(custom_exercise_id))
    detail = None
    if (ref[0] is None) != (ref[1] is None):
        detail = lift_detail(get_working_set_rows(conn, user), ref, utc_today(), get_key_lifts(conn, user))
    if detail is None:
        raise HTTPException(status_code=404, detail="No lift for that exercise")
    return detail


def _text(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


@app.post("/feedback", status_code=201)
def post_feedback(body: FeedbackIn, background: BackgroundTasks, conn=Depends(_db), user: str = Depends(_user)):
    """Saves a feature request, a bug report or any other message, with the release it came from,
    then posts it to Apoorva's Discord once the reply has gone back."""
    from traininglogs.alerts import feedback_alert
    from traininglogs.db.fetch import get_email
    from traininglogs.db.insert import insert_feedback

    app_version = version("traininglogs")
    feedback_id = insert_feedback(conn, user, body.kind, body.message, app_version)
    background.add_task(feedback_alert, body.kind, body.message, get_email(conn, user), app_version)
    return {"id": feedback_id}


@app.get("/me/export")
def export_data(format: Literal["csv", "json"] = "csv", conn=Depends(_db), user: str = Depends(_user)):
    """Everything the person has logged: a CSV with one line per set, or JSON with sessions,
    exercises, sets and programs. Sent as a file to save."""
    from datetime import datetime, timezone

    from traininglogs.db.fetch import get_export_rows
    from traininglogs.db.programs import list_programs
    from traininglogs.export.export import to_csv, to_json

    rows = get_export_rows(conn, user)
    stamp = datetime.now(timezone.utc)
    name = f"traininglogs-{stamp:%Y-%m-%d}"
    if format == "csv":
        return Response(to_csv(rows), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})
    body = to_json(rows, list_programs(conn, user), version("traininglogs"), stamp.isoformat(timespec="seconds"))
    return JSONResponse(body, headers={"Content-Disposition": f'attachment; filename="{name}.json"'})


@app.get("/me/ai-usage", response_model=AiUsage)
def ai_usage(conn=Depends(_db), user: str = Depends(_user)):
    """What the person's AI calls have cost so far, for Settings."""
    from traininglogs.db.fetch import get_ai_total_usd

    return AiUsage(total_usd=get_ai_total_usd(conn, user))


@app.post("/inputs", response_model=CaptureOut)
def create_input(body: CaptureIn, response: Response, conn=Depends(_db), user: str = Depends(_user)):
    """Store the note, then have the AI read it into a confirmation card.

    The note is saved before the AI is asked, so a failed reading still leaves `raw_input_id` in
    the answer: nothing is lost, and reading it again uses the same note.
    """
    from traininglogs.agent.providers import AnthropicProvider
    from traininglogs.db.insert import insert_input
    from traininglogs.ingest.extract import extract

    input_id = insert_input(conn, user, body.content, kind=body.source_kind, source=body.source_file)
    try:
        provider = AnthropicProvider()
        card_id = extract(conn, user, input_id, body.date, provider=provider, model=provider.model)
    except Exception as exc:
        print(f"Reading note {input_id} failed: {exc}", flush=True)
        response.status_code = 502
        return CaptureOut(
            raw_input_id=input_id,
            error="Couldn't read your note. It's saved, so nothing is lost. Try again in a minute.",
        )
    response.status_code = 201
    return CaptureOut(raw_input_id=input_id, extraction_id=card_id)


NO_NOTE = "Couldn't find this note."


def _card_or_404(conn, user: str, card_id: str) -> dict:
    from traininglogs.db.fetch import get_card

    card = get_card(conn, user, card_id) if _is_id(card_id) else None
    if card is None:
        raise HTTPException(status_code=404, detail=NO_NOTE)
    return card


@app.get("/extractions/{extraction_id}")
def get_extraction_card(extraction_id: str, conn=Depends(_db), user: str = Depends(_user)):
    """The confirmation card for a note, as JSON."""
    from fastapi.encoders import jsonable_encoder

    from traininglogs.agent.schemas import TrainingLogLLMExtract
    from traininglogs.agent.validation_card_builder import ValidationCardBuilder

    card = _card_or_404(conn, user, extraction_id)
    return jsonable_encoder(ValidationCardBuilder().build(TrainingLogLLMExtract.model_validate(card["extract"])))


def _extract_to_work_on(sent: dict | None, card: dict):
    """The extract an endpoint works on: the one the phone sent back, else the card's own. A sent
    one that isn't a valid reading is the caller's mistake, so it is refused with 422."""
    from pydantic import ValidationError

    from traininglogs.agent.schemas import TrainingLogLLMExtract

    if sent is None:
        return TrainingLogLLMExtract.model_validate(card["extract"])
    try:
        return TrainingLogLLMExtract.model_validate(sent)
    except ValidationError:
        raise HTTPException(status_code=422, detail="The extract sent isn't a valid reading of a session.")


@app.post("/extractions/{extraction_id}/confirm", response_model=ConfirmOut)
def confirm_extraction_endpoint(
    extraction_id: str,
    response: Response,
    body: ConfirmIn = ConfirmIn(),
    conn=Depends(_db),
    user: str = Depends(_user),
):
    """Save the card as a session. `body.extract` carries the result of any fixes; omitted, the
    card's own reading is saved as it is."""
    from traininglogs.ingest.confirm import AlreadySaved, confirm

    card = _card_or_404(conn, user, extraction_id)
    _check_workout(conn, user, body.program_workout_id)
    final_extract = _extract_to_work_on(body.extract, card)
    try:
        session_id = confirm(
            conn, user, extraction_id, final_extract, corrections=body.corrections,
            program_workout_id=body.program_workout_id,
        )
    except AlreadySaved as saved:
        # The app links to the saved session.
        return JSONResponse(status_code=409, content={"detail": "This note is already saved.", "session_id": saved.session_id})
    response.status_code = 201
    return ConfirmOut(session_id=session_id)


@app.post("/extractions/{extraction_id}/correct", response_model=CorrectOut)
def correct_extraction(extraction_id: str, body: CorrectIn, conn=Depends(_db), user: str = Depends(_user)):
    """Apply one typed fix with the AI and hand back the result, keeping nothing on the server:
    `body.extract` (the previous answer's `extract`) carries the state between fixes; the card's own
    reading is the starting point on the first."""
    from datetime import datetime, timezone

    from fastapi.encoders import jsonable_encoder

    from traininglogs.agent.llm_extract_validator import CorrectionRejected, LLMExtractValidator
    from traininglogs.agent.patch import PatchError
    from traininglogs.agent.providers import AnthropicProvider
    from traininglogs.agent.schemas import LLMParserError
    from traininglogs.agent.validation_card_builder import ValidationCardBuilder
    from traininglogs.db.insert import insert_ai_calls

    card = _card_or_404(conn, user, extraction_id)
    current = _extract_to_work_on(body.extract, card)
    provider = AnthropicProvider()
    try:
        updated, edits = LLMExtractValidator(provider).apply_correction(current, body.instruction)
    except PatchError as exc:
        print(f"Correction couldn't be applied for {extraction_id}: {exc}", flush=True)
        raise HTTPException(status_code=400, detail="That fix couldn't be applied. Try saying it another way.")
    except CorrectionRejected as exc:
        # The full technical reason goes to the server log; the person gets the plain one.
        print(f"Correction rejected for {extraction_id}: {exc}", flush=True)
        raise HTTPException(status_code=422, detail=exc.plain)
    except LLMParserError as exc:
        print(f"Correction failed for {extraction_id}: {exc}", flush=True)
        raise HTTPException(status_code=502, detail="The request failed. Try again in a minute.")
    finally:
        # Kept whether the fix worked or not: a failed fix still cost money.
        insert_ai_calls(conn, user, card["input_id"], provider.calls)

    return CorrectOut(
        extract=updated.model_dump(mode="json"),
        card=jsonable_encoder(ValidationCardBuilder().build(updated)),
        correction={
            "at": datetime.now(timezone.utc).isoformat(),
            "source": "ai",
            "instruction": body.instruction,
            "edits": [e.model_dump(mode="json") for e in edits],
        },
    )


@app.post("/extractions/{extraction_id}/edit", response_model=CorrectOut)
def edit_extraction(extraction_id: str, body: EditIn, conn=Depends(_db), user: str = Depends(_user)):
    """Apply values changed directly on the card, or add or remove one line, with no AI. Kept
    nothing on the server, like /correct, and answered in the same shape."""
    from datetime import datetime, timezone

    from fastapi.encoders import jsonable_encoder

    from traininglogs.agent.card_edits import CardEditError, apply_card_edits, apply_card_op
    from traininglogs.agent.validation_card_builder import ValidationCardBuilder

    card = _card_or_404(conn, user, extraction_id)
    current = _extract_to_work_on(body.extract, card)
    created_path = None
    try:
        if body.op is not None:
            updated, edits, created_path = apply_card_op(current, body.op)
        else:
            updated, edits = apply_card_edits(current, body.edits)
    except CardEditError as exc:
        print(f"Card edit rejected for {extraction_id}: {exc}", flush=True)
        raise HTTPException(status_code=400, detail=exc.plain)

    return CorrectOut(
        extract=updated.model_dump(mode="json"),
        card=jsonable_encoder(ValidationCardBuilder().build(updated)),
        correction={
            "at": datetime.now(timezone.utc).isoformat(),
            "source": "manual",
            **({"op": body.op.op, "path": body.op.path} if body.op is not None else {}),
            "edits": [e.model_dump(mode="json") for e in edits],
        },
        created_path=created_path,
    )


# ---- programs and workouts ----
# Every change to a program or one of its workouts returns the whole program, so the app replaces
# what it shows with one answer. Someone else's program or workout is "not found".

NO_PROGRAM = "Program not found"
NO_WORKOUT_HERE = "Workout not found"


def _program_or_404(conn, user: str, program_id: str) -> dict:
    from traininglogs.db.programs import get_program

    program = get_program(conn, user, program_id) if _is_id(program_id) else None
    if program is None:
        raise HTTPException(status_code=404, detail=NO_PROGRAM)
    return program


def _workout_program_or_404(conn, user: str, workout_id: str) -> str:
    from traininglogs.db.programs import workout_program_id

    program_id = workout_program_id(conn, user, workout_id) if _is_id(workout_id) else None
    if program_id is None:
        raise HTTPException(status_code=404, detail=NO_WORKOUT_HERE)
    return program_id


def _done(found: bool, missing: str = NO_PROGRAM) -> None:
    if not found:
        raise HTTPException(status_code=404, detail=missing)


@app.get("/programs", response_model=list[ProgramOut])
def programs_list(conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import list_programs

    return list_programs(conn, user)


@app.post("/programs", response_model=ProgramOut, status_code=201)
def programs_create(body: ProgramIn, conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import create_program

    return _program_or_404(conn, user, create_program(conn, user, body.name.strip()))


@app.get("/templates", response_model=list[ProgramTemplate])
def templates_list(conn=Depends(_db), user: str = Depends(_user)):
    """Ready-made programs to copy from."""
    from traininglogs.program_templates import templates

    return templates(conn)


@app.post("/templates/{template_id}/copy", response_model=ProgramOut, status_code=201)
def templates_copy(template_id: str, conn=Depends(_db), user: str = Depends(_user)):
    """Adds a copy of the template to the person's programs. Not followed; copying twice gives two."""
    from traininglogs.db.programs import create_program
    from traininglogs.program_templates import get_template

    template = get_template(conn, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Couldn't find this template.")
    workouts = [w.model_dump(mode="json") for w in template.workouts]
    return _program_or_404(conn, user, create_program(conn, user, template.name, workouts))


@app.get("/programs/{program_id}", response_model=ProgramOut)
def programs_get(program_id: str, conn=Depends(_db), user: str = Depends(_user)):
    return _program_or_404(conn, user, program_id)


@app.patch("/programs/{program_id}", response_model=ProgramOut)
def programs_update(program_id: str, body: ProgramPatch, conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import update_program

    name = body.name.strip() if body.name else None
    _done(_is_id(program_id) and update_program(conn, user, program_id, name=name, deload_after_days=body.deload_after_days))
    return _program_or_404(conn, user, program_id)


@app.post("/programs/{program_id}/follow", response_model=ProgramOut)
def programs_follow(program_id: str, conn=Depends(_db), user: str = Depends(_user)):
    """Follow this program; the person's other followed program stops being followed."""
    from traininglogs.db.programs import follow_program

    _done(_is_id(program_id) and follow_program(conn, user, program_id))
    return _program_or_404(conn, user, program_id)


@app.post("/programs/{program_id}/unfollow", response_model=ProgramOut)
def programs_unfollow(program_id: str, conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import unfollow_program

    _done(_is_id(program_id) and unfollow_program(conn, user, program_id))
    return _program_or_404(conn, user, program_id)


@app.delete("/programs/{program_id}", status_code=204)
def programs_archive(program_id: str, conn=Depends(_db), user: str = Depends(_user)):
    """Removes the program from the app. It is marked archived, not deleted."""
    from traininglogs.db.programs import archive_program

    _done(_is_id(program_id) and archive_program(conn, user, program_id))


@app.post("/programs/{program_id}/workouts", response_model=ProgramOut, status_code=201)
def workouts_add(program_id: str, body: WorkoutIn, conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import add_workout

    name = body.name.strip() if body.name and body.name.strip() else None
    _done(_is_id(program_id) and add_workout(conn, user, program_id, name) is not None)
    return _program_or_404(conn, user, program_id)


@app.put("/programs/{program_id}/workout-order", response_model=ProgramOut)
def workouts_reorder(program_id: str, body: WorkoutOrderIn, conn=Depends(_db), user: str = Depends(_user)):
    from traininglogs.db.programs import reorder_workouts

    _program_or_404(conn, user, program_id)
    if not all(_is_id(w) for w in body.workout_ids) or not reorder_workouts(conn, user, program_id, body.workout_ids):
        raise HTTPException(status_code=422, detail="List every workout of the program once each.")
    return _program_or_404(conn, user, program_id)


@app.patch("/workouts/{workout_id}", response_model=ProgramOut)
def workouts_rename(workout_id: str, body: WorkoutIn, conn=Depends(_db), user: str = Depends(_user)):
    """Renames a workout; an empty or null name clears it, so it shows as its number."""
    from traininglogs.db.programs import rename_workout

    program_id = _workout_program_or_404(conn, user, workout_id)
    rename_workout(conn, user, workout_id, body.name.strip() if body.name and body.name.strip() else None)
    return _program_or_404(conn, user, program_id)


@app.put("/workouts/{workout_id}/exercises", response_model=ProgramOut)
def workouts_set_exercises(workout_id: str, body: WorkoutExercisesIn, conn=Depends(_db), user: str = Depends(_user)):
    """Replaces the workout's plan with these exercises, in this order."""
    from traininglogs.db.programs import set_workout_exercises

    program_id = _workout_program_or_404(conn, user, workout_id)
    set_workout_exercises(conn, user, workout_id, [e.model_dump(mode="json") for e in body.exercises])
    return _program_or_404(conn, user, program_id)


@app.put("/workouts/{workout_id}/movements", response_model=ProgramOut)
def workouts_set_movements(workout_id: str, body: WorkoutMovementsIn, conn=Depends(_db), user: str = Depends(_user)):
    """Replaces the workout's warm-up and cool-down movements."""
    from traininglogs.db.programs import set_workout_movements

    program_id = _workout_program_or_404(conn, user, workout_id)
    set_workout_movements(
        conn, user, workout_id, [m.model_dump() for m in body.warmup], [m.model_dump() for m in body.cooldown]
    )
    return _program_or_404(conn, user, program_id)


@app.delete("/workouts/{workout_id}", response_model=ProgramOut)
def workouts_archive(workout_id: str, conn=Depends(_db), user: str = Depends(_user)):
    """Removes a workout from its program (marked archived); the rest are renumbered."""
    from traininglogs.db.programs import archive_workout

    program_id = _workout_program_or_404(conn, user, workout_id)
    archive_workout(conn, user, workout_id)
    return _program_or_404(conn, user, program_id)


class _AppFiles(StaticFiles):
    """The web UI. index.html is revalidated on every load: a browser serving a cached app.js
    after a deploy is how an old UI kept appearing locally (and cost two paid extractions).
    Files under assets/ have their content's hash in the name, so a new build gets new names and
    the browser can keep these until then without asking again."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if path.startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response


@app.get("/app", include_in_schema=False)
@app.get("/app/", include_in_schema=False)
def old_app_address():
    """The app lived at /app/ while it was being built; old bookmarks land on / instead."""
    from fastapi.responses import RedirectResponse

    return RedirectResponse("/", status_code=301)


# Serve the app (frontend/, built to frontend/dist) from the same origin as the API -- one deploy,
# no CORS. Mounted last so every API route above takes precedence. APP_DIR is set in the container
# image; locally `npm run build` in frontend/ makes frontend/dist.
_app_dir = Path(os.environ.get("APP_DIR", "frontend/dist"))
if _app_dir.is_dir():
    app.mount("/", _AppFiles(directory=_app_dir, html=True), name="app")
