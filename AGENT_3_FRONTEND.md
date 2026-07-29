# AGENT 3 — FRONTEND SHELL AND DATA

Read `AGENT_0_CONTRACT.md` first. You own `frontend/app/`, `frontend/lib/`, and `frontend/components/panels/`.

You do **not** own `frontend/components/web/`, `components/ui/`, `styles/`, or `tailwind.config.ts` — agent 4 owns all visual implementation. You build structure and behaviour; agent 4 makes it look like a comic. Import agent 4's components by name and trust they will exist.

---

## First task, before anything else

Write `frontend/lib/types.ts` by copying the TypeScript block from the contract verbatim, and commit it. Agents 4 and 5 import from it and are blocked until it exists. This takes two minutes. Do it now.

Then scaffold:

```bash
npx create-next-app@latest frontend --ts --tailwind --app --no-src-dir --no-eslint
```

---

## Files you own

```
frontend/
├── app/
│   ├── page.tsx           the single screen — this app has one route
│   └── layout.tsx         font links, providers
├── lib/
│   ├── types.ts           SHARED — write first
│   ├── api.ts             every fetch call, one function per endpoint
│   ├── store.ts           app state
│   └── fixture.ts         a canned Plan so you can build before agent 2 lands
└── components/panels/
    ├── ResourcePanel.tsx   rooms, faculty, sections, courses — read only lists
    ├── ConstraintPanel.tsx list + add + delete constraints
    ├── TensionPanel.tsx    the objective weight sliders
    ├── SpinButton.tsx      solve trigger + progress
    └── ReadoutPanel.tsx    KPIs + the tangle list
```

---

## Layout — one screen, no navigation

```
┌──────────────────────────────────────────────────────────┐
│  WEBWORK          [section selector]        [Spin the web]│
├────────────┬─────────────────────────────────────────────┤
│ Tension    │                                             │
│  sliders   │            THE WEB                          │
│            │      (agent 4's grid — you just             │
│ Constraints│       mount <TheWeb plan={plan} />)         │
│  + add     │                                             │
│            ├─────────────────────────────────────────────┤
│ Resources  │  READOUT: utilisation · spread · gaps       │
│            │  TANGLES: violation list                    │
└────────────┴─────────────────────────────────────────────┘
```

Left rail ~320px fixed, right side fills. No router, no tabs, no modals. Everything visible at once — a judge should understand the whole app in one glance.

---

## State

Keep it in one `useState` object in `page.tsx` or a tiny Zustand store. No Redux, no React Query, no context gymnastics.

```ts
{ problem: Problem | null,
  plan: Plan | null,
  weights: Record<string, number>,
  jobStatus: "idle" | "running" | "done" | "failed",
  jobPct: number,
  selectedSection: string,
  hoveredCourse: string | null }   // agent 4 reads this for the web-line effect
```

`hoveredCourse` is a contract point with agent 4 — lift it here, pass it down with a setter.

---

## API client

`lib/api.ts` — one function per contract endpoint, all returning typed results, `NEXT_PUBLIC_API` defaulting to `http://localhost:8000`.

The solve flow is the only non-trivial one:

```ts
export async function spin(weights, onProgress) {
  const { job_id } = await post("/api/solve", { weights, time_limit_s: 20 });
  while (true) {
    await sleep(500);
    const j = await get(`/api/solve/${job_id}`);
    onProgress(j.pct, j.best_objective);
    if (j.status === "done") return get(`/api/plans/${j.plan_id}`);
    if (j.status === "failed") throw new Error(j.detail ?? "Solve failed");
  }
}
```

Add a poll cap — bail after 120 attempts so a dead backend surfaces an error instead of spinning forever.

**Build against `lib/fixture.ts` from minute one.** Write a plausible `Plan` by hand: fifteen or so assignments across one section, two violations, real KPI numbers. A `USE_FIXTURE` flag at the top of `api.ts` swaps the whole data source. This means you are never blocked on agent 2, and it means you have a guaranteed-working demo path if the backend dies during the presentation. Keep the flag in the final build.

---

## Panels

**TensionPanel** — one labelled slider per weight, 0–100, live value shown in mono. Changing a slider does not auto-solve; it marks the plan stale. Show `Web is stale — spin again` when weights changed since the last solve. This is the demo's best moment: drag `lunch_break` to 100, spin, watch period 4 clear.

**ConstraintPanel** — list active constraints with kind, hard/soft badge, weight. Delete button on each. An add form with a kind dropdown and params. If agent 5 lands, a text input replaces the form.

**ReadoutPanel** — KPIs as big mono numbers with small labels. Below, the tangle list: each violation's `detail` string verbatim from the API, with its weight and count. Clicking a tangle sets `hoveredCourse` to its first `ref` so agent 4's grid highlights it. That click-to-locate is worth building — it turns a list of complaints into a diagnostic tool.

**SpinButton** — disabled while running, shows `pct` and the best objective so far, so the user sees the solver improving in real time rather than staring at a spinner.

---

## Copy rules

Sentence case. Active voice. The button says `Spin the web` and the toast says `Web spun`. Errors say what happened and what to do: `Backend not reachable — is uvicorn running on :8000?` Never `An error occurred`.

The empty state before the first solve is an invitation, not a shrug: `No web yet. Set your tension and spin.`

---

## Definition of done

1. `npm run dev` starts clean from a fresh clone
2. With `USE_FIXTURE = true` and no backend running, the full UI renders with a plausible timetable
3. With the backend up, `Spin the web` runs a real solve, shows live progress, and renders the returned plan
4. Moving a slider marks the plan stale; re-spinning visibly changes the timetable
5. Clicking a tangle highlights the offending class in the grid
6. Nothing in your files sets a colour, font, border or shadow — all visual decisions live in agent 4's tokens and components

Point 6 is what keeps you and agent 4 from fighting over the same lines. Hold it.
