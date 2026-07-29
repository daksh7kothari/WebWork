"use client";

import { Button } from "@/components/ui";
import { useWebStore } from "@/lib/store";

export function SpinButton() {
  const jobStatus = useWebStore((s) => s.jobStatus);
  const jobPct = useWebStore((s) => s.jobPct);
  const bestObjective = useWebStore((s) => s.bestObjective);
  const error = useWebStore((s) => s.error);
  const spin = useWebStore((s) => s.spin);

  const running = jobStatus === "running";

  return (
    <div className="spin-button flex items-center gap-3">
      <Button onClick={() => spin()} disabled={running}>
        {running ? `Spinning… ${jobPct}%` : "Spin the web"}
      </Button>
      {running && bestObjective !== null && (
        <span className="spin-button__objective font-mono text-xs text-newsprint/70">
          Best so far: {bestObjective}
        </span>
      )}
      {jobStatus === "failed" && error && (
        <span className="spin-button__error font-mono text-xs text-web-red">{error}</span>
      )}
    </div>
  );
}
