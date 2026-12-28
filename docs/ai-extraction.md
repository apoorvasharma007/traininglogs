# The AI extraction

Everything worth knowing before touching the part of the app that reads a note with AI. The code is in
`src/traininglogs/agent/` and `src/traininglogs/ingest/`; `docs/architecture.md` has its steps.

This file gathers four that were removed on 2026-12-28 and are in git history: `ai-layer-design.md`,
`extraction-design-principles.md`, `docs/extraction-conventions.md` and the evaluation notes in the old
`roadmap.md`. One docstring in `agent/schemas.py` still names the second one: the model is sent that
docstring, so editing it changes the request and makes every cached eval call a new paid one. Fix it
with the next prompt change.

## Where it stands

Parked (Apoorva, 2026-10-28): it's the least used feature and every note costs money. Train doesn't
link to it, and a note can be read but not confirmed: the confirmation card carries exercise names, and
a saved exercise needs an id, so confirming returns 422.

## How it should come back

As voice logging anywhere in the app during a workout: hold to speak a set and the app logs it. It gets
its own design first. Agreed so far:

- The AI never guesses an exercise. A set is logged against the exercise on screen. A spoken exercise
  name goes into the picker's search and you tap the match.
- Still to work out: a search that forgives what speech-to-text mishears, and one sentence that carries
  both an exercise and a set.

If notes come back too, matching names to exercises starts with plain code, not the model. On 17 real
notes, exact matching against the library's names and other names got 42 of 50 exercises. Only what's
left over needs a model call, about $0.001 to $0.003 a note (an estimate), and its answers always count
as things to check. A model calling tools in a loop, or an MCP server, adds cost and failure modes to
what is a lookup. An MCP server earns its place only when the model runs outside the app, like logging
a session by talking to Claude.

## What it costs

A note is two calls plus one per exercise, on Claude Haiku 4.5. Measured on 17 notes read on
2026-10-02: $0.020 on average, $0.040 at most, about 15,000 tokens in and 1,000 out. The exercise calls
are most of it.

## Why it's built this way

- **One call per exercise, not one for the whole note.** Accuracy was a tie on the six test sessions,
  but the single call hit the output limit on two of them and returned broken JSON. Small calls have
  room however long the session is.
- **No parser in front of the model.** One that read the numbers first matched none of 10 real
  exercises, because it needed exact headings. It was deleted.
- **Claude Haiku 4.5, not Groq's free model**, which dropped sets on two sessions without a warning.
  Haiku got every set count right.
- **Checks look for a property of the data, never for one remembered bug.** Every set quotes the line it
  came from and that line has to be in the note; sets have to count 1, 2, 3. A check for "numbers the
  model didn't use" would have flagged 40 of 76 lines in one session, all wrongly, so it wasn't built.
- **A correction comes back as edits, not as a rewritten session**, so a field you didn't mention can't
  change. The rewrite also didn't fit the output limit on a long session.
- **What the model read is never overwritten.** Your changes are kept next to it, which gives a verified
  pair of note and session for free.
- **Prompt caching isn't used.** The repeated part of a request, about 2,100 tokens, is under the 4,096
  the model needs before it caches anything.
- **Known and accepted:** "12.5 x 13 - right did partial range only" can come back as a right-side count.
  No check can catch it; that's what the confirmation card is for.

## What makes an extraction accurate

Gathered 2026-08-04 from published research and teams that do this in production. The code's comments
point here by number.

| # | Finding | Source |
|---|---|---|
| 1 | Renaming one field from `final_choice` to `answer` moved accuracy from **4.5% to 95%**. The model uses field names as search hints — a field called `po_number` gets matched against "PO Number" and "Purchase Order #" in the document. | [Instructor](https://python.useinstructor.com/blog/2024/09/26/bad-schemas-could-break-your-llm-structured-outputs/) |
| 2 | **55% of all changes that improved extraction accuracy were structural flattening** — denormalising a schema "so the model never had to infer a relationship." | [Reducto](https://docs.reducto.ai/extraction/best-practices-extract) |
| 3 | Deeply nested schemas (**4+ levels**) and wide schemas (**50+ fields**) both degrade quality. The model must hold more state while generating, and constraint pressure compounds through nesting. | Reducto |
| 4 | **34% of improvements came from better field descriptions** that made a field's scope explicit. | Reducto |
| 5 | Marking a field **required when the data might be absent forces the model to hallucinate** a value. Use optional/nullable wherever a value may not exist. | Instructor |
| 6 | Few-shot examples improve accuracy by **up to 17%**, and **1–4 well-chosen examples** is often the sweet spot — more is not reliably better. | [multiple](https://learnprompting.org/docs/basics/few_shot) |
| 7 | Breaking extraction into smaller focused calls helps once a schema exceeds roughly **8–10 fields** or has complex interdependencies. | [Structured-output reliability research](https://arxiv.org/html/2605.02363v1) |
| 8 | **Source grounding** — every extracted value carries its location in the source — is the standard way to detect fabrication. Anything that cannot be located in the source text was invented. | [google/langextract](https://github.com/google/langextract) |
| 9 | Chained LLM stages propagate errors: a subtly wrong intermediate "passes through intact, and every downstream agent treats it as fact." Prefer decomposing by **subject** over decomposing by **stage**. | [Error-cascade research](https://arxiv.org/abs/2603.04474v1) |
| 10 | Intrinsic self-correction (a model checking its own work with no external signal) is **not** reliable and often degrades results. Self-correction works when there is an external verifier. | [Huang et al., ICLR 2024](https://arxiv.org/abs/2310.01798) |

What we do about it:

1. Before writing a prompt rule, see if the schema can make it unnecessary.
2. Name a field the way people write it.
3. Flat beats nested. Rebuild the relationship in Python.
4. A field is optional unless it's always there.
5. Say what a field covers in the schema, not in the prompt.
6. Two to four examples, from real notes.
7. The shape the model fills isn't the shape the database stores. Code turns one into the other.
8. Synonyms aren't a prompt problem. The model copies the name as written, and code matches it.

## Ideas for later

- **Learn from your corrections.** For each new note, find the most similar ones you've already
  confirmed and show the model those as examples, instead of the same fixed ones for everybody.
  Published results are 11 to 12% better on similar tasks
  ([one](https://arxiv.org/abs/2508.06504), [two](https://www.nature.com/articles/s44387-025-00062-2)).
  It needs no new table. It does need enough confirmed notes first, a way to leave out one that was
  confirmed wrong, and the fixed examples as the fallback.
- **Try a schema change on Groq first.** It's free, and if a simpler schema helps a weak model most, the
  schema was the problem.
- **Photos and speech** are a new kind of input to the same steps, not a new pipeline.

## Conventions not in the live prompts

These rules were in the first, single-call prompt, deleted on 2026-08-09, and never made it into the
three live ones. Adding them is a paid change to measure. The schema supports every shape below
(`tests/test_movement_skill_conventions.py`), and there are notes to test with
(`tests/fixtures/valid/adhoc_movement_skills_session.md`, `adhoc_calisthenics_rings_session.md`).

| Convention | In the live prompts |
|---|---|
| Ad-hoc sessions leave program, phase and week unset | yes |
| Session-level notes for remarks that belong nowhere else | yes |
| Juggling and skill runs count as reps | **no** |
| Reaction-time drills: milliseconds in notes, never a number field | **no** |
| Static holds as duration | **no** |
| Skill attempts: clean is `full`, failed is `partial` | **no** |
| Ordinary reps of varying quality stay whole, not partial | **no** |
| One RPE for a whole exercise applies to its last set only | **no** |

The last one, word for word:

```
- RPE stated once for a whole exercise rather than per set — e.g. a remarks block after all of an exercise's sets reading "RPE: 6-7" — apply it to the LAST set of that exercise only (take the upper bound if it's a range), and add that set's rpe field to uncertain_fields. If the text explicitly names a different set ("set 3 felt like an 8", "top set RPE 9"), apply it to that named set instead of the last one. Never apply one exercise-level RPE value to every set in the exercise.
```

The others, word for word:

```
Movement-skill conventions (calisthenics, gymnastics rings, juggling, reaction drills, shadow boxing, stretching, kettlebell/dumbbell work) — these apply to any exercise of these kinds, whether the session is part of a formal program (phase/ week given as usual) or unprogrammed:
- If a "Program:" field is stated, always use that instead of inferring. Otherwise, if the session has no program name AND no phase/week, it is an ad-hoc session — leave program, phase, and week all unset (do not invent a program name). If phase and/or week ARE given but no program name is stated, also leave program unset — a session with a phase/week is part of a real program whose name just isn't in this text (it is usually known from context outside the file, e.g. the file's location).
- Skill-practice runs (e.g. juggling): each run or attempt is one set; the count achieved (e.g. catches) is rep_count.full. "3 runs, best 38 catches" with only the best stated → one set with full=38 and a note that it was the best of 3 runs.
- Static holds (L-sit, tuck lever, planche leans, stretches held for time): each hold is one set with duration_seconds. Do not use the StaticHold failure technique for planned holds — it is only for holds performed at failure after an RPE 10 set.
- Timed rounds (shadow boxing, conditioning rounds): each round is one set with duration_seconds; include heart_rate_bpm if stated.
- Reaction-time drills: each drill block is one set. If the block is described by a count of attempts (e.g. "20 taps"), that count is rep_count.full — it is NOT a duration. If the block is described by elapsed time (e.g. "60 second block"), that is duration_seconds. Copy measured reaction times verbatim into that set's notes (e.g. "avg 245ms, best 198ms"). Never put milliseconds into duration_seconds, rep_count, or any numeric field.
- Skill attempts at a specific move (e.g. muscle-up tries, a new transition) are a DIFFERENT thing from ordinary reps of an exercise (dips, pull-ups, push-ups) — only use this rule when the text explicitly frames the set as attempts at a move, using language like "attempts", "tries", or "X clean out of Y". One set per session block: rep_count.full = attempts that were completed cleanly, rep_count.partial = attempts that were tried but not completed. "5 attempts, 2 clean" → full=2, partial=3. Put form detail (which part failed, kip vs strict, band-assisted) in notes. Do NOT apply this to ordinary reps whose quality varied across the set (e.g. "6 reps, depth dropped on the last two") — every completed rep of a normal exercise is rep_count.full regardless of form quality; describe the quality drop-off in notes only, never by moving reps into partial.
```
