# WEBWORK — Technical Overview

An AI resource-allocation system demoed on university timetabling. It takes rooms,
faculty, student sections, and courses, and produces a clash-free weekly timetable
that maximizes quality under soft preferences — then lets a planner tune those
preferences and re-solve in seconds.

The one-line architecture: **the solver does the allocation, the LLM never does.**
Machine-checkable optimization (OR-Tools CP-SAT) sits in the middle; an LLM
(Claude) sits on either side of it, translating plain-English rules into formal
constraints going in, and explaining results in plain English coming out.

```
Browser (Next.js)  <-- HTTP/JSON -->  FastAPI (Python)  -->  CP-SAT solver (OR-Tools)
                                          |
                                          +-- SQLite (single file, seeded from seed.json)
                                          |
                                          +-- Claude (constraint parsing + explanations)
```

---

## 1. The solver — OR-Tools CP-SAT (`backend/solver/`)

This is the part that actually schedules classes. Everything else in the repo
exists to feed it input and present its output.

**Why CP-SAT and not a heuristic/greedy algorithm.** Timetabling is a constraint
satisfaction problem with a genuinely combinatorial search space (which course
goes in which room, on which day, at which period, taught by which faculty —
all simultaneously, all with hard mutual-exclusion rules). A greedy or
heuristic scheduler can paint itself into a corner and produce an
infeasible-looking mess with no way to recover. A CP-SAT solver explores the
whole feasible space systematically, backed by a real proof of optimality (or
a best-effort bound within a time limit), and *guarantees* every hard rule is
respected in whatever it returns.

**Model shape.** Time is a fixed grid: 5 days × 8 periods = 40 slots. The core
decision variable is

```
x[(course_id, day, period, room_id)] : BoolVar
```

For a lecture, `x` being true means "this course meets in this room at this
exact slot." For a lab (which needs 2 consecutive periods), the same variable
means "the 2-period block *starts* at this period" — the second period is
handled by registering that same boolean under both slots' occupancy records,
so a lab is one atomic decision, not two linked ones.

**Hard constraints (always on, never violated):**
- One class per room per slot, one class per faculty per slot, one class per
  section per slot — each implemented as a single `AddAtMostOne` over the set
  of booleans that would occupy that (resource, day, period) triple.
- Room capacity ≥ section size, and room kind matches course kind (lecture/lab)
  — enforced *by construction*: a `(course, room)` pair that fails either check
  simply never gets a variable created for it, so the solver can't choose it.
- Faculty unavailability — same trick: no variable is created for a
  `(day, period)` the faculty listed as unavailable.
- Lab blocks are 2 consecutive periods in a lab room, same day — free
  consequence of the "one variable = one atomic block" design above.
- A lab can't start at the last period of the day (would spill off the grid)
  — again, that variable is just never created.
- Every course is scheduled exactly its required weekly hours (a lecture's
  hour count is its variable count; a lab's hour count is 2× its block count).

**Soft constraints (penalties in a weighted objective, never enforced):**
`lunch_break`, `no_late_labs`, `max_consecutive`, `faculty_preference`,
`room_fit`, `compact_section`. Each becomes a linear penalty term; the solver
minimizes `Σ weight[kind] × violation_count[kind]`. The trickiest one,
`compact_section` (minimize idle gaps inside a section's teaching day), uses
`AddMaxEquality`/`AddMinEquality` over a sentinel-encoded occupancy array to
find each day's first/last used period without an explicit search loop.

**Determinism.** A subtlety worth calling out: CP-SAT's parallel portfolio
search (`num_search_workers=8`) is *not* deterministic on a fixed
`random_seed` alone — independent worker threads race on wall-clock timing, so
identical input could return different (equally-optimal) timetables on
different runs. Fixed with `solver.parameters.interleave_search = True`, which
makes the 8-worker search proceed in lockstep instead of racing. Same input →
byte-identical output, every time — required so the demo timetable doesn't
change under a presenter mid-talk, and so re-solving with unchanged inputs
doesn't look like a bug.

**Reporting.** After solving, the raw assignment list is walked in plain
Python to build two things the CP-SAT variables don't naturally give you:
- `violations[]` — one human-readable entry per (kind, affected
  section/faculty), e.g. *"CSE-3A has class during lunch on Mon, Thu"* rather
  than a bare penalty number.
- `kpis` — room utilization, faculty load spread, total idle-gap count, and a
  hard-constraints-satisfied flag.

**Stability (optional).** If the caller passes a `previous_assignments` list
(the last solve's output), a fixed-weight penalty discourages any course from
moving off its previous `(day, period)`. A re-solve after a small weight tweak
then only moves the classes that actually *have* to move to satisfy the new
tension — verified end to end: tweaking one weight after seeding a previous
plan moved exactly the courses that were forced to move, and left everything
else untouched.

**Interface.** One function is the entire contract with the rest of the
system: `solve(problem: dict, weights: dict, time_limit_s=20, progress_cb=None) -> dict`.
Pure Python, no HTTP, no database — testable standalone from the CLI
(`python -m solver.run seed.json`), which is also how it was built and
verified independently of the API layer ever existing.

---

## 2. Backend API (`backend/`)

**FastAPI** (0.109) as the HTTP layer, **SQLAlchemy** (2.0, sync ORM) over a
single **SQLite** file (`webwork.db`) as storage. Deliberately the simplest
possible persistence — no migrations framework, no connection pooling
concerns; the DB is dropped and reseeded from `seed.json` on first boot if
empty and otherwise left alone.

**Solve is asynchronous but not queued externally.** `POST /api/solve`
returns a `job_id` immediately and kicks the actual solve off as a FastAPI
`BackgroundTasks` job against a module-level in-memory dict (`JOBS`) — no
Redis, no Celery, no message broker. `GET /api/solve/{job_id}` is polled by
the frontend every 500ms and reflects `queued → running → done/failed`, with
live `pct`/`best_objective` fed by the solver's own progress callback. This is
the right amount of infrastructure for a single-process demo; a job dict dies
on process restart, which is an accepted tradeoff (stated up front, not
something anyone tripped over later).

**The manual-override path is intentionally not a re-solve.**
`POST /api/plans/{id}/move` checks *only* the hard constraints for the one
class being dragged (room capacity, room kind, lab-block validity, and clashes
against the rest of that specific plan) and applies the move regardless of
conflicts, returning what it found — because forcing a full re-solve on every
drag would fight the planner's manual intent and be needlessly slow for a
single-cell edit.

**Everything the frontend can read is derivable from `seed.json`'s shape.**
`build_problem()` reads the live DB back into exactly the JSON shape the
solver expects (rooms, faculty, sections, courses, constraints) — so the
solver's input contract and the seed file's shape are the same shape, by
construction, everywhere.

---

## 3. Frontend (`frontend/`)

**Next.js 16 / React 19 (App Router), Zustand for state, Tailwind v4** (the
CSS-first variant — no `tailwind.config.ts` theme block; the real theme lives
in `styles/tokens.css` as an `@theme inline` block, since v4 doesn't read JS
config for design tokens the way v3 did).

**One global store (`lib/store.ts`)** holds `problem`, `plan`, `weights`,
solve-job status, and UI selection state, with actions (`spin`, `addConstraint`,
`movePlan`, …) that call a thin `lib/api.ts` wrapper around the FastAPI
endpoints. `spin()` posts the current weights, then polls the job status
endpoint on the same 500ms cadence the backend expects, updating a progress
bar from the solver's own live objective value as it improves.

**A fixture path is a first-class feature, not a hack.** `USE_FIXTURE` in
`lib/api.ts` swaps every API call for a canned static plan with zero network
calls — kept permanently as the fallback if the backend process dies
mid-demo, not deleted once the real integration landed.

**The timetable grid (`components/web/TheWeb.tsx`)** is a custom absolutely-
positioned grid (not a table), supporting drag-to-move (calling the
`/move` hard-constraint-check endpoint), hover highlighting of related classes
(same faculty / same room), and a flash animation when a move is rejected.

**The natural-language constraint assistant** (`components/intel/`) is a
self-contained widget: a floating corner button opens a small chat-style
panel wrapping a POST to `/api/parse-constraint`. It never writes anything
directly — a low-confidence or ambiguous parse is shown to the planner as a
plain-English restatement (*"this will keep Dr Rao off Friday afternoons"*)
for explicit confirmation before it's added through the same code path as a
manually-built constraint.

---

## 4. The LLM layer (`backend/app/intelligence/`)

Two narrow, single-purpose uses of an LLM, both **advisory, never
authoritative**. The provider is a runtime choice, not a code branch: set
`LLM_PROVIDER=anthropic` (via the `anthropic` SDK, model `claude-sonnet-4-6`)
or `LLM_PROVIDER=groq` (via the `groq` SDK, model `llama-3.3-70b-versatile`)
in `backend/.env`, alongside the matching `ANTHROPIC_API_KEY` or
`GROQ_API_KEY`. Both endpoints call the same provider-agnostic
`llm.complete_json` / `llm.complete_text` helpers.

- **`parse-constraint`**: turns a sentence like *"Dr Rao can't teach Friday
  afternoons"* into a structured `{kind, hard, weight, params, confidence}`
  object. The model is given the actual roster (real faculty/section/room/
  course IDs) so it can't invent one, and its own output is re-validated
  server-side against a fixed schema per constraint kind before it's ever
  shown to the user — a hallucinated kind, an out-of-range period, or an
  unknown faculty ID is rejected, not silently coerced.
- **`explain`**: given a solved plan's actual violations, weights, and KPIs
  (rendered as text, not paraphrased from memory), asks the model for a 2-3
  sentence plain-language explanation, explicitly instructed to ground every
  claim in the supplied data and use the app's own vocabulary ("tension",
  "tangle") instead of optimization jargon.

**Fails closed, not open.** `llm.get_client()` returns `None` for any
failure mode — package not installed, no API key, bad key, no credit,
network error — and every caller treats `None`/an exception as "the assistant
is unavailable," degrading to the manual form rather than crashing the
request. The LLM is additive UX, never a dependency the rest of the app needs
to function.

---

## 5. Theming

A "comic-book newsprint" design system: a fixed token set
(`--ink`, `--newsprint`, `--web-red`, `--web-blue`, `--tangle`, `--paper-2`)
plus a signature visual device — every panel gets a **hard, unblurred 3px
color offset** behind a 2px ink border (`box-shadow: 3px 3px 0 var(--web-red)`),
imitating cheap misregistered comic-printing plates. No blur, no gradients,
no soft shadows anywhere, by rule. Three type roles: **Anton** for display/
headers, **Inter** for body text, **IBM Plex Mono** for every number, ID, and
grid cell (mono specifically so timetable columns stay aligned). The app's
own vocabulary is enforced in the UI copy — "Spin" not "Solve", "The Web" not
"the grid", "Tangle" not "violation", "Tension" not "objective weight."

---

## 6. End-to-end data flow (the "spin" path)

1. Planner drags a weight slider or types a rule → `weights` in the Zustand
   store updates locally, nothing hits the network yet.
2. Planner clicks **Spin the web** → `POST /api/solve {weights, time_limit_s}`
   → FastAPI hands a `job_id` back immediately and schedules a background
   task.
3. Background task calls `solver.run.solve()` directly, in-process — no
   network hop between the API and the solver, since they're the same Python
   process. The solver builds a fresh CP-SAT model from the current DB state
   and weights, solves under the time limit, and returns the pinned result
   shape.
4. The frontend polls `/api/solve/{job_id}` every 500ms; each CP-SAT
   *improved* solution (not just the final one) pushes a live progress
   percentage and best-objective-so-far through the solver's callback into
   the job dict, so the progress bar reflects real search progress, not a
   fake timer.
5. On completion the plan is persisted to SQLite and the frontend fetches
   `GET /api/plans/{plan_id}`, rendering the grid, the violations list, and
   the KPI readout directly from the solver's own output — nothing in
   between reshapes or reinterprets it.
