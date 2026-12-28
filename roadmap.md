# traininglogs roadmap — from local script to hosted app

Supersedes `archived/plans/orchestration-refactor-plan.md`, `archived/plans/extraction-accuracy-plan.md`, and the Cloud
Deployment Wave in `archived/plans/pre-online-plan.md`. Those stay in the repo as the historical record of how
their decisions were reached; this file is the forward plan.

---

## Goal

> Finish a workout. Paste notes, photograph the notebook, or talk into the phone. Seconds later
> a card shows what the system understood, with anything uncertain flagged. Glance, fix a number
> if needed, tap confirm. It's in the log — queryable, on the dashboard, forever. The raw input
> is never thrown away.

Today the app is a local CLI that does git commits and rebuilds a static dashboard as part of
ingestion. The gap between those two sentences is this roadmap.

---

## Architecture decisions — locked, with evidence

Settled by the model evaluation on 2026-08-02 (`scripts/eval_arms.py`, artifacts in
`eval_runs/`). Do not relitigate these without new measurements.

| Decision | Evidence |
|---|---|
| **Model: Claude Haiku 4.5.** Not Groq. | Haiku 4/4 exact on set counts across the fixture set; `openai/gpt-oss-120b` 1/4, dropping 4 and 3 sets on two files with **zero** warnings raised. |
| **Pipeline is AI-native. No deterministic parser in the extraction path.** | `split-nopf` scored 571/578 (98.8%) on 6 real sessions; 5 of the 7 misses were the model being *more* correct than the answer key. True accuracy ≈ 99.7%. |
| **`parse_exercise_block` is deleted, not fixed.** | It fires on **0 of 10** exercises in real input. `_HEADERS = ("Warmup", "Sets", "Remarks")` requires exact-match headers; real logs use `### Working Sets`. It has never run in production. |
| **Keep the split-call architecture.** | Accuracy vs monolithic is a tie (339 vs 337 fields). But monolithic output is 3.6–4.1K tokens and hit the `max_tokens=4096` ceiling on 2 of 6 files, producing truncated JSON. Split keeps each call at 400–800 tokens — permanent headroom that grows with session size. |
| **Warmup-Notes prose is structured data.** | Users write warmups as prose under `### Warmup Notes` with `### Warmup` empty (`36 x feel`, `200 kgs power kicks`). The rules parser dropped all of it — the historical DB is missing this data. The model recovers it correctly. |

**Known open defect:** the model reads asymmetry commentary as unilateral rep counts.
`12.5 x 13 - right did partial range only` became `unilateral_rep_count={right:{full:13}}` with
`rep_count=None`. Schema-valid, plausible, wrong — and undetectable by token-presence checks,
because `13` is still in the output. Fixture: `Wrist Flexion DB Curl` in
`inputs/programs/bodybuilding_transformation_system/phase_2/week_12/upper_strength_foundation_block.md`.

---

## Conventions

**Read `extraction-design-principles.md` before changing a prompt or a schema.** It records what
production extraction teams and published research actually find works — including several
findings that contradicted our own assumptions. The short version: the schema is a bigger lever
than the prompt, flat beats nested, field names are search hints, and 2-4 real examples beat more.

**Spend as little on the API as possible.** The cache key is a hash of the whole request --
model + system prompt + tool schema + input text -- so:

| Change | Cost to verify |
|---|---|
| Python only (checks, parsing, glue) | **$0.00** — every call replays from `eval_runs/.cache/` |
| Prompt or schema | **~$0.45** for a 6-file run — every worker call is a fresh hash |

So: **batch prompt and schema changes, then measure once.** Measuring after each of B6/B7/B8
separately costs ~$1.35; doing all three then measuring costs ~$0.45, for the same information.
Always `--dry-run` first to see what is already cached, and always pass `--max-cost`.

Spend so far: **$1.21** across 158 paid calls (158 cached, none paid for twice).


**Name things in plain words.** No `provenance`, no `cardinality`, no `coverage`. A function name
should say what it checks in words you'd use out loud: `check_sources_are_real()`,
`check_sets_and_sources_match()`, `check_for_unread_lines()`. This applies to new code; existing
names are left alone unless they're actively confusing.

**Watch the size.** The codebase is large for what it does. Every addition should remove a
category of bug, not just add capability — parse-first removal was −740 lines, and patch-based
corrections (C6) will remove more than they add. If an item is pure growth, say so out loud
before building it.

## Settled during planning (2026-08-03)

| | Decision |
|---|---|
| Rules parser | **Kept** as a backup pipeline. Not deleted. |
| `output_training_logs_json/` | *Changed 2026-12-28: removed from the repo with the notes in `inputs/`; the sessions are in prod.* **Existing 242 files kept and never modified** — they are the eval answer key. Stop *writing* new ones once layer 3 is in Postgres (a third copy of data that lives in two places). |
| The unilateral defect | **Accepted.** `12.5 x 13 - right did partial range only` → `unilateral_rep_count={right:{full:13}}` is not generically detectable; the confirmation card is the guard. |
| `mono` at `max_tokens=8192` | **Re-run** (~$0.06) so the split-vs-mono verdict rests on an unconfounded result rather than an inference. |
| `max_tokens=4096` | **Make configurable** in `providers.py`. Fine for split calls, fatal for monolithic. |
| Eval-set expansion | **After deploy.** The 6 real files have free ground truth; the irregular `adhoc_*` cases need hand-labels. |
| Anthropic Citations | **Check before building B1** — may do source grounding natively, but may not compose with tool use. |
| `archived/plans/movement-skill-plan.md`, `archived/plans/refactor-data-model.md` | **Close** — both complete. |

## Working backwards from the goal

| | For the goal to be true… | Needs | Phase |
|---|---|---|---|
| A | extraction is accurate and AI-native | split pipeline, no hardcoded parser | ✅ done |
| B | a bad parse is a re-run, not a code fix | `raw_inputs` + `extractions` tables | 2 |
| C | input can come from a phone | identity decoupled from file paths | 2 |
| D | ingestion can run server-side | ingest core with no `input()`/`git`/dashboard | 3 |
| E | a client can drive it | write endpoints | 4 |
| F | usable from a phone | web confirm UI | 5 |
| G | not on my laptop | API deployed (Supabase already live) | 6 |

---

## Phase 0 — Land what's in flight

The chain `refactor/split-extraction → …-wire-orchestrator → …-token-cost →
fix/extraction-accuracy` is **linear**: the tip contains every commit from all three ancestors
(verified `git log fix/extraction-accuracy..<each>` = 0). One merge lands all of it, and that
automatically satisfies `archived/plans/extraction-accuracy-plan.md`'s constraint that token-cost reach `dev`
first.

- [x] Resolve the working tree — three atomic commits (`5c3a496` retry fix, `b669251` eval
      harness, `58b12e2` plan closures + roadmap). `spot_check_ai_parser.py` (dead import) and
      `validate_with_model.py` (Groq-specific, superseded) retired to scratchpad rather than
      deleted. `eval_out.txt` / `arms_out.txt` gitignored.
- [x] Full suite green — **483 passed, 0 failed, 0 skipped**, matching the pre-work baseline.
- [x] Merge `fix/extraction-accuracy` → `dev` (`9bde4f6`). Used `--no-ff` rather than squash:
      the chain was 29 commits of real staged work and a fast-forward would have hidden the
      phase boundary. Suite re-verified green on `dev` after the merge.
- [x] Delete the three ancestor branches — done with `git branch -d` (not `-D`), so git itself
      verified containment.
- [ ] Delete the remaining 12 stale branches — **deferred until `dev` reaches `main`**, when
      `-d` can clear the genuinely-merged ones without a judgement call. Branch counts are
      misleading for squash-merged branches (`feature/ai-parser-terminal-renderer` shows 1
      "unique" commit but `agent/renderer.py` is in the tree). Clutter is cheap; deleted work
      is not.
- [x] `archived/plans/orchestration-refactor-plan.md` and `archived/plans/extraction-accuracy-plan.md` closed with a recorded
      disposition for every open step.
- [ ] Mark `archived/plans/movement-skill-plan.md` and `archived/plans/refactor-data-model.md` complete (both appear done;
      confirm before closing).

## Phase 1 — Finalize the pipeline

Three of these are inherited open steps from the two closed plans — noted so their provenance
isn't lost.

- [x] **Delete parse-first** (`3afafb2`). Removed `parse_exercise_block` + `exercise_block.py`,
      `extract_exercise_labels`, `LABELS_SYSTEM_PROMPT`, `ExerciseLabelsExtract`,
      `_place_exercise_rpe`, `_build_parsed_exercise`, `use_parse_first` /
      `DISABLE_PARSE_FIRST_ENV_VAR`, and `eval_arms`' `split-pf` arm. −740 lines.
      Suite 467 green (was 483; the 16 removed covered deleted code).
      **Coverage tradeoff, recorded deliberately:** `TestAssembleReproducesOriginalFailures`
      proved two of the three original extraction failures were structurally impossible — a
      guarantee that held *because* the parser owned the numeric spine. With the model owning
      it, those tests would assert only that a scripted value came back unchanged, so they were
      deleted rather than rewritten into something weaker than they look. That coverage now
      lives in `scripts/eval_arms.py` (measured against real sessions) and in `audit()` — which
      makes the `audit()` rewrite below the item that restores the guard, not just a nice-to-have.
- [ ] **B1 — Source lines on the extraction.** `set_sources` / `warmup_sources` on
      `ExerciseExtract`: set number -> the verbatim line it was read from. Goes on the
      *extraction*, not on `WorkingSet` — `ExerciseExtract` inherits from the production
      `Exercise`, so a field there would mean a DB column, API change, and dashboard change.
      Same idea as the existing `ExercisePosition.anchor`, one level down.
- [ ] **B2 — `check_sources_are_real()`.** Every recorded source line must appear verbatim in
      the chunk. A line that doesn't resolve was invented. Zero false positives by construction.
- [ ] **B3 — `check_sets_and_sources_match()`.** Every set has a source; every source has a set.
      Catches phantom sets and dropped ones.
- [x] **B1–B3 done** (`ab2ed8d`, `9c8dbc4`). Measured on 6 real sessions, 102 sets:
      **0 false positives, 0 set/source mismatches, accuracy unchanged at 571/578 (98.8%)** --
      so adding the field did not degrade extraction. One correction along the way: exact string
      matching produced 4 false "may be invented" warnings, all from the model typing a plain
      character where the file had a typographic one (U+2019 curly apostrophe, U+00A0
      non-breaking space). `_comparable()` now compares content, not bytes. The claim that B2
      had "zero false positives by construction" was wrong -- real text has more variation than
      that.
      **Validated 2026-08-04 on live output, free:** run against `openai/gpt-oss-120b`, the
      checks fired 13 times on one real session -- Groq ignored the source-line instruction on
      2 of 3 exercises, producing sets with no sources at all. Haiku recorded a source for
      102/102 sets; Groq for 3/10. So the checks do fire on real model output, and they flag
      exactly what they should: an extraction that cannot show its work.
      **Still narrowly unproven:** the "source with no set" branch (a line read then dropped)
      has only ever fired in unit tests -- Haiku has not produced that shape. Not worth paying
      to manufacture; it will surface on its own or it won't matter. Groq's free-tier quota was
      exhausted after 5 calls, so a fuller Groq comparison is available later for $0 whenever
      the quota resets.
- [x] **B4 — REJECTED on measurement, 2026-08-04.** Counted what it would flag on one real
      session: 76 lines contain a number, only 36 are enumerated set entries. The other **40
      would all be false positives** — Date, Phase, Week, Duration, `## Exercise 1`,
      `**Name:** Incline DB Press 45 Degree`, `**Goal:**`, `**Rest:**`, warmup prose. Making it
      precise means teaching it that a set looks like `^\d+[.)]`, which is exactly the
      format-specific overfit this plan rules out — and that pattern dies on speech input.
      Not built. A set dropped together with its source line stays undetectable; that is an
      accepted limit, not an oversight.
- [x] **B5 — kg check removed, RPE check kept** (2026-08-04). Measured across all 122 input
      files: 1,009 of 1,036 kg-suffixed numbers are on `**Goal:**` lines, 27 are prose, and
      **none** are working-set weights (sets write `63 x 10`, no unit). It could only ever fire
      on goal weights, so all 9 of its warnings were noise and it could never catch a dropped
      weight. The RPE check stays — sets write `RPE 10` inline, and "RPE" is domain vocabulary
      that survives a change of input format.
      **Result: warnings across 6 real sessions went 13 -> 0**, accuracy unchanged at 571/578.

  Design principle for all of these: a check should encode a **property of the data**, not a
  **memory of a bug**. "Every number in the source should be accounted for" survives new input
  formats; "watch out for unilateral_rep_count on this shape of line" dies the moment the input
  changes. That rules out the unilateral rule proposed earlier — it is explicitly not being
  built. Warnings are *attention direction* for the confirmation card, not a safety net: a false
  warning costs two seconds of reading, a missed one costs wrong data.
### Reordered 2026-08-04 — schema before prompt

Research (`extraction-design-principles.md`) says we had the priority backwards: 55% of accuracy
improvements come from flattening schemas, and one field rename moved a benchmark from 4.5% to
95%. We were about to spend on prompt wording while the schema stayed 6 levels deep with two
competing fields for "reps". The prompt items below are still wanted; they now come *after* the
schema work, and against a much smaller schema.

**Test each change on Groq first — it is free.** If schema complexity is the real constraint, the
weaker model improves most, and we learn the direction for $0.00 before spending on Haiku.
See the open hypothesis at the end of `extraction-design-principles.md`.

- [ ] **S1 — Split the extraction schema from the database model.** `ExerciseExtract` currently
      inherits from `Exercise`, the production model behind the `exercises`/`working_sets` tables,
      so the model is asked to fill a shape designed for storage. Make it standalone, carrying
      only the fields the POC needs, and add a projection function to `Exercise`. **No DB, API or
      dashboard change** — the projection absorbs it. Needs a decision on the POC field set.
- [ ] **S2 — Flatten `reps` to one field.** `rep_count` (2 levels) and `unilateral_rep_count`
      (4 levels) are two competing fields for one concept; the model must infer which applies,
      which is the Wrist Flexion defect. Replace with a single string field the model copies from
      the text (`"8"`, `"8+1"`, `"L8/R7"`, `"12 catches"`), parsed deterministically in Python.
      Grounding already proves the copy is faithful.
- [ ] **S3 — Field names and descriptions.** Name fields the way the source names them; give every
      field an explicit scope description in the schema rather than a rule in the prompt.
      (Findings 1 and 4: 4.5%→95% on a rename; 34% of improvements from descriptions.)
- [ ] **S4 — Add 2-4 few-shot examples** drawn from real inputs covering the notation variety
      (barbell sets, timed holds, unilateral, "x feel" warmups). Currently there are **zero**.
      (Finding 6: up to +17%.)
- [ ] **Worker prompt hygiene** *(inherited: extraction-accuracy Step 3, re-targeted from
      `LABELS_SYSTEM_PROMPT` to `WORKER_SYSTEM_PROMPT`)*. Two rules: `set_notes` must never
      restate this exercise's own weight/reps/RPE — only something additional about that set
      (form, feel, a named correction); `warmup_notes` must never restate the warmup sets' own
      numbers — only commentary about the warmup as a whole. Prompt-only, no schema change.
- [ ] **Shell focus truncation fix** *(inherited: extraction-accuracy Step 4, approach rejected,
      bug preserved)*. `SHELL_SYSTEM_PROMPT`'s "use the short label, not a long description"
      over-applies — `Powerlifting and Mobility` came back as `Powerlifting?`. Fix the
      instruction. Do **not** add a deterministic metadata parser; that was the rejected
      approach, and the word-ordinal-phase and hrs+min-duration converters it needed are not
      being written.
- [ ] Encode the Warmup-Notes convention in `prompts.py`.
- [ ] **Prompt caching** *(inherited: orchestration Step 8.5 — was blocked on a dead API key,
      now live)*. Enable on `AnthropicProvider` with `cache_read_input_tokens` measured
      before/after. The splitter (~670 tok) and shell (~1,400 tok) prefixes are **below Haiku
      4.5's 4,096-token minimum** and will silently not cache — only the ~5,400-token worker
      prefix will. `scripts/measure_prefix_tokens.py` confirms this against the real endpoint.
- [ ] Promote `scripts/eval_arms.py` + the 6-file sample to a repeatable regression check.

## Phase 2 — Three layers

- [x] `raw_inputs` table: id, content, `source_kind` (`markdown`|`photo`|`speech`), captured_at,
      checksum. Immutable. **Done 2026-08-07.**
- [x] `extractions` table: id, `raw_input_id` FK, model, prompt_version, created_at, full
      extract as JSONB, `uncertain_fields`, `warnings`, status
      (`pending`|`confirmed`|`rejected`), confirmed_at. **Done 2026-08-07.**
- [x] `sessions.extraction_id` FK. **Done 2026-08-09** — nullable, so sessions predating the layers coexist with new ones.
- [ ] **DEFERRED 2026-08-09, by decision.** Re-key `session_id` off `raw_inputs.id`, not the
      file-path hash (`processor.compute_session_id`). Keep the date prefix for readability.
      Deferring is safe: `extraction_id` is nullable so old and new sessions coexist, the
      dashboard already tolerates a null `source_file`, and the only case that *needs* the
      re-key is input with no file path — photo and speech, not yet scheduled. Historical
      sessions keep their path-hash ids and null `extraction_id`/`source_file` until then.
      Backfilling is free when it happens: a raw input is just text, so rows can be built from
      the `.md` files with no API calls.
- [x] Stop dropping the confidence signal. **Done 2026-08-09** — `uncertain_fields` and
      `warnings` are stored on the `extractions` row, which is the layer they describe.
      `TrainingSession` is unchanged: they are statements *about* a reading, not part of the
      normalized session.
- [x] **C6 — DONE 2026-08-09. Patch-based corrections.** `LLMExtractValidator.apply_correction` currently sends
      the whole extract and asks for the whole extract back, with "keep all unchanged fields
      exactly as they are" as the only guarantee — a hope, not a mechanism. It also uses
      `SYSTEM_PROMPT`/`TOOL_NAME`, i.e. the monolithic path that hit `max_tokens=4096` and
      truncated on 2 of 6 files in the evaluation. Replace with a patch: the model returns
      `[{path, value}]`, Python applies it. Fields not named in the patch cannot change *by
      construction* — that guarantee is now a property of the code rather than a sentence in a
      prompt.

      **Measured, not estimated.** On a real 10-exercise session the old shape needed ~5,410
      output tokens against `max_tokens=4096` — it *could not have returned* a correction for a
      session that size, only a truncated one. That is the finding; cost is secondary. The
      saving is **5.9x** ($0.0368 -> $0.0062), not the 40x guessed here: the extract is still
      sent as context, so input barely moves. Output drops 90x, and output is priced at 5x
      input, which is where the money goes.
- [x] **C7 — DONE 2026-08-09. `corrections` JSONB, append-only; `extract` stays immutable.** Keeps three facts
      forever: what the model said, what the human changed, what was stored. Byproduct: "which
      fields do I correct most often?" becomes a SQL query — the prompt-improvement backlog,
      generated from real use.
- [x] **C8 — FIXED 2026-08-09.** `source_file` is never set on the AI path. `process_md_file` sets it
      (rules path only, `processor.py:158-168`); `_process_with_ai` in `cli/log.py` never does.
      Every AI-parsed session currently in the DB has no link to the text it came from. Fixed
      properly by C1-C3 (the `raw_input_id` FK), but worth knowing it is broken today.
- [ ] **C9 — Decision, not code:** keep `set_sources` in the `extractions` row rather than
      discarding it after the audit. It is what lets the confirmation card show "3 sets @ 90kg"
      next to "read from: `1. 90kg x 8`", and eventually highlight a region of a photographed
      page. Costs nothing extra to keep.

## Phase 3 — Ingest core

Three durable states, three steps between them. Each step reads its input **from the database**,
not from the previous function's memory — that is what makes any of it restartable.

```
   capture()              extract()                  confirm()
text ────────▶ raw_inputs ──────────▶ extractions ───────────────▶ sessions
               (saved)      N LLM      (saved,          human       (saved)
                            calls      pending)         decides
```

- [x] **D1 — `ingest/` module** (`7f6b48c`): `capture.py` (text -> raw_input_id), `extract.py`
      (raw_input_id -> extraction_id), `confirm.py` (extraction_id -> session). One job each,
      each saves before returning.
- [x] **D2 — `cli/` calls `ingest/`; no logic duplicated** (`245e059`). The `api/` half of this
      item is Phase 4's own "write endpoints" work, not a Phase 3 leftover — `api/app.py` has no
      ingest-calling logic to deduplicate yet because it doesn't ingest anything yet.
- [x] **D3 — `status` column is the state machine** (landed as part of D1, `7f6b48c`).
      `extract()` is idempotent: a `raw_input_id` with a pending/confirmed extraction short-
      circuits a re-run; rejected does not, since rejecting one is how a person asks for another
      attempt.
- [x] **D4 — `llm_calls` table** (`1d1dbdb`): raw_input_id, step, model, attempts, input/output
      tokens, cost_usd, ms, cached, failed, raw_payload. One row per extraction step (segment/
      shell/worker/correction), not per raw HTTP attempt — `attempts` carries that count instead.
- [x] **D5 — scoped down, recorded as a decision** (`1d1dbdb`): `raw_input_id` brackets
      `assemble()` via two `[ingest]` log lines rather than being threaded through
      `ExtractionProvider.extract()` itself, which would have meant changing the protocol and
      every test double using it for one logging field. `llm_calls`/`raw_inputs`/`extractions`
      are all keyed by `raw_input_id` already, which is the durable, queryable form of "one id
      shows a session's whole life" — a SQL `WHERE raw_input_id = ...` answers it directly.
- [x] **D6 — the raw LLM response survives a validation failure** (`1d1dbdb`).
      `AnthropicProvider.calls[].raw_payload` holds the last tool-call payload the model
      returned even when `validate()` rejected every attempt — previously it vanished with the
      raised `LLMParserError`.
- [x] **D7 — "call succeeded" and "result usable" logged separately** (`1d1dbdb`): two distinct
      `[llm]` lines. The `mono` truncation incident was the API answering successfully with an
      unusable result, not an outage — before this, both looked identical in the retry loop.
- [x] **D8 — confirmed by grep, not assumed** (checked in `245e059`'s session). No `git`, no
      dashboard rebuild, no `input()` anywhere in `ingest/*.py`. `cli/log.py` still owns all
      three, confined to its own `main()` / `_ensure_feature_branch()` / the confirm loop it
      drives — exactly the "thin wrapper around the core" this item asked for.

**Deliberately NOT built at this scale** (~20 sessions/month): no queue (Celery/SQS/Redis — the
status column is the queue), no microservices, no retry framework (the SDK retries), no provider
abstraction layer (one provider, one model), no caching before measuring. The point is that the
*shape* is queue-ready, not that a queue exists.

## Phase 4 — Write API ✅ complete (2026-08-10)

- [x] `POST /inputs` → `{raw_input_id, extraction_id}` (`3c2bacd`)
- [x] `GET /extractions/{id}` → validation-card JSON, `ValidationCardBuilder` +
      `jsonable_encoder` in place of `TerminalRenderer` (`3c2bacd`)
- [x] `POST /extractions/{id}/confirm` → writes the normalized session, `409` on a
      `session_id` collision instead of an unhandled `SystemExit` (`8e24654`)
- [x] `POST /extractions/{id}/correct` → one correction per call, fully stateless --
      the client round-trips `extract` between calls, the server holds nothing (`c32fa76`)

Landed alongside: `session_id` unified onto content hashing (was file-path-only, which had no
answer for API-submitted content with no file at all — `8b38995`), and a real connection-pool
bug in `_db()` that left transactions leaking between unrelated pooled requests (`8e24654`).

## Phase 5 — Confirm UI

New surface: `web/`, plain HTML/JS, no build step (matches `docs/`'s own approach — nothing in
this repo has npm tooling yet and a v1 confirm card doesn't need it). Mockup approved
2026-08-13. **v1 is deliberately minimal** — textarea, rendered card, confirm button. Local
draft storage, mic/dictation, and offline persistence are the mockup's "capture" screen telling
the full story, but are explicitly **mobile capture, deferred** — not part of v1.

Single-user throughout this phase — runs against the existing hardcoded `_DEFAULT_USER_ID` and
the test DB. Multi-user identity is its own phase (5.5, below), deliberately sequenced *after*
the UI works end-to-end, not before.

- [x] **Step 1 — skeleton + capture → extract.** Textarea, "Extract" button, wired to
      `POST /inputs` then `GET /extractions/{id}` against `TEST_DATABASE_URL`. No visual polish
      yet — proves the round-trip before the card is built on top of it. **Done.** `web/index.html`
      + `web/app.js`, API base URL and `X-Api-Key` entered in-page and kept in `localStorage`.
      Verified live in a real (headless, puppeteer-core-driven) Chrome against the API pointed at
      `TEST_DATABASE_URL`: `POST /inputs` → real Haiku extraction → `GET /extractions/{id}` →
      full card JSON rendered on the page, no console errors besides a harmless favicon 404.
- [x] **Step 2 — render the card.** Turn the `GET /extractions/{id}` response into the mockup's
      review screen: session header, exercise blocks, uncertain-field flags. **Done.** `renderCard()`
      in `web/app.js` builds the card from `UserValidationCard`'s actual shape (`validation_card_data.py`)
      rather than the mockup's fictional fields — no `modality`/tag data exists on the card, so
      exercise headers show number + name + a `Goal: …` summary instead. Verified live: session
      header, warnings banner, session- and exercise-level warmup blocks, RPE/quality/failure-technique
      chips, and per-row notes all rendered correctly against a real extraction. Desktop-width
      layout, light theme only — phone frame and dark mode are Step 5. Raw JSON kept behind a
      collapsed `<details>` for debugging, not shown by default.
- [x] **Step 3 — correction loop.** Composer wired to `POST /extractions/{id}/correct`,
      round-tripping `extract` between calls the way the endpoint's statelessness was designed
      for. Gets its own step — it's the trickiest state-handling in the UI. **Done.** Client
      holds `currentExtract` (previous response's `extract`, or `null` before the first
      correction) and sends it back every call; server holds nothing. Card re-rendered from the
      response's own `card` each time — same shape as `GET /extractions/{id}`, so `renderCard()`
      needed no changes. Verified live with two sequential corrections on one extraction (RPE
      fix, then a multi-set weight fix): both persisted after the second call, confirming state
      carries forward correctly rather than resetting — the specific risk called out above.
- [x] **Step 4 — confirm + error states.** `POST /extractions/{id}/confirm`, the confirmed
      screen, and the real failures the API already returns surfaced as UI states, not console
      errors: `409` (session_id collision), `502` (LLM failure), `400` (bad correction patch).
      **Done.** Confirm sends `extract` + accumulated `corrections`; success shows the real
      `session_id` and a "Log another" reset. Along the way, fixed a real Step 1 bug: `/inputs`'
      502 response has a valid `{raw_input_id, error}` body, but the original code checked
      `response.ok` first and never reached it, losing the raw_input_id and real error behind a
      generic message. On any confirm failure the card/composer stay in place (not cleared) so
      the person can correct and retry. Verified live: full round trip with a real `session_id`,
      plus a deliberate 409 by confirming identical content twice.
- [x] **Step 5 — polish pass.** Visual fidelity against the mockup, dark mode, a real phone
      viewport. **Done.** Dark mode via `prefers-color-scheme` (mockup's palette, no manual
      toggle), responsive stacking under 480px, unified button classes, focus-visible outlines,
      small wordmark treatment. Verified with a Puppeteer harness that intercepts `fetch` and
      returns canned responses — full click-through flow (extract → correct → confirm, plus a
      mocked `409`) across light/dark × desktop/phone, zero real API calls, by explicit request
      since this step touches no API-calling logic. Real end-to-end look left for manual
      verification.

**Phase 5's UI work (Steps 1–5) is functionally and visually complete**, pending: the deferred
`scripts/eval_arms.py` run (date fix + chunking fix, ~$0.45, gated before `main`), and manual
end-to-end verification against the real API. Phase 5.5 (per-user identity) is next per the
roadmap's own sequencing, gated on that verification.

## Phase 5b — Direct editing (planned 2026-10-02)

**Goal.** Let the person fix the card by tapping a value and typing, instead of sending every
fix through Haiku. Today each typed correction ("set 2 was 15 reps") is one paid call whose
only job is to work out which field was meant; the UI already knows that. The same editing
ability later lets a card start from a past session instead of from the model at all (Step 7),
which is the first zero-AI way to log a session.

**What already exists and gets reused, not rebuilt:**
- `agent/patch.py` — `FieldEdit(path, value)` + `apply_edits()`. Every change in this phase,
  manual or AI, is a list of these. One edit format, one apply function.
- `extractions.corrections` — the append-only log `/confirm` already writes. Manual edits go
  into the same list, marked by source, so "what the model said" vs "what the person changed"
  stays separable (roadmap C7).
- `TrainingLogLLMExtract.model_validate()` — the single place a bad value (RPE 85, negative
  reps) gets rejected. Edits are validated by re-validating the whole extract, never by a
  second set of rules in the UI.
- The fetch-intercepting Puppeteer harness from Phase 5 Step 5 — UI steps are verified with
  canned responses, $0.

**Design rules for every step:**
- The server owns the mapping from a card value to an extract path. The UI never counts list
  positions or knows that card `reps: "8+1"` is extract `rep_count: {full: 8, partial: 1}`.
- Stateless, like `/correct`: the client round-trips `extract`; the server holds nothing
  between calls.
- Allowlist, not blocklist: one `EDITABLE_FIELDS` table says which card fields can be edited
  and how each maps to the extract. Adding an editable field later is one row plus a test.
- No paid calls anywhere in this phase. No prod schema change except Step 7, which needs
  same-session approval per `.claude/db-migration.md`.

**Branching.** Base `phase-5b/direct-edit` cut from `dev` (after Step 0), one sub-branch per
step: `phase-5b/direct-edit-N-<step>`. Squash-merge each step when the suite is green with 0
skipped.

**Process per step.** Design first: a short design note added under the step (decisions,
open questions, test list), reviewed by Apoorva, then implementation.

- [x] **Step 0 — Land Phase 5 on `dev`.** Done 2026-10-02 (`e2e725a`). Add the workspace-header fix to `CHANGELOG.md`
      `[Unreleased]`, merge `phase-5/confirm-ui` into `dev`, cut `phase-5b/direct-edit`.
      The real-session verdict stays a gate for `main`, not for `dev`.
- [x] **Step 1 — Card rows carry their extract path.** `ValidationCardBuilder` adds a `path`
      to the session header, each exercise header, set row, warmup row and movement row
      (e.g. `exercises.1.sets.0`). Pure builder change, unit-tested, no UI change.

      *Design note (2026-10-02):*
      - New field `path: str | None = None` on `SessionHeader`, `ExerciseHeader`,
        `WorkingSetRow`, `WarmupRow`, `MovementRow`. A value's full path is `path` + `.` +
        its extract field name (session header `path` is `""`, the top level). Exercise-level
        notes and warmup notes hang off the exercise header's path, so `ExerciseCard` and
        `NotePreview` get nothing new.
      - Paths use the **list position**, never `number`. They differ whenever the model
        numbers out of order, and `apply_edits` addresses by position.
      - Default `None`, not required: 85 row constructions in `test_agent_renderer.py` /
        `test_agent_card.py` build rows by hand for the terminal renderer, which has no use
        for a path. `None` means "not editable"; the builder must always set it, and a test
        enforces that.
      - Card field names that differ from extract names (`reps`, `quality`,
        `duration_minutes`) are untouched here. Mapping them is Step 2's `EDITABLE_FIELDS`.
      - Tests: each row type gets the right path; a session where exercise `number` ≠
        position + 1 still gets position-based paths; and one invariant test that, for every
        row the builder emits, resolving its `path` in `extract.model_dump()` lands on an
        object whose `number` equals the row's `number`.
- [x] **Step 2 — No-AI edit endpoint.** `POST /extractions/{id}/edit` takes
      `{extract?, edits: [{path, field, value}]}`. New `agent/card_edits.py` turns card-level
      edits into `FieldEdit`s through `EDITABLE_FIELDS` (reps string → `rep_count` /
      `unilateral_rep_count` via `agent/reps.py`; `quality` → `rep_quality_assessment`;
      `duration_minutes` → `session_duration_minutes`), applies them, re-validates, and
      returns the same shape as `/correct`. Validation failure → 400 naming the field. The
      correction record gains `source: "manual"`; `/correct` records `source: "ai"`.

      *Design note (2026-10-02):*
      - **Request:** `{extract?, edits: [{path, field, value}]}`. `path` is the card element's
        own `path` from Step 1; `field` is the **card's** field name (`reps`, `quality`), so the
        UI never learns extract names. `extract` round-trips exactly as on `/correct`.
      - **Response:** reuses `CorrectOut` (`extract`, `card`, `correction`), so the UI handles
        both endpoints' replies with one code path.
      - **`agent/card_edits.py`**, pure, no DB, no LLM:
        - `element_kind(path)` → `session` / `exercise` / `set` / `warmup_set` / `movement`
          from the path's shape; anything else is an error.
        - `EDITABLE_FIELDS: dict[kind, dict[card_field, extract_field]]`. v1:
          session `date focus program phase week is_deload_week notes`,
          `duration_minutes`→`session_duration_minutes`; exercise `name notes warmup_notes`;
          set `weight_kg rpe duration_seconds distance_meters heart_rate_bpm notes`,
          `quality`→`rep_quality_assessment`, `reps` (special, below); warmup set
          `weight_kg rep_count notes`; movement `name reps duration_seconds notes`.
          **Not editable in v1:** failure technique and goal (nested structures; the typed AI
          correction still handles them).
        - `reps` is text (`"8"`, `"8+1"`, `"L8/R7"`) read by the existing `agent/reps.py`
          `parse_reps`, setting `rep_count` and `unilateral_rep_count` together (one filled,
          one null). Non-empty text it can't read (`"feel"`) is an error, never a silent wipe.
        - An empty string from an input box means "clear this value" (null).
        - `apply_card_edits(extract, edits)` → `(new_extract, field_edits)`: map → existing
          `apply_edits` → `TrainingLogLLMExtract.model_validate`. Any failure raises
          `CardEditError` with a message naming the field; the endpoint returns 400. All
          range checks (RPE, negative weight…) come from the existing model validators.
        - A field the person edited is removed from `uncertain_fields`: they've now looked at
          it. (`/correct` is left as it is.)
      - **Correction record:** `{at, source: "manual", edits}` for `/edit`; `/correct` adds
        `source: "ai"`. Older stored records have no `source`; Step 6 treats missing as `"ai"`.
      - **Tests:** unit tests per kind and per mapping, reps variants and unreadable reps,
        empty-string clear, unknown field, unknown path shape, a validator rejection (RPE 85),
        `uncertain_fields` removal; API tests against the test DB for 200, 400 and 404. Zero
        LLM calls.
- [x] **Step 3 — Click-to-edit in the UI.** Verified by Apoorva on 2–3 real sessions. Tap a value → inline input → Enter or blur sends
      the edit, Escape cancels, the card re-renders from the response. Fields in
      `uncertain_fields` are highlighted as the first things to check. Phone-sized tap
      targets, numeric keyboard for numbers. Typed corrections stay for changes that span many
      fields ("all squat sets were 100 kg").

      *Design note (2026-10-02):*
      - **Tap a line, not a single value.** The card hides empty values (no RPE → no chip), so
        per-value tapping could never *add* a missing RPE. Tapping a line (session header,
        exercise header, set, warmup set, movement) instead opens a small inline form for that
        line with every editable field, filled with current values, the tapped value focused.
        Save sends all changed fields as one `/edit` call; unchanged fields aren't sent.
      - **One form open at a time.** Opening another closes the first without saving. Enter
        saves, Escape cancels. While saving, the form is disabled; on 400 it stays open with
        the server's message under it; on success the card re-renders from the reply.
      - **Field lists in the UI are presentation only:** label, card field name, input type
        (`inputmode="decimal"` for numbers, a select for quality, a checkbox for deload). The
        server's `EDITABLE_FIELDS` stays the authority; if the two drift, the server answers
        400 and nothing is saved. No JS test setup exists to enforce the match, so the
        Step 3 browser check exercises every field in the UI list once.
      - **"AI inferred" fields** are outlined in the form and the line's flag stays visible,
        so they're what you check first. After a save the server has cleared them.
      - **State:** `/edit` replies are handled exactly like `/correct` replies:
        `currentExtract` ← reply `extract`, reply `correction` pushed to `corrections`, card
        re-rendered. The corrections log shows manual edits as "Edited: field → value".
      - **Phone:** form inputs ≥ 44px tall, stacked under 480px.
      - **Not editable:** a failed (placeholder) exercise's sets, failure technique, goal.
      - **Verification, $0:** insert an extraction straight into the test DB (no LLM), run the
        real API on the test DB, drive the real page headless (puppeteer-core + system
        Chrome) through edit, bad value, cancel, add-a-missing-RPE and confirm, in light and
        dark at desktop and 390px widths. Screenshots back to Apoorva.
- [x] **Step 4 — Add and remove sets and exercises.** Verified by Apoorva on real sessions (9 logged). Server-side operations in
      `card_edits.py` (add set defaults to a copy of the previous set; remove; add/remove
      exercise), each producing list-level `FieldEdit`s, with `number` renumbered by the
      server. UI buttons on the card.

      *Design note (2026-10-03), prompted by a real session that missed a whole set:*
      - **Same endpoint.** `/edit` takes either `edits` (Step 2) or one `op`
        `{op, path}` — exactly one of the two per call, so each call is one undoable step in
        the corrections log.
      - **Ops**, all in `card_edits.py`, all pure:
        - `add_set` — `path` is an exercise → append; `path` is a set → insert right after
          it (a missed set 2 of 4). The new set copies weight and reps from its neighbour
          (the set it follows, or the last one); RPE, quality, notes and failure technique
          start empty — copying a failure technique would also be invalid without RPE 10.
        - `add_warmup_set` — same, for warmup sets.
        - `add_exercise` — `path` `""` → append; an exercise path → insert after it. Name
          `"New exercise"` (the model requires a non-empty name), everything else empty.
        - `remove` — any set, warmup set, exercise or warmup/cooldown movement path.
      - **Renumbering.** After any add or remove, the affected list's `number`s become
        1…n by position. This also tidies a list the model numbered out of order.
      - **Positions shift, so everything keyed by position shifts with them.** An insert or
        remove re-indexes `uncertain_fields` (and, once Step 5 lands, `sources`); entries
        under a removed element are dropped. This is the one real correctness risk in the
        step and gets the most tests.
      - **Corrections log:** the op is recorded as one list-level `FieldEdit` (the whole new
        list), the format `patch.py` already documents, plus `op` for readability.
      - **Reply:** `CorrectOut` gains `created_path` (null except after an add), so the UI
        opens the new line's form without counting positions itself.
      - **UI:** each exercise gets `+ Set` and `+ Warmup set` under its sets; the card gets
        `+ Exercise` at the end; a set's form gets `+ Set after this`; every set, warmup set,
        exercise and movement form gets `Remove`, which asks once more inline before
        sending. After an add, the new line's form opens straight away.
      - **Not in this step:** adding warmup/cooldown movements (remove only), reordering.
- [ ] **Step 5 — Show where a value came from.** *Deferred 2026-10-03 by Apoorva; not started.* `source_line` is checked during extraction
      but dropped when `ExerciseExtract` becomes `Exercise`. Keep it: a `sources` map
      (path → line) on `TrainingLogLLMExtract`, default empty so stored extracts still
      validate. Card rows carry `source`; tapping a value shows the line. Must confirm this
      doesn't change anything sent to the model (no eval cache re-key). Update
      `docs/design.html` (data model).
- [x] **Step 6 — Corrections as data.** `scripts/correction_stats.py`, read-only: which fields
      get corrected most, with paths generalised (`exercises.*.sets.*.rpe`), split by
      `source`. Answers "which prompt should I fix next" from real use.

      *Design note (2026-10-03):*
      - **Pure part in the package, thin script outside it.**
        `traininglogs/analytics/corrections.py` holds `summarize(records)`: no DB, unit-tested.
        `scripts/correction_stats.py` connects read-only (`set_session(readonly=True)`),
        loads `extractions.corrections` for confirmed extractions, and prints.
      - **What it counts:**
        - Field edits by **pattern**, positions replaced with `*`
          (`exercises.3.sets.1.rpe` → `exercises.*.sets.*.rpe`), split by `source`. Records
          from before Step 2 have no `source`; they came from `/correct`, so they count as
          `ai`.
        - Add/remove ops by type. `add_set` is the useful one: every one is a set the model
          missed.
        - How many sessions each pattern appeared in, so one session with 12 RPE fixes
          doesn't look like a pattern across sessions.
      - **List-level edits** (an op's whole new list, or an AI correction that replaced a
        list) count once under their list pattern (`exercises.*.sets`), not per item.
      - Output is plain text tables, most-corrected first. No charts; this is for deciding
        what to fix in the prompts.
- [x] **Step 7 — Repeat a session.** Built and verified by Apoorva 2026-10-03; prod constraint applied with approval. Pick a past session → server builds an extract from the
      stored session with today's date → normal card, edit, confirm. Zero AI calls. Open
      design questions, settled in this step's design note: the reverse projection
      (`TrainingSession` → extract); what `raw_inputs.content` holds so the content-derived
      `session_id` differs per repeat; `source_kind` needs a new allowed value (additive
      `CHECK` change on prod, approval required); how the session list is filtered (by
      `focus`?).

      *Design note (2026-10-03):*
      - **Flow:** pick a past session → `POST /sessions/{session_id}/repeat` → the server
        writes a raw input and a *pending* extraction built from that session, no LLM → the
        UI loads its card exactly as after Extract → edit, add/remove, confirm as usual.
        Everything after the first call is the existing path, unchanged.
      - **What a repeat copies** (new `ingest/repeat.py`, pure `session_to_extract(session,
        date)` + a thin DB function): session focus, program, phase, week, deload flag;
        warmup/cooldown movement names, reps and durations; every exercise's name, goal,
        tags and cues, warmup sets' weight and reps; every working set's weight and reps
        (bilateral or unilateral), duration and distance. **Cleared**, because they describe
        how *that* day went: RPE, rep quality, failure technique, rest, heart rate, duration,
        and **every note**. Same rule as `add_set` in Step 4.
      - **Notes are shown as "last time", never copied** (decided by Apoorva 2026-10-03). A
        note belongs to the day it was written; copying it would save last week's note as
        today's unless edited. The UI fetches the source session (`GET /sessions/{id}`,
        unchanged) and shows its session note and, per exercise, its exercise, warmup and set
        notes as a muted read-only line, matched by exercise name so adding or removing sets
        and exercises can't misplace them.
      - **Date** is today, and `date` is put in `uncertain_fields` (outlined in the form),
        the same thing extraction does when the text has no date — logging yesterday's
        session from a repeat is normal.
      - **Raw input:** `source_kind = 'repeat'`, `source_file = <source session_id>`, content
        one readable line: `Repeat of <session_id> (<focus>, <date>), started <UTC time>`.
        The timestamp makes every repeat's content, and so its content-derived
        `session_id`, unique — two repeats of the same session on the same day don't
        collide. The source session itself is the real record; the raw input records the
        action.
      - **Extraction row:** `model = 'none'`, `prompt_version = 'repeat'`. No `llm_calls`.
      - **Prod change, needs approval:** `raw_inputs_source_kind_check` gains `'repeat'`.
        Constraint-only (drop + re-add with one more value); every existing row already
        satisfies it. `schema.sql` gets the same as an idempotent `DROP CONSTRAINT IF
        EXISTS` / `ADD CONSTRAINT`, so fresh and existing databases match.
      - **Choosing the session:** `GET /sessions` gains `exercises` (names, in order) per
        session and a `limit`. The capture screen gets a "Repeat a past session" list:
        newest 15, each row date · focus · exercise names, tap to repeat. No focus filter
        — 9 of 9 recent sessions are "Strength", so it wouldn't narrow anything.
      - **Historical sessions** (imported from markdown, no extraction) repeat the same way:
        the repeat reads the normalized tables, not an old extract.

- [ ] **Step 8 — Unknown fields from the model are an error, not silently dropped.** *Deferred 2026-10-03 as a good enhancement, not a current problem: a read-only scan of all 76 stored model answers in prod (`llm_calls.raw_payload`: 13 split, 13 shell, 50 exercise) found 0 fields the schema would drop. Re-run that scan before picking this up.* No
      Pydantic model sets `extra`, so the default (`ignore`) discards any field the model
      returns that the schema lacks. The prompt's notes rule (`prompts.py:74`) usually catches
      unmappable text first, but nothing enforces it. Make the extraction-side models reject
      unknown fields so the call retries or is flagged. Check first: if `extra="forbid"`
      changes the tool schema sent to the model (`additionalProperties: false`), it re-keys the
      eval cache and may change model behaviour, which means a paid measurement. If so, do the
      check at validation time instead of in the schema.

**Before merging Phase 5b to `dev`:** update `docs/design.html` (new `/edit` endpoint, card
`path`, correction `source`, Step 5's `sources`) — required by `CLAUDE.md` for API contract
changes.

**Out of scope here, recorded under "After end-to-end works":** per-user field sets,
generating programs from repeated sessions, a sessions/categories browsing view.

## Phase 5.5 — Per-user identity

**Gate: only after Phase 5 is working end-to-end single-user.** Right now `user_id`/`user_name`
are hardcoded constants (`_DEFAULT_USER_ID`/`_DEFAULT_USER_NAME` in `processor.py`) and the API
has one shared `API_KEY` — every friend would read and write as *you*, and anyone holding the
key spends *your* Anthropic credits. This is what turns it from "my tool" into "an app other
people use on my bill," so it has to land before Phase 6 deploy, not after.

Proportionate fix, not a real auth system:

- [ ] `users` table: `id`, `name`, `api_key` (per person, not shared).
- [ ] `_db()`/auth dependency resolves `X-Api-Key` → `user_id` instead of trusting one global
      key; every write scopes to the resolved user, not the hardcoded constant.
- [ ] `llm_calls.user_id` (or join through `raw_input_id`) — cost is already tracked per call
      (Phase 3), this just makes "who spent what" a `GROUP BY` instead of assumed to be you.
- [ ] No passwords, no sessions, no OAuth provider — you hand each friend their own key once.

## Phase 6 — Deploy to Google Cloud Run, infrastructure in Terraform (planned 2026-10-03)

**Goal.** The app (API + `web/`, one container, one origin) running on Cloud Run so Apoorva can
use it from his phone, for $0 inside Google's always-free tier, with every piece of
infrastructure defined in Terraform and deployed by GitHub Actions — no hand-made resources
except one documented bootstrap. Replaces the earlier Fly plan (Fly has no free tier).

**Decisions (Apoorva, 2026-10-03), with the research behind them:**
- **GCP Cloud Run** in **`us-east1`**: always-free tier (2M requests, 180,000 vCPU-s,
  360,000 GiB-s a month; North America only). Supabase stays in Singapore for now; `us-east1`
  sits near Supabase's US East if the DB moves later. Measure latency first.
- **Terraform**, not Deployment Manager (deprecated; end of support 2026-04-01, shutdown
  2027-06-30) and not Infrastructure Manager yet (managed Terraform; pricing unverified —
  switching later reuses the same code).
- **Same repo**, structure **B**: `infra/modules/` (reusable), `infra/environments/prod/`,
  `infra/bootstrap/`. A separate infra repo only makes sense once infra is shared across
  projects.
- **Workflows:** CI (`ci.yml`, tests — unchanged), **CD** (`deploy.yml`: on `main` after CI
  passes, build the image, push to Artifact Registry, deploy to Cloud Run), and **Terraform**
  (`infra.yml`: plan on PRs touching `infra/`, apply on merge to `main`). Terraform owns the
  service's configuration; CD owns which image runs (`ignore_changes` on the image).

**Google's practices followed** (docs updated 2026-09-30): Cloud Storage state backend;
"avoid storing secrets in state" — Terraform creates secret containers, values are added once
with `gcloud`; plan before apply; run Terraform through automation; **Workload Identity
Federation, no service-account key files**, limited to this repo; local runs use
`gcloud auth application-default login`; deletion protection on stateful resources; pinned
Terraform and provider versions.

**Branching.** Base `phase-6/deploy` (from `dev`), one sub-branch per step,
`phase-6/deploy-N-<step>`. Every Terraform change: show Apoorva the plan before applying.

- [x] **Step 1 — App ready for a container host.** API serves `web/` (no-cache), page defaults
      to its own origin, image includes `web/` and honours `$PORT`, allowlist
      `.gcloudignore`/`.dockerignore` (never `.env`/`backups/`). Image built and smoke-tested
      locally (227 MB). `fa34cdb`.
- [x] **Step 2 — Tooling.** gcloud 587.0.0 and Terraform 1.16.4 (Homebrew, HashiCorp tap;
      1.16.5 arrives with `brew upgrade` once the tap publishes it). Local Terraform signs in with
      `gcloud auth application-default login`.
- [x] **Step 3 — Project layer** (`infra/modules/project` + `infra/environments/prod/project`),
      applied 2026-10-03 by Apoorva from his laptop: 9 APIs, workload identity pool `github` +
      provider `github-actions` (only this repo), service accounts `terraform` (any branch, so
      PRs get plans) and `app-deploy` (`main` only), least-privilege roles, `terraform` access to
      the state bucket. 23 added; re-plan shows no changes. One manual step done: state bucket
      `prod-traininglogs-510513-terraform-state` (us-east1, versioned, private, labelled). The
      budget alert is set by hand in the billing console, not in Terraform (decision).
- [x] **Step 4 — App layer** (`infra/modules/app` + `infra/environments/prod/app`), applied
      2026-10-03: Artifact Registry `images` (keeps newest 2), secrets `database-url` / `api-key`
      / `anthropic-api-key` (empty in Terraform; values added once with `gcloud secrets versions
      add`, so none are in state), `app-runtime` (reads only those 3), `app-deploy` may act as
      `app-runtime`, Cloud Run `traininglogs` (0–2 instances, 512 MiB, image ignored by
      Terraform), public invoker. First apply needed `-target` on the 3 secrets because Cloud Run
      refuses a revision whose secret has no version. Apoorva rotated `api-key` to version 2 in
      the console and disabled version 1; the running revision picked it up automatically.
- [ ] **Step 5 — Show where a value came from.** *Deferred 2026-10-03 by Apoorva; not started.* `source_line` is checked during extraction
      but dropped when `ExerciseExtract` becomes `Exercise`. Keep it: a `sources` map
      (path → line) on `TrainingLogLLMExtract`, default empty so stored extracts still
      validate. Card rows carry `source`; tapping a value shows the line. Must confirm this
      doesn't change anything sent to the model (no eval cache re-key). Update
      `docs/design.html` (data model).
- [x] **Step 6 — Corrections as data.** `scripts/correction_stats.py`, read-only: which fields
      get corrected most, with paths generalised (`exercises.*.sets.*.rpe`), split by
      `source`. Answers "which prompt should I fix next" from real use.

      *Design note (2026-10-03):*
      - **Pure part in the package, thin script outside it.**
        `traininglogs/analytics/corrections.py` holds `summarize(records)`: no DB, unit-tested.
        `scripts/correction_stats.py` connects read-only (`set_session(readonly=True)`),
        loads `extractions.corrections` for confirmed extractions, and prints.
      - **What it counts:**
        - Field edits by **pattern**, positions replaced with `*`
          (`exercises.3.sets.1.rpe` → `exercises.*.sets.*.rpe`), split by `source`. Records
          from before Step 2 have no `source`; they came from `/correct`, so they count as
          `ai`.
        - Add/remove ops by type. `add_set` is the useful one: every one is a set the model
          missed.
        - How many sessions each pattern appeared in, so one session with 12 RPE fixes
          doesn't look like a pattern across sessions.
      - **List-level edits** (an op's whole new list, or an AI correction that replaced a
        list) count once under their list pattern (`exercises.*.sets`), not per item.
      - Output is plain text tables, most-corrected first. No charts; this is for deciding
        what to fix in the prompts.
- [x] **Step 7 — Repeat a session.** Built and verified by Apoorva 2026-10-03; prod constraint applied with approval. Pick a past session → server builds an extract from the
      stored session with today's date → normal card, edit, confirm. Zero AI calls. Open
      design questions, settled in this step's design note: the reverse projection
      (`TrainingSession` → extract); what `raw_inputs.content` holds so the content-derived
      `session_id` differs per repeat; `source_kind` needs a new allowed value (additive
      `CHECK` change on prod, approval required); how the session list is filtered (by
      `focus`?).

      *Design note (2026-10-03):*
      - **Flow:** pick a past session → `POST /sessions/{session_id}/repeat` → the server
        writes a raw input and a *pending* extraction built from that session, no LLM → the
        UI loads its card exactly as after Extract → edit, add/remove, confirm as usual.
        Everything after the first call is the existing path, unchanged.
      - **What a repeat copies** (new `ingest/repeat.py`, pure `session_to_extract(session,
        date)` + a thin DB function): session focus, program, phase, week, deload flag;
        warmup/cooldown movement names, reps and durations; every exercise's name, goal,
        tags and cues, warmup sets' weight and reps; every working set's weight and reps
        (bilateral or unilateral), duration and distance. **Cleared**, because they describe
        how *that* day went: RPE, rep quality, failure technique, rest, heart rate, duration,
        and **every note**. Same rule as `add_set` in Step 4.
      - **Notes are shown as "last time", never copied** (decided by Apoorva 2026-10-03). A
        note belongs to the day it was written; copying it would save last week's note as
        today's unless edited. The UI fetches the source session (`GET /sessions/{id}`,
        unchanged) and shows its session note and, per exercise, its exercise, warmup and set
        notes as a muted read-only line, matched by exercise name so adding or removing sets
        and exercises can't misplace them.
      - **Date** is today, and `date` is put in `uncertain_fields` (outlined in the form),
        the same thing extraction does when the text has no date — logging yesterday's
        session from a repeat is normal.
      - **Raw input:** `source_kind = 'repeat'`, `source_file = <source session_id>`, content
        one readable line: `Repeat of <session_id> (<focus>, <date>), started <UTC time>`.
        The timestamp makes every repeat's content, and so its content-derived
        `session_id`, unique — two repeats of the same session on the same day don't
        collide. The source session itself is the real record; the raw input records the
        action.
      - **Extraction row:** `model = 'none'`, `prompt_version = 'repeat'`. No `llm_calls`.
      - **Prod change, needs approval:** `raw_inputs_source_kind_check` gains `'repeat'`.
        Constraint-only (drop + re-add with one more value); every existing row already
        satisfies it. `schema.sql` gets the same as an idempotent `DROP CONSTRAINT IF
        EXISTS` / `ADD CONSTRAINT`, so fresh and existing databases match.
      - **Choosing the session:** `GET /sessions` gains `exercises` (names, in order) per
        session and a `limit`. The capture screen gets a "Repeat a past session" list:
        newest 15, each row date · focus · exercise names, tap to repeat. No focus filter
        — 9 of 9 recent sessions are "Strength", so it wouldn't narrow anything.
      - **Historical sessions** (imported from markdown, no extraction) repeat the same way:
        the repeat reads the normalized tables, not an old extract.

- [ ] **Step 8 — Unknown fields from the model are an error, not silently dropped.** *Deferred 2026-10-03 as a good enhancement, not a current problem: a read-only scan of all 76 stored model answers in prod (`llm_calls.raw_payload`: 13 split, 13 shell, 50 exercise) found 0 fields the schema would drop. Re-run that scan before picking this up.* No
      Pydantic model sets `extra`, so the default (`ignore`) discards any field the model
      returns that the schema lacks. The prompt's notes rule (`prompts.py:74`) usually catches
      unmappable text first, but nothing enforces it. Make the extraction-side models reject
      unknown fields so the call retries or is flagged. Check first: if `extra="forbid"`
      changes the tool schema sent to the model (`additionalProperties: false`), it re-keys the
      eval cache and may change model behaviour, which means a paid measurement. If so, do the
      check at validation time instead of in the schema.

**Before merging Phase 5b to `dev`:** update `docs/design.html` (new `/edit` endpoint, card
`path`, correction `source`, Step 5's `sources`) — required by `CLAUDE.md` for API contract
changes.

**Out of scope here, recorded under "After end-to-end works":** per-user field sets,
generating programs from repeated sessions, a sessions/categories browsing view.

## Phase 5.5 — Per-user identity

**Gate: only after Phase 5 is working end-to-end single-user.** Right now `user_id`/`user_name`
are hardcoded constants (`_DEFAULT_USER_ID`/`_DEFAULT_USER_NAME` in `processor.py`) and the API
has one shared `API_KEY` — every friend would read and write as *you*, and anyone holding the
key spends *your* Anthropic credits. This is what turns it from "my tool" into "an app other
people use on my bill," so it has to land before Phase 6 deploy, not after.

Proportionate fix, not a real auth system:

- [ ] `users` table: `id`, `name`, `api_key` (per person, not shared).
- [ ] `_db()`/auth dependency resolves `X-Api-Key` → `user_id` instead of trusting one global
      key; every write scopes to the resolved user, not the hardcoded constant.
- [ ] `llm_calls.user_id` (or join through `raw_input_id`) — cost is already tracked per call
      (Phase 3), this just makes "who spent what" a `GROUP BY` instead of assumed to be you.
- [ ] No passwords, no sessions, no OAuth provider — you hand each friend their own key once.

## Phase 6 — Deploy to Google Cloud Run, infrastructure in Terraform (planned 2026-10-03)

**Goal.** The app (API + `web/`, one container, one origin) running on Cloud Run so Apoorva can
use it from his phone, for $0 inside Google's always-free tier, with every piece of
infrastructure defined in Terraform and deployed by GitHub Actions — no hand-made resources
except one documented bootstrap. Replaces the earlier Fly plan (Fly has no free tier).

**Decisions (Apoorva, 2026-10-03), with the research behind them:**
- **GCP Cloud Run** in **`us-east1`**: always-free tier (2M requests, 180,000 vCPU-s,
  360,000 GiB-s a month; North America only). Supabase stays in Singapore for now; `us-east1`
  sits near Supabase's US East if the DB moves later. Measure latency first.
- **Terraform**, not Deployment Manager (deprecated; end of support 2026-04-01, shutdown
  2027-06-30) and not Infrastructure Manager yet (managed Terraform; pricing unverified —
  switching later reuses the same code).
- **Same repo**, structure **B**: `infra/modules/` (reusable), `infra/environments/prod/`,
  `infra/bootstrap/`. A separate infra repo only makes sense once infra is shared across
  projects.
- **Workflows:** CI (`ci.yml`, tests — unchanged), **CD** (`deploy.yml`: on `main` after CI
  passes, build the image, push to Artifact Registry, deploy to Cloud Run), and **Terraform**
  (`infra.yml`: plan on PRs touching `infra/`, apply on merge to `main`). Terraform owns the
  service's configuration; CD owns which image runs (`ignore_changes` on the image).

**Google's practices followed** (docs updated 2026-09-30): Cloud Storage state backend;
"avoid storing secrets in state" — Terraform creates secret containers, values are added once
with `gcloud`; plan before apply; run Terraform through automation; **Workload Identity
Federation, no service-account key files**, limited to this repo; local runs use
`gcloud auth application-default login`; deletion protection on stateful resources; pinned
Terraform and provider versions.

**Branching.** Base `phase-6/deploy` (from `dev`), one sub-branch per step,
`phase-6/deploy-N-<step>`. Every Terraform change: show Apoorva the plan before applying.

- [x] **Step 1 — App ready for a container host.** API serves `web/` (no-cache), page defaults
      to its own origin, image includes `web/` and honours `$PORT`, allowlist
      `.gcloudignore`/`.dockerignore` (never `.env`/`backups/`). Image built and smoke-tested
      locally (227 MB). `fa34cdb`.
- [x] **Step 2 — Tooling.** gcloud 587.0.0 and Terraform 1.16.4 (Homebrew, HashiCorp tap;
      1.16.5 arrives with `brew upgrade` once the tap publishes it). Local Terraform signs in with
      `gcloud auth application-default login`.
- [x] **Step 3 — Project layer** (`infra/modules/project` + `infra/environments/prod/project`),
      applied 2026-10-03 by Apoorva from his laptop: 9 APIs, workload identity pool `github` +
      provider `github-actions` (only this repo), service accounts `terraform` (any branch, so
      PRs get plans) and `app-deploy` (`main` only), least-privilege roles, `terraform` access to
      the state bucket. 23 added; re-plan shows no changes. One manual step done: state bucket
      `prod-traininglogs-510513-terraform-state` (us-east1, versioned, private, labelled). The
      budget alert is set by hand in the billing console, not in Terraform (decision).
- [ ] **Step 4 — App layer (`infra/modules/app` + `infra/environments/prod/app`):** Artifact
      Registry repo with a keep-2 cleanup policy, runtime service account (reads its own
      secrets, nothing else), secret containers (`database-url`, `api-key`,
      `anthropic-api-key`), Cloud Run v2 service (512 MiB, scale 0–2, `ANTHROPIC_WORKSPACE_ID`
      plain env), public invoker (`allUsers`; data still behind `X-Api-Key`). First image is
      Google's sample until CD deploys the real one. Secret values added once via `gcloud`.
- [x] **Step 5 — Workflows** (reshaped by Apoorva 2026-10-03 into CI = checks, CD = ships): `ci.yml` (test, terraform fmt/validate/plan with the plan posted on PRs) and `cd.yml` (approval-gated `prod` environment: terraform apply, then build/push/deploy). Verified on PR #33: workload identity sign-in as `terraform` and plan (`No changes`) work. Originally planned as `infra.yml` and `deploy.yml`, both authenticating with
      `google-github-actions/auth@v3` via Workload Identity Federation.
- [ ] **Step 6 — First real deploy and phone test.** First deploy done by hand 2026-10-03
      (image `traininglogs:9cc3500`, built `--platform linux/amd64`, revision
      `traininglogs-00002-b27`): https://traininglogs-875429444117.us-east1.run.app — page 200,
      no key 401, works on Apoorva's phone. Still to do: update `API_KEY` in local `.env` to the
      rotated key, then measure per-request latency to the Singapore database.
- [x] **Step 7 — Docs:** `docs/design.html` (deploy section), README (how to deploy, the one
      manual step), CHANGELOG. Remove `fly.toml`.

## Phase 7 — Progress: estimated max per key lift (planned 2026-10-03)

The first piece of the insights dashboard, chosen from research into what lifters and strength
apps value (Hevy, MacroFactor Workouts, WHOOP, coach platforms; see the chat of 2026-10-03). Order
agreed with Apoorva: (1) estimated max per lift with records and goals, (2) exercise-to-muscle
mapping and hard sets per muscle per week, (3) strength level per muscle, (4) next-session
suggestions with their working shown, (5) load and recovery once wearable data is connected.

**Design for piece 1, approved by Apoorva:**
- A Progress view in the web app. Key lifts by default; "Other lifts" (3 or more sessions, names
  grouped ignoring case) collapsed below.
- Key lifts, chosen by Apoorva, in `analytics/key_lifts.py` with their accepted name variants:
  Squat, Bench Press, Shoulder Press, Deadlift, Barbell Clean, Pull-up. Chin-ups stay in "Other
  lifts". Matching happens when reading; stored names are never changed.
- Estimated max per set: `weight × (1 + (reps + RIR) / 30)`, RIR = 10 − RPE, so 1 rep at RPE 9
  equals 2 at RPE 10; plain Epley without RPE. Published RPE charts disagree with each other, so
  no chart is used. Counted sets: working sets, weight above 0, 1 to 12 full reps. Unilateral sets
  use the weaker side.
- Per session: the best estimated max. Records: best estimated max and heaviest weight. Trend:
  last 4 weeks against the 4 before (flat within 2%). Program goal weight drawn as a line.
- Pull-up is measured in best reps at bodyweight, with the heaviest added weight as a record,
  because the app stores no bodyweight.
- API `GET /progress/lifts` and `GET /progress/lifts/{name}`; charts with Chart.js from a CDN.

**Branching.** Base `phase-7/progress` from `dev`; sub-branches `phase-7/progress-N-<step>`.

- [x] **Step 1 — Calculations.** `analytics/strength.py` and `analytics/key_lifts.py`, pure and
      unit-tested.
- [x] **Step 2 — API.** The two endpoints, tested against the test database.
- [x] **Step 3 — Progress view.** Tab, lift list, chart, records, the sets behind each point.

**Later, not in this phase:** have extraction reuse exercise names already in the log, shown on
the card, so new name variants stop appearing.

## After end-to-end works

- **Enhancement, not urgent (Apoorva, 2026-10-03): retire the markdown CLI and the rules parser.**
  `cli/`, `parser/`, most of `processor/`, `templates/` and the `traininglogs log` / `validate`
  command date from logging by markdown file, which the app replaced. Two pieces are still used
  by the app and move first: `agent/schemas.py` imports `_parse_failure` and `_parse_quality`
  from `parser/parse.py`, and `ingest/confirm.py` uses `build_session_from_extract` from
  `processor/processor.py`. Move those into the app's own modules, then delete the rest with its
  tests, suite green before and after. `inputs/` and `output_training_logs_json/` stay as records (removed on 2026-12-28).
  The retired scripts and `tests/fixtures/invalid/` were already removed in the docs overhaul.

- [ ] **Historical regeneration** — recover the warmup data the rules parser dropped across
      ~121 sessions. Deferred by explicit decision until a working end-to-end version exists.
      Requires Phase 2 (re-runnable extraction). ~$5 at Haiku rates.
- [ ] **Learn from corrections — dynamic few-shot selection.** Replace the fixed examples in the
      worker prompt with ones retrieved per request from this user's own confirmed extractions.
      Specialisation moves out of the prompt and into the example pool, so one prompt serves a
      powerlifter, a calisthenics athlete and a runner without a prompt per vertical.
      Proven technique (11-12% F1 over static prompting); full write-up and sources in
      `extraction-design-principles.md` § Learning from corrections.
      **Needs no new tables** — `raw_inputs`, `extractions.extract`, `corrections` and
      `status = confirmed` from Phase 2 are exactly the corpus it draws on.
      **Gated on having a corpus**, so it comes after Phase 2 has run for a while. Two things to
      get right when building it: a way to exclude a confirmed-but-wrong extraction (a bad example
      teaches the wrong thing), and keeping the hand-written examples as the cold-start fallback.
- [ ] Photo input — new `source_kind`, vision model. Not a new pipeline.
- [ ] Speech input — new `source_kind`, ASR → text → same pipeline.

---

## Branching

Base branch per phase, cut from `dev`. Sub-branch per step, squash-merged to the base. Base
merges to `dev` only when the phase is complete and the suite is green (0 failed, 0 skipped).

---

## ▶ Resume here

### Session 2026-12-28: read this first

- **Live:** 6.0.0 (released 2026-12-26): the exercise library, the picker, custom exercises picked on a
  body, and offline opening.
- **Next:** goals on the Progress tab. Plan and to-do list: `goals-plan.md`. The muscle map, My
  Exercises and the other Progress tiles wait behind it.
- **To do, loose ends:**
  - [ ] Release what's on `dev` (#91, #92, #93) to production.
  - [ ] Close the issues 6.0.0 fixed: #49, #53, #54. Check each against the code first.
  - [ ] Re-check the older open issues: #48, #51, #52, #55, #56, #57, #66.
  - [ ] Schema change `0005`: drop the old `alternatives` names and store key lifts as ids
        (`exercise-library-plan.md`, Resume here). Production data, so it needs its own yes.
- **To do, repo cleanup, its own piece of work:**
  - [ ] Review the repo as it is on `main` and remove or gather the old plans and files. Before a plan
        goes, check that `CHANGELOG.md` covers what it says.
  - [ ] Rewrite `docs/design.html`: every screen and feature of today's app, easy to read, in Apoorva's
        voice. How much to say about AI while it's parked, and whether to add phone screenshots, is
        Apoorva's choice.

### Session 2026-10-22

- **Live:** 5.0.1 (released 2026-10-22): the audit fixes and four live-session fixes (#62 to #65),
  tested on staging. `dev` and `main` match.
- **Next: the exercise library.** Worktree `~/Projects/traininglogs-wave`, branch
  `exercises/library-7-picker`. Start at the "Resume here" in `exercise-library-plan.md` on that
  branch. Its first step still stands: redesign the picker as a mockup, get Apoorva's yes, then
  rebuild. Before more work, merge `dev` into `exercises/library` (it's 54 commits behind). Their
  `CHANGELOG.md` lines become `changelog.d/` fragments (see `changelog.d/README.md`).
- **Changed since 2026-10-13:** `dev` is the default branch. Bug fixes run as one claude.ai project
  thread per issue labelled `ready` (`/traininglogs-agent`). Changelog entries are fragments in
  `changelog.d/`. A release is "say release": Claude prepares it, Apoorva merges and approves prod.
- **Open:** #66 (pages load slowly, its own session, no paid fix). PR #36 is stale and waits on
  Apoorva's yes to close. Issues #48 to #57 are older and need a re-check before any is `ready`.
- **Later:** turn the triage recipe into a `/triage` skill; a bot that opens the release PR (needs
  its own GitHub token); the runner's full GitHub access, which only the skill's rules restrict.

### Session 2026-10-13

- **Live:** 5.0.0 (released 2026-10-11). `dev` has the audit bug fixes on top (outbox no longer
  blocked by a refused session, one bad exercise no longer aborts an extraction, Review screen
  Confirm unsticks, Save Session shows storage errors, bad `extract` bodies return 422). Not yet
  released to `main`.
- **Active work:** the exercise library, plan in `exercise-library-plan.md` on the
  `exercises/library*` branches (worktree `~/Projects/traininglogs-wave`, branch
  `exercises/library-7-picker`). Start at that file's "Resume here". The picker draft is a WIP to
  redesign from a mockup first. Merge `dev` into the library branches before going further.
- **Open bugs:** `audit-bugs.md` ("Resume here" there): #1, #2 and the unverified candidates.
- **Tests on `dev`:** the shared test database on port 5433 carries the library schema, so make a
  private database and set `TEST_DATABASE_URL` for `dev` work. The `.env` and local-setup steps
  are in the `/setup` skill (`.claude/skills/setup/SKILL.md`).
- **Paused:** the user guide (`guide-plan.md` on `docs/guide`), behind the library.
- Finished plans are in `archived/plans/`. `db-redesign-plan.md` and `react-plan.md` stay in the
  root because the schema, the migration guide and `index.css` point to them.

Older sessions below are history; their "next" items are mostly done.

### Session 2026-10-03 (evening) — read this first

- **Phase 6 is done and live.** The app runs on Google Cloud Run (`us-east1`):
  https://traininglogs-875429444117.us-east1.run.app. Infrastructure is Terraform in `infra/`
  (`modules/{project,app}`, `environments/prod/{project,app}`), both layers applied, state in
  `prod-traininglogs-510513-terraform-state`. CI checks code and infra on every change; CD runs
  after CI on `main`, waits for Apoorva's approval in the `prod` GitHub environment, applies the
  app layer and deploys. The first CD run deployed commit `d0f5e74` successfully.
- **Releasing** is merging `dev` into `main` (merge commit, never squash) and approving CD. `main`
  needs no review and allows only merge commits (Apoorva changed both settings).
- **Documentation overhaul done** (`docs-overhaul-plan.md`): README is only what the app does and
  why; `docs/design.html` rewritten outside-in; `CLAUDE.md` is the working rules, including local
  development and the money and data rules; short plain guides in `.claude/`; finished guides in
  `archived/guides/`. 12 retired scripts deleted; `scripts/` is `correction_stats.py`,
  `eval_arms.py`, `eval_ab.py`.
- **Open, not urgent:** retire the markdown CLI and rules parser (see "After end-to-end works");
  the static `docs/index.html` dashboard no longer gets app sessions.
- **Next, by Apoorva's direction:** the insights / user dashboard, then installable on the phone
  (PWA), then a UI with screens (htmx), saved programs from repeat, and accounts via Supabase Auth.
- Apoorva still has to: put the rotated API key into local `.env` (`api-key` is at version 2;
  version 1 is disabled), then measure the per-request delay to the Singapore database. Set the
  $1 budget alert in the billing console.

### Session 2026-10-03 (late) — read this first

- **Phase 5b is on `dev` and pushed.** Release **v3.1.0** is PR #32 (`chore/release-3.1.0` →
  `main`, CI green), blocked only on `main`'s required review: Apoorva merges it in the browser
  (merge commit, not squash), or OKs `gh pr merge 32 --merge --admin`. After it merges, bring
  `dev` up to `main`.
- **Direction changed (Apoorva, 2026-10-03):** per-friend API keys (Phase 5.5 as written) are
  dropped. Next, in order: (1) **deploy** API + `web/` together on Fly — move
  `primary_region` from `sjc` to `sin` (Supabase is `ap-southeast-1`), serve `web/` via
  `StaticFiles`, default the page's API base to its own origin, set secrets incl.
  `ANTHROPIC_WORKSPACE_ID`; (2) **installable PWA** (manifest, icon, iOS meta) so it lives on the
  phone's home screen; (3) after a week of phone use, **rebuild the UI as screens** (Home /
  Review / History / Settings) with **htmx + server-rendered templates** — chosen over React
  for keeping logic in Python; Svelte is the fallback if offline capture becomes central;
  (4) friends later via **Supabase Auth** (magic link / Google). Write these as a plan file
  before starting.
- **Historical data review in progress** on `chore/historical-review` (pushed) — its own plan
  and resume pointer are in `historical-review/plan.md`. Batch 1 applied to prod with approval
  (77 sets' missing quality/RPE/notes, 24 lost warmup sets); batch 2 (prose warmups) awaits
  approval. Backup in `backups/` (gitignored, local only).
- Prod also has: the 9 Starting Strength sessions backfilled (`starting_strength_phase_4`,
  phase 1, weeks 2–4; two dates corrected to 15 and 17 Sep), 4 duplicate pending extractions
  marked `rejected`.
- Found, not fixed: `output_training_logs_json/` holds two generations of the 121 sessions
  (uppercase dir is older and wrong); `eval_arms.py` globs both as its answer key.

### Session 2026-10-02 — read this first, it supersedes parts of the 2026-08-10 notes below

- **Prod is migrated.** With approval, applied `schema.sql` plus four `ADD COLUMN`s it can't
  express (`sessions.notes`, `exercises.tags/modality/movement_pattern` — they exist only inside
  `CREATE TABLE IF NOT EXISTS`, so any older DB misses them; follow-up: add them to
  `schema.sql` as `ALTER`s). Counts unchanged: 121 / 1009 / 2469 / 647. The "Prod schema
  migration — explicitly deferred" section below is now history.
- **Step 5 squash-merged** into `phase-5/confirm-ui` (`d045f3e`), plus `302eaec`: the API key
  is now an `sk-ant-usr…` key that needs `ANTHROPIC_WORKSPACE_ID` (sent as the
  `anthropic-workspace-id` header). Suite 654 green, 0 skipped.
- **`eval_arms.py` gate dropped by decision** — no spend for now. The real-session check stays.
- **Running locally against prod:** API on :8000 (`ALLOWED_ORIGINS=http://localhost:5500`),
  `web/` served on :5500. Logging Apoorva's real sessions is the open item; one orphan
  `raw_inputs` row (`39abe841…`) is from the failed first attempt.
- **Next: Phase 5b (direct editing)**, planned above. Awaiting plan approval, then Step 0.

**Last session: 2026-08-10.** Phase 3 merged and pushed at session start. By the end of the
session: a real extraction bug found and fixed and verified live, `session_id` identity
unified onto content, and **Phase 4 (Write API) is complete.** Six commits, all pushed
(`c32fa76` is the tip).

- `8ef5b45` — **fix:** `SetExtract` never had fields for `rep_quality_assessment` or
  `failure_technique` — every AI-path session since the split pipeline shipped had both
  silently unset. Verified against 3 real live sessions (push/pull/legs) diffed against the
  existing rules-parser JSON — every difference found was the *old* data being wrong, never
  the new extraction.
- `3c2bacd` — **feat:** `POST /inputs`, `GET /extractions/{id}`.
- `8b38995` — **refactor:** `session_id` derived from content, not file path. Building
  `/confirm` surfaced that `ingest.confirm()` structurally required a file path, which the API
  can't provide. Considered keeping two schemes (path for CLI, content for API); decided to
  unify onto one, accepting the real trade that editing a file and rerunning no longer updates
  a session in place — it makes a new one.
- `8e24654` — **feat:** `POST /extractions/{id}/confirm`. Also fixed a real connection-pool
  bug: `_db()` never rolled back before returning a connection to the pool, so a request that
  never explicitly committed (every `GET` endpoint; the early "already exists" return in
  `insert_session()`) leaked its open transaction into the *next*, unrelated request.
- `c32fa76` — **feat:** `POST /extractions/{id}/correct`, fully stateless — settled and built
  in the same session. Client round-trips `extract` between calls; server holds nothing.

**`ANTHROPIC_API_KEY` is now valid** — updated this session, closing the previously-open gap
(Anthropic's own retry/rate-limit branches were only proven by mocked unit test before this
session). Real spend this session: **~$0.21** across 3 live Haiku extractions (the
push/pull/legs verification above). Cumulative project spend not recomputed here.

**`scripts/regen_historical_ai.py`** (built this session) gained `--files`, to target specific
sessions instead of the first N alphabetically — used for the push/pull/legs run above.

**Full 122-file historical regen: deferred, not abandoned.** The 3-file spot-check is strong
evidence the pipeline is ready; explicitly deferred by request to prioritize Phase 4 instead —
the goal is a hosted app with a UI other people can try, and the regen doesn't block that.
`db_regen` currently holds only the 3 test sessions; `output_training_logs_json_v3.0.0/`
(untracked, not gitignored) is scratch output from the same test, not committed.

**646 tests passing, 0 skipped** (started the session at 608), verified stable across two
consecutive full-suite runs (a real gap surfaced mid-session: `session_id` being
content-derived means tests that create sessions must clean up after themselves now, or a
second run collides with the first's own leftover rows — worth remembering for any future
test that calls `confirm()`).

### Start here next session

**Phase 5 — Confirm UI, all five steps done.** Steps 1–4 merged into `phase-5/confirm-ui`
(`c718e78`, `86fac13`, `3dbffb2`, `2ad804c`). Step 5 is built on `phase-5/confirm-ui-5-polish`
(cut from `phase-5/confirm-ui`) but **not yet committed or merged** — commit it, then decide
whether `phase-5/confirm-ui` is ready for `dev`/`main` or needs the two gates below closed
first. Steps 1–4 verified live against the real API on `TEST_DATABASE_URL`; Step 5 (pure
CSS/layout, no API-calling logic touched) was verified with a `fetch`-intercepting Puppeteer
harness instead, by explicit request not to spend money testing something that couldn't have
changed API behavior — canned responses for all four endpoints, driving the real click-through
flow across light/dark × desktop/390px-phone, zero real calls. **A real end-to-end look at Step
5 with actual data is still worth doing** before calling the visual pass done — the mock harness
proves the CSS handles real card shapes correctly, not that it's *pretty*.

**Two gates before this reaches `main`, both already known, neither closed:**
1. **`scripts/eval_arms.py` has not been run** against the date fix (`SHELL_SYSTEM_PROMPT`) or
   the chunking fix (`agent/extraction.py`, `_locate_anchor_lines` → `_locate_anchors`) from
   Step 2's session — both are deliberately deferred by request, ~$0.45 for one pass covering
   both. See the CHANGELOG's "Fixed" entries for what each one does if this is a different
   session picking it back up.
2. **Manual end-to-end check with the real API**, now that all 5 steps exist — extract, correct,
   confirm, and look at the confirmed session on the dashboard, not just in the API response.

**Housekeeping note, not a bug:** live UI testing against `TEST_DATABASE_URL` this session
caused one incidental test failure (`test_api.py::test_exercise_history_not_found`, from a
live-confirmed "Squat" session existing when it ran) that self-resolved via
`test_ingest.py`'s own per-test `TRUNCATE sessions CASCADE`. If a similar one-off failure shows
up after a session of live testing, rerun before assuming it's a regression.

**Mockup reference, still the design spec:** reviewed and approved 2026-08-13, live at
https://claude.ai/code/artifact/e5eb50bd-8f9b-4dc4-91f0-3810b7a39c3c — **only place it exists**
(source file was written to a machine-local session scratchpad that doesn't persist). One
standing correction: the mockup's `.ex-head .tag` (modality, e.g. "barbell") does **not** match
`UserValidationCard`'s real fields — `ExerciseHeader` has no modality/tag, only `number`,
`name`, `goal`, `uncertain_fields`, `failed` (`validation_card_data.py`). The UI renders
`Goal: …` in that slot instead; don't reconstruct the tag from memory of the mockup.

**Phase 5.5 (per-user identity) is next**, gated on the two items above plus the real
end-to-end check — not started.

### Prod schema migration — explicitly deferred, not blocking

Prod still does not have `raw_inputs`, `extractions`, `sessions.extraction_id`,
`extractions.corrections`, or `llm_calls` (Phase 3) — `--parser ai` and Phase 4's endpoints will
fail against `DATABASE_URL` until `src/traininglogs/db/schema.sql` is applied (additive only,
`CREATE TABLE IF NOT EXISTS`/`ADD COLUMN IF NOT EXISTS`, cannot touch an existing row). **User
decision 2026-08-13: deferred on purpose** — the full historical regen this would eventually be
paired with costs real Haiku money, and isn't needed to keep building. Phase 5 runs entirely
against `TEST_DATABASE_URL`, so this isn't a blocker for it. Still requires explicit
same-session approval per `.claude/db-migration.md` whenever it does happen — ask first, show
the statement, never `repopulate_db.py` (it truncates).

### State worth carrying, not re-derived

| Fact | Where |
|---|---|
| Extraction scores **200/200 core** on the two hardest files, warmup 18/18 adjudicated | roadmap § Verification run |
| **`strict: true` must stay off** — it enforces schema property order and truncates output | `providers.py` comment + `tests/test_agent_no_strict_tool_use.py` |
| **B9 prompt caching is dropped**, not deferred — prefix is ~2,100 tokens against a 4,096 minimum | roadmap § Landed |
| Historical JSON is missing ~15% of warmups **and is also the eval answer key**, so the model gets marked wrong for being right | roadmap § Verification run |
| Full regeneration costs ~$6.76 against $3.29 remaining — deferred | roadmap § Landed |
| Six of eight movement-skill conventions are **not applied** by the live prompts | `docs/extraction-conventions.md` |
| Historical sessions keep path-hash ids, null `extraction_id`/`source_file` — re-keying deferred | Phase 2 list above |

### Conventions that cost money to forget

- **Never run a paid eval without a `--dry-run` first.** It shows exactly which calls are
  uncached and spends $0.
- **Verify on Groq first** where the change is structural — it is free. Its per-minute window
  reserves `input + max_tokens`, so expect roughly one worker call per minute, and the provider
  now waits out short limits and fails fast on long ones.
- **A prompt or schema edit re-keys the eval cache.** Batch prompt changes into one measurement
  rather than paying per change.
- Score **core** (exercise/set counts, weights, reps, RPE) as the real signal. **Warmup** counts
  are scored against an answer key that never read `### Warmup Notes` prose — adjudicate those
  against the source file, never against the number.

### Branching

`dev` → cut `phase-3/<topic>`, then `phase-3/<topic>-N-<step>` per step. **Not**
`<topic>/<step>` — git refuses a branch whose name is a directory prefix of another. Squash-merge
each step to the base, regular merge the base to `dev` when green.
