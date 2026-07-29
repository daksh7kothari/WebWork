# AGENT 5 — INTELLIGENCE LAYER

Read `AGENT_0_CONTRACT.md` first. You own `backend/app/intelligence/` and `frontend/components/intel/`.

**Run this agent only if agents 1–4 are green.** This is the layer that makes the project an *AI* system rather than an OR system, so it matters for how the project is judged — but a broken LLM feature is worse than no LLM feature. Everything here degrades gracefully to the manual path agent 3 already built.

---

## Why this exists

The solver is not AI, and you should be honest about that when presenting. The AI is here, on both sides of it:

- **Going in** — a planner types a rule in English and it becomes a formal constraint
- **Coming out** — the solver's output is a wall of numbers, and this turns it into a reason

Those two things are what make the system usable by someone who does not know what a penalty weight is. That is a defensible thesis, and it is much stronger than claiming the LLM does the scheduling.

---

## Part 1 — constraint compiler

`POST /api/parse-constraint` with `{text}`.

The planner types: *"Dr Rao can't teach on Friday afternoons"* or *"keep first years out of the top-floor labs after 4pm"*.

**The model emits data, never code, and never the schedule.** Give it the exact constraint kind table from the contract plus the current roster of faculty, sections and rooms with their IDs, and require a JSON object back:

```json
{ "kind": "faculty_unavailable", "hard": true, "weight": 0,
  "params": { "faculty_id": "f3", "slots": [[4,4],[4,5],[4,6],[4,7]] },
  "confidence": 0.9,
  "restated": "Dr Rao is unavailable Friday periods 4 to 7" }
```

Then **validate it in Python before it touches the DB**: kind must be in the known set, every ID must exist, days 0–4, periods 0–7. If validation fails, return the error to the UI rather than persisting garbage.

`restated` is not optional. Show it back to the user for confirmation before saving. A misread constraint that silently changes the timetable is worse than no parsing at all, and the confirm step costs one line of UI.

If `confidence < 0.7`, the UI should pre-fill the manual form instead of auto-saving.

Use the Anthropic API. Set the model to `claude-sonnet-4-6`. Put the key in `backend/.env` and add it to `.gitignore` — that is the only env var in this project.

## Part 2 — explanation

`POST /api/explain` with `{plan_id, question?}`.

Send the model the plan's violations, KPIs, weights, and a compact rendering of the timetable. Ask for two or three sentences in plain language, naming real sections and faculty.

Without a question, answer the default: *why does this plan look like this?* With one — *"why is CS305 on Friday evening?"* — answer that specifically, grounded in which constraints were binding.

The prompt must forbid inventing constraints that are not in the input. Ground every claim in a violation or a rule that was actually passed in.

## Part 3 — preference learning (only if there is time left)

Agent 2 logs every manual override to a `moves` table. Read them, and infer which soft constraint the planner keeps overriding.

You do not need inverse optimisation for this. Counting is enough: if six of the last ten moves pushed classes out of period 7, propose raising `no_late_labs`. Surface it as a suggestion the user accepts, never an automatic change:

> `You've moved 6 classes out of late slots. Raise late-slot tension to 60?`

A system that visibly learns from the user is the most memorable thing here, and the naive version of it takes twenty minutes.

---

## Frontend

`components/intel/` — two small pieces agent 3 mounts:

- `ConstraintInput.tsx` — a text field above agent 3's manual constraint form. Submit, show `restated` with confirm/cancel, then call agent 3's existing add-constraint function. It's a shortcut into the manual path, not a replacement for it.
- `ExplainCard.tsx` — a panel under the readout with the default explanation and a follow-up question box.

Both must be removable in one line. If the API key is missing or the call fails, render nothing and log to console — never block the main UI or show an error banner. The demo has to survive a dead network.

---

## Definition of done

1. Typing *"no classes during lunch for CSE-3A"* produces a valid `lunch_break` constraint that visibly changes the next solve
2. A nonsense input returns a validation error instead of writing junk to the DB
3. `/api/explain` returns something a non-technical person understands, naming real entities
4. Every LLM call has a timeout and a failure path that leaves the app fully usable
5. Removing `ANTHROPIC_API_KEY` degrades the app to the manual flow with no crash

Test point 5 before you finish. It is the one that will actually happen during the demo.
