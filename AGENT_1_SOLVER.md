# AGENT 1 — SOLVER CORE

Read `AGENT_0_CONTRACT.md` first. You own `backend/solver/` and nothing else.

You are the highest-risk agent. If you fail, the project has no product. Everything else is a shell around what you build. Start now, do not wait for anyone.

---

## Mission

Turn a timetabling problem into a CP-SAT model, solve it under a time limit, and return the pinned JSON shape from the contract. Pure Python. No FastAPI, no SQLAlchemy, no HTTP, no imports from `backend/app/`.

## Files you own

```
backend/solver/
├── schema.py     dataclasses + validation for problem input
├── model.py      builds the CP-SAT model
└── run.py        solve() entrypoint + CLI for standalone testing
```

## Dependency

```bash
pip install ortools
```

---

## Build order — do these in sequence, commit after each

**Step 1 — hard constraints only, no objective.** Get a clash-free timetable out. Variables:

```python
# x[course, day, period, room] is a BoolVar
# For a lab (duration 2), the var means "starts at this period"
```

Post the six always-on hard rules: each course scheduled exactly `hours_per_week` times, no room/faculty/section clash, room capacity, room kind, lab blocks of 2 consecutive periods on the same day. Ban lab starts at `period == 7` since they'd overflow the day.

For clashes, the cleanest formulation is `AddAtMostOne` over the set of bools that would occupy the same (resource, slot). Build a dict from `(resource_id, day, period) -> [BoolVar]`, then one `AddAtMostOne` per key. For labs, a start at period `p` occupies both `p` and `p+1` — register the same bool under both keys.

**Do not use `NewOptionalIntervalVar` here.** Discrete slot grids are simpler and faster with plain booleans; intervals are for continuous time.

Verify: run it, print the grid, confirm no cell has two things in it. If this works you have a demoable product.

**Step 2 — soft constraints as penalties.** Every soft rule gets an integer penalty variable, and the objective is the weighted sum:

```python
model.Minimize(sum(weights[k] * penalty[k] for k in penalties))
```

Implement in this order — each one you land makes the demo better, and you can stop at any point:

- `lunch_break` — count assignments where `period == 4`
- `no_late_labs` — count lab starts where `period > params.after_period`
- `max_consecutive` — for each faculty and day, for every window of `limit+1` consecutive periods, add a penalty var `≥ sum(window) - limit`
- `faculty_preference` — count assignments on the wrong half of the day
- `room_fit` — `sum over assignments of (room.capacity - section.strength)`, precomputed as a constant per (course, room) pair, so it costs nothing at solve time
- `compact_section` — hardest, do last. For each section and day, penalty = `(last_period_used - first_period_used + 1) - periods_used`. Needs `AddMaxEquality` / `AddMinEquality` over the occupied periods with an "empty day" guard

**Step 3 — reporting.** After solving, walk the solution and build `violations[]` with a human-readable `detail` string naming the actual section, faculty or day. `"CSE-3A has class during lunch on Mon, Thu"` — not `"lunch_break: 2"`. The frontend shows these verbatim and it is the difference between a demo that lands and one that doesn't.

Compute `kpis`: `room_utilisation` = used slots / (rooms × 40), `faculty_load_spread` = max load − min load, `section_gap_total` = the compact_section penalty, `hard_ok` = true.

---

## Requirements that are easy to miss

**Always return a plan.** Set `solver.parameters.max_time_in_seconds = time_limit_s` and take the incumbent. `FEASIBLE` is a success, not a failure. Only return `INFEASIBLE` when the hard constraints genuinely conflict, and when you do, include a `detail` explaining which resource is oversubscribed — count required hours per faculty and per section against 40 slots and report the one that overflows.

**Determinism.** Set `solver.parameters.random_seed = 42` and `num_search_workers = 8`. The same input must give the same timetable every run, or the demo will change under you mid-presentation.

**Progress callback.** Subclass `cp_model.CpSolverSolutionCallback`, and on each improved solution call `progress_cb(pct, best_objective)` where `pct` is elapsed/limit as an integer. Wrap in a null check — `progress_cb` may be `None`.

**Never mutate the input dict.** Agent 2 passes a live object.

---

## Standalone test — this is your definition of done

`run.py` must work as a CLI with no server running:

```bash
cd backend && python -m solver.run ../seed.json --time-limit 20
```

It prints the JSON result and an ASCII grid per section:

```
CSE-3A          P0      P1      P2      P3      P4      P5      P6      P7
Mon             CS201   CS201   MA101   --      --      PH102   --      --
Tue             ...
```

Acceptance:
1. Runs clean on `seed.json` in under 20 seconds
2. Zero hard violations — verify by scanning the grid for duplicate (room, slot), (faculty, slot), (section, slot)
3. Every course appears exactly `hours_per_week` times
4. Every lab appears as consecutive pairs in a lab room
5. Raising `weights.lunch_break` from 40 to 500 visibly empties period 4
6. Return dict validates against the contract shape — key names exact, no extras

Point 5 is the one to check carefully. If the weights don't change the output, the objective isn't wired up and the whole "tune the tension" demo is dead.

---

## If you finish early

Add `stability`: an optional `previous_assignments` key in `problem`. When present, add a penalty for every course that moved from its previous slot, weighted at 30. This makes re-solves after a manual edit stop churning the entire timetable, and it is the single most impressive thing you can show a judge who has seen a scheduling demo before.

Do not start this until steps 1–3 are committed and passing.
