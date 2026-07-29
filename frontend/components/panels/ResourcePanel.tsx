"use client";

import type { ReactNode } from "react";
import { Panel, CaptionBox, Badge } from "@/components/ui";
import { useWebStore } from "@/lib/store";

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg
      viewBox="0 0 16 16"
      width={14}
      height={14}
      className="shrink-0 text-ink/60"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.4"
    >
      {children}
    </svg>
  );
}

const ICONS: Record<string, ReactNode> = {
  room: (
    <Icon>
      <rect x="2" y="3" width="12" height="10" />
      <path d="M2 7h12" />
    </Icon>
  ),
  faculty: (
    <Icon>
      <circle cx="8" cy="5.5" r="2.5" />
      <path d="M3 14c0-3 2.2-5 5-5s5 2 5 5" />
    </Icon>
  ),
  section: (
    <Icon>
      <rect x="2" y="2" width="5" height="5" />
      <rect x="9" y="2" width="5" height="5" />
      <rect x="2" y="9" width="5" height="5" />
      <rect x="9" y="9" width="5" height="5" />
    </Icon>
  ),
  course: (
    <Icon>
      <path d="M2 3.5h9a2 2 0 0 1 2 2V13H4a2 2 0 0 1-2-2z" />
      <path d="M2 3.5V13" />
    </Icon>
  ),
};

function Group({
  title,
  icon,
  count,
  children,
}: {
  title: string;
  icon: ReactNode;
  count: number;
  children: ReactNode;
}) {
  return (
    <section className="resource-panel__group">
      <div className="mb-1.5 flex items-center gap-2 border-b border-ink/25 pb-1">
        {icon}
        <h3 className="font-display text-xs uppercase tracking-tight text-ink">{title}</h3>
        <span className="ml-auto font-mono text-[10px] text-ink/50">{count}</span>
      </div>
      <ul className="resource-panel__list flex max-h-32 flex-col gap-1 overflow-y-auto pr-1">
        {children}
      </ul>
    </section>
  );
}

function Row({ children }: { children: ReactNode }) {
  return (
    <li className="flex items-center gap-1.5 border-b border-dashed border-ink/15 py-1 font-mono text-[12px] leading-tight text-ink last:border-b-0">
      {children}
    </li>
  );
}

export function ResourcePanel() {
  const problem = useWebStore((s) => s.problem);

  if (!problem) {
    return (
      <Panel ghost="blue" className="resource-panel">
        <CaptionBox>Resources</CaptionBox>
        <p className="font-mono text-xs uppercase tracking-wide text-ink/50">
          Loading resources…
        </p>
      </Panel>
    );
  }

  return (
    <Panel ghost="blue" className="resource-panel flex flex-col gap-4">
      <CaptionBox>Resources</CaptionBox>

      <Group title="Rooms" icon={ICONS.room} count={problem.rooms.length}>
        {problem.rooms.map((r) => (
          <Row key={r.id}>
            <span className="flex-1 truncate">{r.name}</span>
            <Badge tone={r.kind === "lab" ? "hard" : "soft"}>{r.kind}</Badge>
            <span className="text-ink/60">{r.capacity}</span>
            {r.has_projector && <span title="Projector">▣</span>}
          </Row>
        ))}
      </Group>

      <Group title="Faculty" icon={ICONS.faculty} count={problem.faculty.length}>
        {problem.faculty.map((f) => (
          <Row key={f.id}>
            <span className="flex-1 truncate">{f.name}</span>
            <span className="text-ink/60">{f.dept}</span>
            <span className="text-ink/60">{f.max_hours_per_week}h</span>
          </Row>
        ))}
      </Group>

      <Group title="Sections" icon={ICONS.section} count={problem.sections.length}>
        {problem.sections.map((s) => (
          <Row key={s.id}>
            <span className="flex-1 truncate">{s.name}</span>
            <span className="text-ink/60">{s.strength} students</span>
          </Row>
        ))}
      </Group>

      <Group title="Courses" icon={ICONS.course} count={problem.courses.length}>
        {problem.courses.map((c) => (
          <Row key={c.id}>
            <span className="w-14 shrink-0 text-ink/70">{c.code}</span>
            <span className="flex-1 truncate">{c.name}</span>
            <span className="text-ink/60">{c.hours_per_week}h</span>
          </Row>
        ))}
      </Group>
    </Panel>
  );
}
