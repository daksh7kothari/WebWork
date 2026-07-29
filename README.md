# WEBWORK

An AI resource allocation system, demoed on **university timetabling**. Feed it rooms, faculty, student sections and courses; it returns a clash-free weekly timetable that maximizes quality under soft preferences.

The allocation itself is solved by **Google OR-Tools CP-SAT** — classical, provable combinatorial optimization. AI sits only on either side of it: an LLM turns typed English into structured constraints going in, and explains the finished plan coming out. The solver never sees a token; the LLM never touches an assignment.

Theme: comic-book newsprint, spider/web motifs, original artwork only.

---

## Running it

Two terminals, from a fresh clone — no config, no Docker, no env file to hand-create.

```bash
# Terminal A — backend
cd backend
pip install fastapi uvicorn ortools sqlalchemy python-dotenv anthropic groq
python -m uvicorn main:app --reload
# → http://localhost:8000
# SQLite auto-creates at backend/webwork.db, seeded from seed.json on first run.
# Delete that file to reset to the seed data.

# Terminal B — frontend
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

Open `localhost:3000`, pick a section from the header, adjust the **Tension** sliders in the sidebar, hit **Spin the web**. Drag a class in the grid to manually override a slot; add a constraint in plain English via the "Type a rule" box.

Health check: `curl http://localhost:8000/api/health` → `{"ok": true}`.

---

## Deploying

**Backend → Render.** `render.yaml` at the repo root is a Blueprint: on
render.com, "New +" → "Blueprint" → point at this repo, and it fills in the
build (`pip install -r backend/requirements.txt`) and start
(`uvicorn main:app --host 0.0.0.0 --port $PORT`) commands and health check
path for you. Fill in `LLM_PROVIDER` / `ANTHROPIC_API_KEY` / `GROQ_API_KEY` in
the service's Environment tab (left blank, the app still runs — the LLM
endpoints just degrade to "assistant unavailable"). SQLite lives on Render's
ephemeral disk, so it reseeds from `seed.json` on every deploy/restart — by
design, not a bug.

**Frontend → Vercel.** Root directory `frontend`. Set
`NEXT_PUBLIC_API=https://<your-render-service>.onrender.com` in Vercel's
Project Settings → Environment Variables — this is a Next.js *public* env var
baked in at build time, so it must be set there (not just in a local `.env`)
before the deploy that should use it, and a redeploy is needed any time the
backend URL changes. Without it, the deployed frontend falls back to
`http://localhost:8000`, which no visitor's browser can reach. See
`frontend/.env.example`.

Render's free tier sleeps after inactivity — the first request after a quiet
period can take 30–50s to wake it up.

---

## Explaining it to a math judge

Lead with the model, not the UI — the judge wants to see the optimization, not the paint job.

### 1. Problem class

University timetabling is **NP-hard** — a constrained assignment problem that combines graph coloring (nobody double-books a room/faculty/section) with bin-packing (rooms have capacity and kind). There's no closed-form solution; the search space is combinatorial in `days × periods × rooms` per course, across every course simultaneously.

### 2. Formulation — [`backend/solver/model.py`](backend/solver/model.py)

**Decision variables**: `x[course, day, period, room]` — one Boolean per (course, slot, room) combination. For a lab, the variable means "the 2-period block starts here." Every variable is 0/1 — this is a pure Boolean/Integer program, no continuous relaxation.

**Hard constraints**, all linear over those Booleans:
- `sum(x[course, ...]) == hours_per_week` — each course is scheduled exactly as many times as required.
- `AtMostOne(vars)` over every `(room, slot)`, `(faculty, slot)`, `(section, slot)` — one constraint primitive that simultaneously encodes no-clash-room, no-clash-faculty, no-clash-section, *and* the lab's 2-period block, because a lab's variable is entered into both slots' lists atomically.
- Room capacity, room kind, and faculty availability are enforced **by construction** — variables that would violate them are never created, so there's nothing left to constrain against.

**Objective**: soft constraints aren't extra constraints — they're linear penalty terms summed into one scalar, each scaled by a user-supplied weight:

```
minimize  Σ weight_k × violation_terms_k
over k ∈ { lunch_break, max_consecutive, compact_section,
           faculty_preference, no_late_labs, room_fit }
```

This is **goal programming**: collapsing a multi-objective problem into a single weighted-sum objective so a standard solver can attack it directly, while guaranteeing the model stays feasible — nothing is ever rejected for being merely undesirable, only for being structurally impossible.

### 3. The non-trivial modeling, if they probe

- **`max_consecutive`** — a sliding window sum over each faculty member's day, with an auxiliary variable capturing the overage past the limit. Avoids a big-M formulation entirely.
- **`compact_section`** — computes each section's daily idle-gap via `AddMaxEquality` / `AddMinEquality` over a sentinel-encoded array (empty periods are engineered so they can never win the max/min), then `gap = span − periods_used`. Non-trivial integer modeling for something that sounds simple ("minimize gaps").
- **Stability term** — after a manual drag-and-drop, re-solves penalize any course that moved from its prior slot, so incremental edits don't reshuffle the whole week. A soft anchor, not a hard pin.

### 4. Solver mechanics

**CP-SAT** fuses SAT-style Boolean propagation with CP-style constraint reasoning and MIP-style cutting planes. It's *anytime*: it finds a feasible solution fast, then keeps improving the objective — visible in the UI as `best_objective` ticking down while "Spinning…" — until it proves optimality or the time budget (`time_limit_s`) expires.

- `status: OPTIMAL` — proven best possible.
- `status: FEASIBLE` — best found so far, no optimality proof yet.
- `status: INFEASIBLE` — only if a **hard** constraint is structurally unsatisfiable (e.g. a faculty member's required hours exceed their available slots); the API returns the specific reason.

### 5. Where the AI sits — and doesn't

The solver is 100% classical operations research. ML/LLM only touch the edges: parsing typed English into structured constraint parameters going in ([`/api/parse-constraint`](backend/app/intelligence/router.py)), and explaining the finished plan's violations going out (`/api/explain`). That separation — deterministic, provable optimization at the core, generative AI only at the natural-language boundary — is the whole pitch for a judge skeptical of "AI-washed" projects.

**Live demo move that sells the math**: drag a Tension slider, hit Spin, and point at the objective value changing — that's a direct, visible manipulation of the weighted-sum coefficients inside the live model, not a canned animation.

---

## Architecture

```
seed.json                    rooms, faculty, sections, courses, default constraints
backend/
├── main.py                  FastAPI app, DB seeding
├── app/
│   ├── models.py            SQLAlchemy tables
│   ├── routes.py            /api/problem, /api/constraints, /api/solve, /api/plans
│   ├── jobs.py               async solve jobs, DB persistence of plans
│   └── intelligence/        LLM constraint parsing + plan explanation
└── solver/                  CP-SAT model, schema, solve() entrypoint — the pinned boundary
frontend/
├── app/                     Next.js page + layout
├── lib/                     types, API client, zustand store
├── components/
│   ├── panels/               Tension / Constraints / Resources / Readout
│   ├── web/                  the timetable grid ("The Web")
│   ├── ui/                   themed primitives (Panel, Button, Slider, Badge, ...)
│   └── intel/                constraint-input + explain-card LLM widgets
└── styles/tokens.css         theme tokens, comic-newsprint effects
```

Solver interface (the one contract everything else is built against):

```python
# backend/solver/run.py
def solve(problem: dict, weights: dict, time_limit_s: int = 20,
          progress_cb=None) -> dict: ...
```

Demo scale: 4 rooms, 6 faculty, 3 sections, 15 courses, 40 slots/week (5 days × 8 periods) — small enough to solve to optimality in seconds, large enough that brute force is hopeless.
