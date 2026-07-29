# AGENT 2 — API AND DATA

Read `AGENT_0_CONTRACT.md` first. You own `backend/main.py` and `backend/app/`. You do not touch `backend/solver/` — agent 1 owns it.

You are the integration point. Two agents are blocked on your endpoints, so **ship stub endpoints that return fixture data within the first 30 minutes**, then make them real. A working fake unblocks two people; a perfect real thing that lands late blocks them for hours.

---

## Files you own

```
backend/
├── main.py               app factory, CORS, startup seed
└── app/
    ├── models.py         SQLAlchemy tables
    ├── db.py             engine + session
    ├── routes.py         every endpoint in the contract
    ├── jobs.py           in-memory job store + background solve
    └── fixtures.py       canned plan for stubbing, delete when agent 1 lands
```

```bash
pip install fastapi uvicorn sqlalchemy ortools
```

---

## Step 1 — stubs first (30 minutes, do this before anything else)

Every endpoint in the contract, returning hardcoded data of the correct shape. `/api/problem` reads `seed.json` off disk and returns it. `/api/solve` returns a fake job id. `/api/solve/{id}` returns `running` twice then `done`. `/api/plans/{id}` returns a handwritten plan from `fixtures.py` with three or four assignments and one violation.

CORS wide open:

```python
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])
```

Commit and tell agents 3 and 4. They are now unblocked. Now go build it properly.

---

## Step 2 — database

SQLite, file at `backend/webwork.db`, created on startup. On boot: if the DB is empty, load `seed.json` into it. If it exists, leave it alone. One-line reset: delete the file.

Tables map 1:1 to the contract's domain model, plus:

```
constraints  id, kind, hard, weight, params (JSON string)
plans        id, status, objective, solve_time_s, weights (JSON),
             kpis (JSON), violations (JSON), created_at
assignments  id, plan_id, course_id, section_id, faculty_id,
             room_id, day, period, duration
```

Store `unavailable` and `params` as JSON text columns. You have hours, not days — do not build a normalised constraint parameter schema.

Seed the `constraints` table with the five default soft constraints from the contract table so the UI has something to show on first load.

---

## Step 3 — the solve job

Solves take 5–20 seconds. They cannot block the request thread.

Keep it dead simple — no Celery, no Redis:

```python
JOBS: dict[str, dict] = {}   # module-level

@router.post("/api/solve")
def start_solve(body: SolveRequest, bg: BackgroundTasks):
    job_id = uuid4().hex[:8]
    JOBS[job_id] = {"status": "queued", "pct": 0, "best_objective": None, "plan_id": None}
    bg.add_task(_run_solve, job_id, body.weights, body.time_limit_s)
    return {"job_id": job_id}
```

`_run_solve` builds the problem dict from the DB, calls `solver.run.solve(...)` with a `progress_cb` that writes into `JOBS[job_id]`, persists the resulting plan and assignments, and sets `status: "done"` with the `plan_id`. Wrap the whole thing in try/except and set `status: "failed"` with the message on error — a crashed background task that silently never completes is the worst failure mode for a demo, because the UI just spins.

Jobs live in memory and die on restart. That is fine.

---

## Step 4 — the move endpoint

`POST /api/plans/{plan_id}/move` handles manual drag-and-drop overrides. It does **not** re-solve.

Take `{course_id, day, period, room_id}`, update that assignment in place, then check only the hard rules against the other assignments in the same plan: room clash, faculty clash, section clash, capacity, room kind, and for a lab that `period + 1` is also free and `period < 7`.

```json
{ "ok": false,
  "conflicts": [ {"kind": "no_clash_faculty", "detail": "Dr Rao already teaches CS305 at Mon P2"} ] }
```

**Apply the move even when it conflicts**, and return the conflicts so the UI can show it in red. A planner overriding the machine is the entire point of the feature — do not block them. This is what makes the app a tool rather than a black box.

Log every move to a `moves` table with a timestamp. Agent 5 uses it for preference learning, and even if nobody gets to that, "the system records what you overrode" is a good line in a demo.

---

## Integration with agent 1

When agent 1 commits, replace the fixture call with the real one. That is the whole integration:

```python
from solver.run import solve
result = solve(problem, weights, time_limit_s, progress_cb=cb)
```

Build `problem` as exactly the shape of `seed.json` plus a `constraints` key. Do not invent a different internal representation and translate — if you find yourself writing a mapping layer, you have diverged from the contract and should fix your DB read instead.

If agent 1 is late, ship with fixtures. A demo with a canned timetable beats a demo that doesn't start.

---

## Definition of done

1. `python -m uvicorn main:app --reload` starts from a fresh clone, no config, no env file
2. `curl localhost:8000/api/problem` returns the full seed data
3. `curl -X POST localhost:8000/api/solve -d '{"weights":{},"time_limit_s":10}' -H 'Content-Type: application/json'` returns a job id, and polling it reaches `done` with a `plan_id`
4. `curl localhost:8000/api/plans/{id}` returns a plan matching the contract shape exactly
5. Deleting `webwork.db` and restarting rebuilds it silently from `seed.json`
6. A failing solve sets `status: "failed"` with a readable message rather than hanging on `running` forever

Point 6 costs five minutes and will save your demo.
