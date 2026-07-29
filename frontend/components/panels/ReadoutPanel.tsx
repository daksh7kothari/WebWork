"use client";

import { Panel, CaptionBox, StatNumber, Badge } from "@/components/ui";
import ExplainCard from "@/components/intel/ExplainCard";
import { useWebStore } from "@/lib/store";

function humanize(kind: string) {
  return kind.replace(/_/g, " ");
}

export function ReadoutPanel() {
  const plan = useWebStore((s) => s.plan);
  const planId = useWebStore((s) => s.planId);
  const setHoveredCourse = useWebStore((s) => s.setHoveredCourse);

  if (!plan) {
    return (
      <Panel ghost="red" className="readout-panel">
        <CaptionBox>Readout</CaptionBox>
        <p className="font-mono text-xs uppercase tracking-wide text-ink/50">
          No web yet. Set your tension and spin.
        </p>
      </Panel>
    );
  }

  const kpis = plan.kpis;

  return (
    <Panel ghost="red" className="readout-panel">
      <CaptionBox>Readout</CaptionBox>
      <div className="readout-panel__stats flex flex-wrap gap-x-10 gap-y-3 border-b-2 border-dashed border-ink/30 pb-4">
        <StatNumber value={plan.objective} label="Objective" />
        {typeof kpis.room_utilisation === "number" && (
          <StatNumber value={`${Math.round(kpis.room_utilisation * 100)}%`} label="Room use" />
        )}
        {typeof kpis.faculty_load_spread === "number" && (
          <StatNumber value={kpis.faculty_load_spread} label="Faculty spread" />
        )}
        {typeof kpis.section_gap_total === "number" && (
          <StatNumber value={kpis.section_gap_total} label="Section gaps" />
        )}
      </div>

      <h3 className="mt-4 mb-2 text-sm">Tangles</h3>
      {plan.violations.length === 0 ? (
        <p className="font-mono text-xs uppercase tracking-wide text-ink/50">
          No tangles. Clean web.
        </p>
      ) : (
        <ul className="readout-panel__tangles flex flex-col gap-2">
          {plan.violations.map((v, i) => (
            <li key={`${v.kind}-${i}`}>
              <button
                type="button"
                onClick={() => setHoveredCourse(v.refs[0] ?? null)}
                className="readout-panel__tangle flex w-full flex-wrap items-center gap-2 border-2 border-ink bg-newsprint px-3 py-2 text-left transition-colors hover:bg-tangle/30"
              >
                <Badge tone="warn">{humanize(v.kind)}</Badge>
                <span className="font-body text-sm text-ink">{v.detail}</span>
                <span className="ml-auto font-mono text-[11px] text-ink/60">
                  weight {v.weight} · ×{v.count}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}

      <ExplainCard planId={planId} />
    </Panel>
  );
}
