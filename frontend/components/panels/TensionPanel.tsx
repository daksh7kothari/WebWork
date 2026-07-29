"use client";

import { Panel, CaptionBox, Slider } from "@/components/ui";
import { useWebStore } from "@/lib/store";

function humanize(kind: string) {
  return kind.replace(/_/g, " ");
}

export function TensionPanel() {
  const weights = useWebStore((s) => s.weights);
  const setWeight = useWebStore((s) => s.setWeight);
  const plan = useWebStore((s) => s.plan);
  const stale = useWebStore((s) => s.stale);

  return (
    <Panel ghost="blue" className="tension-panel">
      <CaptionBox>Tension</CaptionBox>
      <div className="tension-panel__sliders flex flex-col gap-4">
        {Object.entries(weights).map(([kind, value]) => (
          <Slider
            key={kind}
            label={humanize(kind)}
            value={value}
            min={0}
            max={100}
            onChange={(v) => setWeight(kind, v)}
          />
        ))}
      </div>
      {plan && stale && (
        <p className="tension-panel__stale mt-4 border-2 border-ink bg-tangle px-3 py-1.5 font-mono text-xs uppercase tracking-wide text-ink">
          Web is stale — spin again
        </p>
      )}
    </Panel>
  );
}
