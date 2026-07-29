"use client";

import { useState, type FormEvent } from "react";
import { Panel, CaptionBox, Badge, Button } from "@/components/ui";
import { useWebStore } from "@/lib/store";
import type { Faculty } from "@/lib/types";

// Only the five tunable soft-constraint kinds live in the constraints table —
// the other seven from AGENT_0_CONTRACT.md are hardcoded in the solver.
const TUNABLE_KINDS = [
  "lunch_break",
  "max_consecutive",
  "compact_section",
  "faculty_preference",
  "no_late_labs",
] as const;

const DEFAULT_WEIGHT: Record<string, number> = {
  lunch_break: 40,
  max_consecutive: 25,
  compact_section: 15,
  faculty_preference: 10,
  no_late_labs: 20,
};

function humanize(kind: string) {
  return kind.replace(/_/g, " ");
}

function defaultParams(kind: string, faculty: Faculty[]): Record<string, unknown> {
  switch (kind) {
    case "lunch_break":
      return { period: 4 };
    case "max_consecutive":
      return { limit: 3 };
    case "no_late_labs":
      return { after_period: 5 };
    case "faculty_preference":
      return { faculty_id: faculty[0]?.id ?? "", prefer: "morning" };
    default:
      return {};
  }
}

export function ConstraintPanel() {
  const problem = useWebStore((s) => s.problem);
  const addConstraint = useWebStore((s) => s.addConstraint);
  const removeConstraint = useWebStore((s) => s.removeConstraint);
  const faculty = problem?.faculty ?? [];

  const [kind, setKind] = useState<string>(TUNABLE_KINDS[0]);
  const [hard, setHard] = useState(false);
  const [weight, setWeight] = useState(DEFAULT_WEIGHT[TUNABLE_KINDS[0]]);
  const [params, setParams] = useState<Record<string, unknown>>(
    defaultParams(TUNABLE_KINDS[0], faculty)
  );
  const [busy, setBusy] = useState(false);

  function pickKind(next: string) {
    setKind(next);
    setWeight(DEFAULT_WEIGHT[next] ?? 10);
    setParams(defaultParams(next, faculty));
  }

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await addConstraint({ kind, hard, weight, params });
    } finally {
      setBusy(false);
    }
  }

  const constraints = problem?.constraints ?? [];

  return (
    <Panel ghost="red" className="constraint-panel">
      <CaptionBox>Constraints</CaptionBox>

      <ul className="constraint-panel__list flex flex-col gap-2 mb-4">
        {constraints.length === 0 && (
          <li className="font-mono text-xs uppercase tracking-wide text-ink/50">
            No constraints yet.
          </li>
        )}
        {constraints.map((c) => (
          <li
            key={c.id}
            className="constraint-panel__row flex items-center justify-between gap-2 border-2 border-ink bg-newsprint px-3 py-2"
          >
            <span className="flex flex-wrap items-center gap-2">
              <span className="font-body text-sm text-ink">{humanize(c.kind)}</span>
              <Badge tone={c.hard ? "hard" : "soft"}>{c.hard ? "hard" : "soft"}</Badge>
              <span className="font-mono text-xs text-ink/70">wt {c.weight}</span>
            </span>
            <Button
              onClick={() => removeConstraint(c.id)}
              className="!px-2 !py-1 !text-[11px] !shadow-[2px_2px_0_var(--ink)]"
            >
              Remove
            </Button>
          </li>
        ))}
      </ul>

      <form onSubmit={handleAdd} className="constraint-panel__form flex flex-col gap-3 border-t-2 border-dashed border-ink/30 pt-4">
        <span className="font-display text-xs uppercase tracking-tight text-ink/60">
          Build one manually
        </span>

        <label className="flex flex-col gap-1">
          Kind
          <select value={kind} onChange={(e) => pickKind(e.target.value)}>
            {TUNABLE_KINDS.map((k) => (
              <option key={k} value={k}>
                {humanize(k)}
              </option>
            ))}
          </select>
        </label>

        {kind === "lunch_break" && (
          <label className="flex flex-col gap-1">
            Period
            <input
              type="number"
              min={0}
              max={7}
              value={Number(params.period ?? 4)}
              onChange={(e) => setParams({ period: Number(e.target.value) })}
            />
          </label>
        )}
        {kind === "max_consecutive" && (
          <label className="flex flex-col gap-1">
            Limit
            <input
              type="number"
              min={1}
              max={8}
              value={Number(params.limit ?? 3)}
              onChange={(e) => setParams({ limit: Number(e.target.value) })}
            />
          </label>
        )}
        {kind === "no_late_labs" && (
          <label className="flex flex-col gap-1">
            After period
            <input
              type="number"
              min={0}
              max={7}
              value={Number(params.after_period ?? 5)}
              onChange={(e) => setParams({ after_period: Number(e.target.value) })}
            />
          </label>
        )}
        {kind === "faculty_preference" && (
          <div className="flex gap-2">
            <label className="flex flex-1 flex-col gap-1">
              Faculty
              <select
                value={String(params.faculty_id ?? "")}
                onChange={(e) => setParams({ ...params, faculty_id: e.target.value })}
              >
                {faculty.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-1 flex-col gap-1">
              Prefers
              <select
                value={String(params.prefer ?? "morning")}
                onChange={(e) => setParams({ ...params, prefer: e.target.value })}
              >
                <option value="morning">Morning</option>
                <option value="afternoon">Afternoon</option>
              </select>
            </label>
          </div>
        )}

        <div className="flex items-end gap-3">
          <label className="flex flex-1 flex-col gap-1">
            Weight
            <input
              type="number"
              min={0}
              max={100}
              value={weight}
              onChange={(e) => setWeight(Number(e.target.value))}
            />
          </label>
          <label className="flex items-center gap-2 pb-2">
            <input type="checkbox" checked={hard} onChange={(e) => setHard(e.target.checked)} />
            Hard
          </label>
        </div>

        <Button type="submit" disabled={busy} className="self-start">
          Add constraint
        </Button>
      </form>
    </Panel>
  );
}
