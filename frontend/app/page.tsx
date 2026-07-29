"use client";

import { useEffect } from "react";
import { TheWeb } from "@/components/web/TheWeb";
import { TensionPanel } from "@/components/panels/TensionPanel";
import { ConstraintPanel } from "@/components/panels/ConstraintPanel";
import { ResourcePanel } from "@/components/panels/ResourcePanel";
import { SpinButton } from "@/components/panels/SpinButton";
import { ReadoutPanel } from "@/components/panels/ReadoutPanel";
import { Panel, CaptionBox, SpiderMark, CornerWeb } from "@/components/ui";
import { BotWidget } from "@/components/intel/BotWidget";
import { useWebStore } from "@/lib/store";

export default function Page() {
  const problem = useWebStore((s) => s.problem);
  const plan = useWebStore((s) => s.plan);
  const selectedSection = useWebStore((s) => s.selectedSection);
  const setSelectedSection = useWebStore((s) => s.setSelectedSection);
  const hoveredCourse = useWebStore((s) => s.hoveredCourse);
  const setHoveredCourse = useWebStore((s) => s.setHoveredCourse);
  const moveError = useWebStore((s) => s.moveError);
  const movePlan = useWebStore((s) => s.movePlan);
  const loadProblem = useWebStore((s) => s.loadProblem);
  const error = useWebStore((s) => s.error);

  useEffect(() => {
    loadProblem();
  }, [loadProblem]);

  const section = problem?.sections.find((s) => s.id === selectedSection);

  return (
    <div className="relative flex h-screen flex-col overflow-hidden">
      <CornerWeb className="absolute -right-6 -top-6 z-0 h-56 w-56" />
      <CornerWeb className="absolute -bottom-6 -left-6 z-0 h-56 w-56 rotate-180" />

      <header className="relative z-10 border-b-4 border-ink bg-ink text-newsprint">
        <div className="flex items-center justify-between gap-6 px-6 py-4">
          <div className="flex items-center gap-3">
            <SpiderMark size={34} className="text-web-red" />
            <div className="flex flex-col leading-none">
              <h1 className="font-display text-3xl uppercase tracking-tight text-newsprint">
                Webwork
              </h1>
              <span className="font-mono text-[11px] uppercase tracking-wide text-newsprint/60">
                AI resource allocation — spin the timetable
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2">
              <span className="font-mono text-[11px] uppercase tracking-wide text-newsprint/70">
                Section
              </span>
              <select
                value={selectedSection}
                onChange={(e) => setSelectedSection(e.target.value)}
                className="!border-newsprint/40 !bg-ink !text-newsprint"
              >
                {(problem?.sections ?? []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </label>
            <SpinButton />
          </div>
        </div>
        <div className="h-[3px] w-full bg-web-red" />
        <div className="h-[3px] w-full bg-web-blue" />
      </header>

      {error && (
        <p className="relative z-10 border-b-2 border-ink bg-tangle px-6 py-2 font-mono text-sm text-ink">
          {error}
        </p>
      )}

      <div className="relative z-10 flex flex-1 gap-6 overflow-hidden p-6">
        <aside className="flex w-[26rem] shrink-0 flex-col gap-6 overflow-y-auto pr-1 pt-4">
          <TensionPanel />
          <ConstraintPanel />
          <ResourcePanel />
        </aside>

        <main className="flex flex-1 flex-col gap-6 overflow-y-auto pt-4">
          <Panel ghost="blue" className="w-fit">
            <CaptionBox>{section ? `The Web — ${section.name}` : "The Web"}</CaptionBox>
            <TheWeb
              plan={plan}
              problem={problem}
              selectedSection={selectedSection}
              hoveredCourse={hoveredCourse}
              onHover={setHoveredCourse}
              onMove={movePlan}
              moveError={moveError}
            />
          </Panel>
          <ReadoutPanel />
        </main>
      </div>

      <BotWidget />
    </div>
  );
}
