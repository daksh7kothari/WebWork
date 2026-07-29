# AGENT 0 — THE CONTRACT

**Every agent reads this file first. Nobody edits it without telling the others.**

This is the only shared surface. If you need something that isn't here, stub it locally and flag it — do not silently invent a new shape.

---

## Project: WEBWORK

An AI resource allocation system, demoed on **university timetabling**. It takes rooms, faculty, student sections and courses, and produces a clash-free weekly timetable that maximises quality under soft preferences.

The solver is OR-Tools CP-SAT. The "AI" is on either side of it: ML estimates parameters going in, an LLM translates rules and explains results coming out. An LLM never does the allocation itself.

**Theme:** comic-book newsprint. Web/spider motifs. Original artwork only — no Marvel assets, logos, characters, or trademarked phrases anywhere in the repo.

**Hard scope limits.** No auth. No user accounts. No roles. No email. No file upload. No Docker. No tests beyond the smoke checks named in each agent file. If you find yourself building infrastructure, stop.

---

## Repo layout and ownership

```
webwork/
├── seed.json                    SHARED — read-only for agents 1,3,4,5
├── backend/
│   ├── main.py                  agent 2
│   ├── app/                     agent 2
│   │   ├── models.py            agent 2
│   │   ├── routes.py            agent 2
│   │   ├── jobs.py              agent 2
│   │   └── intelligence/        agent 5
│   └── solver/                  agent 1  ← nobody else touches
│       ├── model.py
│       ├── schema.py
│       └── run.py
└── frontend/
    ├── app/                     agent 3
    ├── lib/                     agent 3
    ├── components/
    │   ├── panels/              agent 3
    │   ├── web/                 agent 4  ← the grid + visuals
    │   ├── ui/                  agent 4
    │   └── intel/               agent 5
    ├── styles/                  agent 4
    └── tailwind.config.ts       agent 4
```

**Rule: if a file is not in your directory, you may read it but never write it.** If you need a change in someone else's file, write the request into `NOTES.md` at repo root (append-only, one line, prefix with your agent number).

---

## Domain model

Time is a grid: **5 days (0=Mon … 4=Fri) × 8 periods (0–7)**. Period 4 is the lunch slot. A slot is addressed as `(day, period)`. Total 40 slots.

```
Room     id, name, capacity, kind ("lecture"|"lab"), has_projector
Faculty  id, name, dept, max_hours_per_week, unavailable[[day,period],...]
Section  id, name, strength                  # a student batch, e.g. "CSE-3A"
Course   id, code, name, section_id, faculty_id,
         hours_per_week, kind ("lecture"|"lab"), needs_projector
```

A **lab** course occupies **2 consecutive periods** and must land in a `lab` room. A lecture is 1 period.

### Constraints

Each constraint has `kind`, `hard` (bool), `weight` (int, ignored when hard), `params` (object).

| kind | hard by default | params | meaning |
|---|---|---|---|
| `no_clash_room` | yes | — | one class per room per slot |
| `no_clash_faculty` | yes | — | faculty can't be in two places |
| `no_clash_section` | yes | — | a section can't have two classes at once |
| `room_capacity` | yes | — | room capacity ≥ section strength |
| `room_kind` | yes | — | lab courses need lab rooms |
| `lab_block` | yes | — | lab occupies 2 consecutive periods, same day |
| `faculty_unavailable` | yes | `{faculty_id}` | respect the `unavailable` list |
| `lunch_break` | no | `{period: 4}` | keep period 4 free |
| `max_consecutive` | no | `{limit: 3}` | no faculty teaches >3 in a row |
| `compact_section` | no | — | minimise idle gaps in a section's day |
| `faculty_preference` | no | `{faculty_id, prefer:"morning"\|"afternoon"}` | honour preference |
| `no_late_labs` | no | `{after_period: 5}` | don't schedule labs at end of day |

The first seven are always on and always hard — the solver hardcodes them. The rest come from the `constraints` table and are tunable.

**Soft constraints are never enforced. They are penalties.** A soft constraint violation adds `weight × violation_count` to the objective. The solver must always return a plan. `INFEASIBLE` is only acceptable if the hard constraints genuinely cannot be met, and in that case the API returns the reason.

### Objective weights

Sent by the client on every solve. Defaults:

```json
{ "lunch_break": 40, "max_consecutive": 25, "compact_section": 15,
  "faculty_preference": 10, "no_late_labs": 20, "room_fit": 5 }
```

`room_fit` penalises wasting a 120-seat hall on a 30-student section.

---

## Solver interface — the critical boundary

Agent 1 implements exactly this. Agent 2 calls exactly this. Nothing else crosses.

```python
# backend/solver/run.py
def solve(problem: dict, weights: dict, time_limit_s: int = 20,
          progress_cb=None) -> dict: ...
```

`problem` is the shape of `seed.json` plus a `constraints` list. `progress_cb(pct: int, best_objective: int)` is called periodically and may be `None`.

**Return shape — pinned, do not deviate:**

```json
{
  "status": "OPTIMAL" | "FEASIBLE" | "INFEASIBLE",
  "objective": 185,
  "solve_time_s": 4.2,
  "assignments": [
    { "course_id": "c1", "section_id": "s1", "faculty_id": "f1",
      "room_id": "r2", "day": 0, "period": 1, "duration": 1 }
  ],
  "violations": [
    { "kind": "lunch_break", "weight": 40, "count": 2,
      "detail": "CSE-3A has class during lunch on Mon, Thu",
      "refs": ["c3", "c7"] }
  ],
  "kpis": {
    "room_utilisation": 0.71, "faculty_load_spread": 3,
    "section_gap_total": 9, "hard_ok": true
  }
}
```

A lab emits **one** assignment with `duration: 2` starting at `period`.

---

## HTTP API

Base `http://localhost:8000`. Frontend base `http://localhost:3000`. CORS wide open — it's a demo.

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/health` | — | `{ok: true}` |
| GET | `/api/problem` | — | full problem: rooms, faculty, sections, courses, constraints |
| POST | `/api/constraints` | `{kind, hard, weight, params}` | created constraint |
| DELETE | `/api/constraints/{id}` | — | `{ok: true}` |
| POST | `/api/solve` | `{weights, time_limit_s}` | `{job_id}` |
| GET | `/api/solve/{job_id}` | — | `{status, pct, best_objective, plan_id?}` |
| GET | `/api/plans/{plan_id}` | — | the solver return shape above |
| POST | `/api/plans/{plan_id}/move` | `{course_id, day, period, room_id}` | `{ok, conflicts: []}` |

`/api/solve/{job_id}` `status` is one of `queued | running | done | failed`. Frontend polls it every 500ms.

`/move` does **not** re-solve. It validates the hard constraints for that one move and returns any conflicts. This is the manual-override path.

Stretch endpoints owned by agent 5:

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/parse-constraint` | `{text}` | `{kind, hard, weight, params, confidence}` |
| POST | `/api/explain` | `{plan_id, question?}` | `{explanation}` |

---

## Shared TypeScript types

Agent 3 owns `frontend/lib/types.ts` and writes it first, before anything else. Everyone else imports from it.

```ts
export type Slot = { day: number; period: number };
export type Room = { id: string; name: string; capacity: number;
                     kind: "lecture" | "lab"; has_projector: boolean };
export type Faculty = { id: string; name: string; dept: string;
                        max_hours_per_week: number; unavailable: [number, number][] };
export type Section = { id: string; name: string; strength: number };
export type Course = { id: string; code: string; name: string; section_id: string;
                       faculty_id: string; hours_per_week: number;
                       kind: "lecture" | "lab"; needs_projector: boolean };
export type Assignment = { course_id: string; section_id: string; faculty_id: string;
                           room_id: string; day: number; period: number; duration: number };
export type Violation = { kind: string; weight: number; count: number;
                          detail: string; refs: string[] };
export type Plan = { status: string; objective: number; solve_time_s: number;
                     assignments: Assignment[]; violations: Violation[];
                     kpis: Record<string, number | boolean> };
```

---

## Theme tokens

Agent 4 owns the implementation. Everyone uses these names, nobody hardcodes hex.

```
--ink        #14110F   panel borders, body text. Warm black, not pure.
--newsprint  #EDE6D6   page background. Aged pulp — yellower and dirtier than cream.
--web-red    #B31E28   primary. Printed-ink brick red, not fire-engine.
--web-blue   #1D3F8C   secondary. Deep printed cobalt.
--tangle     #E8A317   violations and warnings. The CMYK yellow plate.
--paper-2    #E0D7C3   card fill, one step darker than newsprint.
```

Type roles:
- **Display** — Anton. Uppercase, tight tracking. Headers and caption boxes only.
- **Body** — Inter, 400/500 only.
- **Data** — IBM Plex Mono. Every number, ID, time and grid cell. Mono because timetable columns must align.

**Signature device: misregistration.** Cheap comic printing offsets the colour plates slightly. Every panel gets a hard 3px offset ghost in `--web-red` or `--web-blue` behind a 2px `--ink` border. No blur, no gradient, no soft shadow anywhere in this app.

```css
.panel { border: 2px solid var(--ink); box-shadow: 3px 3px 0 var(--web-red); }
```

**Vocabulary — use these words in the UI, consistently:**

| Concept | UI word |
|---|---|
| solve | Spin |
| the timetable grid | The Web |
| a scheduled class | Thread |
| a constraint violation | Tangle |
| objective weights | Tension |
| KPI dashboard | Readout |

Buttons say what happens: `Spin the web`, and the resulting toast says `Web spun`. Never `Submit`.

---

## Run it

```bash
# terminal A
cd backend && pip install fastapi uvicorn ortools sqlalchemy && python -m uvicorn main:app --reload
# terminal B
cd frontend && npm install && npm run dev
```

Both must start from a fresh clone with no config, no env file, no database setup. SQLite file is created on first run from `seed.json`.

---

## Order of play

Agents 1, 2, 3, 4 start **immediately and simultaneously**. Nobody waits.

- Agent 1 tests against `seed.json` directly, no server needed.
- Agent 2 returns canned fixtures from `/api/plans/*` until agent 1 lands, then swaps in the real call.
- Agents 3 and 4 read `seed.json` from disk and use a fixture plan until agent 2 is up.

The integration moment is when agent 2 imports `solver.run.solve` and agent 3 flips its data source from fixture to `fetch`. If the contract above was respected, that is a two-line change on each side.
