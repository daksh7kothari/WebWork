"use client";

import { useEffect, useMemo, useState, type DragEvent } from "react";
import type { Assignment, Plan, Problem } from "../../lib/types";

type MoveError = { course_id: string; message: string; token: number };

type TheWebProps = {
  plan: Plan | null;
  problem: Problem | null;
  selectedSection: string;
  hoveredCourse: string | null;
  onHover: (courseId: string | null) => void;
  onMove: (courseId: string, day: number, period: number, roomId: string) => void;
  /**
   * Optional — not in the pinned contract prop list, flagged in NOTES.md.
   * Set after POST /api/plans/{id}/move returns conflicts, so the offending
   * thread flashes --tangle for 800ms and the note renders under the grid.
   * `token` must change on every call (e.g. Date.now()) to retrigger the flash.
   */
  moveError?: MoveError | null;
};

const DAY_LABELS = ["MON", "TUE", "WED", "THU", "FRI"];
const PERIODS = 8;
const LUNCH_PERIOD = 4;

const GUTTER_W = 56;
const CELL_W = 100;
const CELL_H = 56;
const HEADER_H = 34;
const GRID_W = GUTTER_W + PERIODS * CELL_W;
const GRID_H = HEADER_H + DAY_LABELS.length * CELL_H;

const cellX = (period: number) => GUTTER_W + period * CELL_W;
const cellY = (day: number) => HEADER_H + day * CELL_H;
const centerX = (period: number, duration: number) => cellX(period) + (CELL_W * duration) / 2;
const centerY = (day: number) => cellY(day) + CELL_H / 2;

const sameSlot = (a: Assignment, b: Assignment) =>
  a.course_id === b.course_id && a.day === b.day && a.period === b.period;

export function TheWeb({ plan, problem, selectedSection, hoveredCourse, onHover, onMove, moveError }: TheWebProps) {
  const [dragOverKey, setDragOverKey] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [flashing, setFlashing] = useState<Set<string>>(new Set());

  const courseById = useMemo(() => new Map((problem?.courses ?? []).map((c) => [c.id, c])), [problem]);
  const roomById = useMemo(() => new Map((problem?.rooms ?? []).map((r) => [r.id, r])), [problem]);
  const facultyById = useMemo(() => new Map((problem?.faculty ?? []).map((f) => [f.id, f])), [problem]);

  const assignments = useMemo(
    () => (plan?.assignments ?? []).filter((a) => a.section_id === selectedSection),
    [plan, selectedSection]
  );

  const tangleCourseIds = useMemo(() => {
    const set = new Set<string>();
    for (const v of plan?.violations ?? []) for (const ref of v.refs) set.add(ref);
    return set;
  }, [plan]);

  // A course can recur across the week (hours_per_week > 1), so "the hovered
  // course" may be several sessions. Treat every session as a web source.
  const hoveredAssignments = useMemo(
    () => (hoveredCourse ? assignments.filter((a) => a.course_id === hoveredCourse) : []),
    [assignments, hoveredCourse]
  );

  useEffect(() => {
    setRevealed(false);
    if (!hoveredCourse) return;
    const id = requestAnimationFrame(() => setRevealed(true));
    return () => cancelAnimationFrame(id);
  }, [hoveredCourse]);

  useEffect(() => {
    if (!moveError) return;
    const { course_id } = moveError;
    setFlashing((prev) => new Set(prev).add(course_id));
    const t = setTimeout(() => {
      setFlashing((prev) => {
        const next = new Set(prev);
        next.delete(course_id);
        return next;
      });
    }, 800);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [moveError?.token]);

  function handleDragStart(e: DragEvent<HTMLDivElement>, a: Assignment) {
    e.dataTransfer.setData("text/plain", JSON.stringify({ course_id: a.course_id, room_id: a.room_id }));
    e.dataTransfer.effectAllowed = "move";
  }

  function handleDragOver(e: DragEvent<HTMLDivElement>, key: string) {
    e.preventDefault();
    if (dragOverKey !== key) setDragOverKey(key);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>, day: number, period: number) {
    e.preventDefault();
    setDragOverKey(null);
    const raw = e.dataTransfer.getData("text/plain");
    if (!raw) return;
    try {
      const { course_id, room_id } = JSON.parse(raw) as { course_id: string; room_id: string };
      onMove(course_id, day, period, room_id);
    } catch {
      // malformed drag payload — ignore, nothing to move
    }
  }

  const lines: { key: string; x1: number; y1: number; x2: number; y2: number }[] = [];
  for (const src of hoveredAssignments) {
    for (const a of assignments) {
      if (sameSlot(src, a)) continue;
      if (a.faculty_id !== src.faculty_id && a.room_id !== src.room_id) continue;
      lines.push({
        key: `${src.course_id}-${src.day}-${src.period}-${a.course_id}-${a.day}-${a.period}`,
        x1: centerX(src.period, src.duration),
        y1: centerY(src.day),
        x2: centerX(a.period, a.duration),
        y2: centerY(a.day),
      });
    }
  }

  return (
    <div>
      <div className="relative" style={{ width: GRID_W, height: GRID_H }}>
        {DAY_LABELS.map((_, day) =>
          Array.from({ length: PERIODS }).map((_, period) => {
            const key = `${day}-${period}`;
            const isLunch = period === LUNCH_PERIOD;
            const isDragOver = dragOverKey === key;
            return (
              <div
                key={key}
                onDragOver={(e) => handleDragOver(e, key)}
                onDragLeave={() => setDragOverKey((k) => (k === key ? null : k))}
                onDrop={(e) => handleDrop(e, day, period)}
                className={`absolute ${isLunch ? "bg-paper-2" : "bg-newsprint"} ${
                  isDragOver ? "border-2 border-web-blue" : "border border-ink"
                }`}
                style={{ left: cellX(period), top: cellY(day), width: CELL_W, height: CELL_H }}
              />
            );
          })
        )}

        {Array.from({ length: PERIODS }).map((_, period) => (
          <div
            key={`h-${period}`}
            className="absolute flex flex-col items-center justify-center border border-ink bg-ink font-display text-sm uppercase text-newsprint"
            style={{ left: cellX(period), top: 0, width: CELL_W, height: HEADER_H }}
          >
            P{period}
            {period === LUNCH_PERIOD && <span className="font-mono text-[9px] normal-case leading-none">lunch</span>}
          </div>
        ))}
        <div
          className="absolute flex items-center justify-center border border-ink bg-ink"
          style={{ left: 0, top: 0, width: GUTTER_W, height: HEADER_H }}
        />

        {DAY_LABELS.map((label, day) => (
          <div
            key={`d-${day}`}
            className="absolute flex items-center justify-center border border-ink bg-ink font-display text-sm uppercase text-newsprint"
            style={{ left: 0, top: cellY(day), width: GUTTER_W, height: CELL_H }}
          >
            {label}
          </div>
        ))}

        {assignments.map((a) => {
          const course = courseById.get(a.course_id);
          const faculty = facultyById.get(a.faculty_id);
          const room = roomById.get(a.room_id);
          const isTangle = tangleCourseIds.has(a.course_id) || flashing.has(a.course_id);
          const borderColor = isTangle ? "var(--tangle)" : course?.kind === "lab" ? "var(--web-red)" : "var(--web-blue)";
          return (
            <div
              key={`${a.course_id}-${a.day}-${a.period}`}
              draggable
              onDragStart={(e) => handleDragStart(e, a)}
              onMouseEnter={() => onHover(a.course_id)}
              onMouseLeave={() => onHover(null)}
              title={`${course?.name ?? a.course_id} — ${faculty?.name ?? a.faculty_id} — ${room?.name ?? a.room_id}`}
              className="absolute flex cursor-grab flex-col justify-center gap-0.5 overflow-hidden bg-paper-2 px-1.5 py-1"
              style={{
                left: cellX(a.period) + 2,
                top: cellY(a.day) + 2,
                width: CELL_W * a.duration - 4,
                height: CELL_H - 4,
                border: `2px solid ${borderColor}`,
              }}
            >
              {isTangle && <span className="absolute right-1 top-1 h-1.5 w-1.5 rounded-full border border-ink bg-tangle" />}
              <span className="truncate font-display text-[13px] uppercase leading-tight text-ink">{course?.code ?? a.course_id}</span>
              <span className="truncate font-mono text-[10px] leading-tight text-ink">
                {faculty?.name ?? a.faculty_id} · {room?.id.toUpperCase() ?? a.room_id}
              </span>
            </div>
          );
        })}

        <svg className="pointer-events-none absolute inset-0" width={GRID_W} height={GRID_H}>
          {lines.map((l) => {
            const length = Math.hypot(l.x2 - l.x1, l.y2 - l.y1);
            return (
              <line
                key={l.key}
                className="web-line"
                x1={l.x1}
                y1={l.y1}
                x2={l.x2}
                y2={l.y2}
                strokeWidth={0.5}
                strokeDasharray={length}
                strokeDashoffset={revealed ? 0 : length}
              />
            );
          })}
        </svg>
      </div>

      {moveError && flashing.has(moveError.course_id) && (
        <p className="mt-2 font-mono text-xs text-web-red">{moveError.message}</p>
      )}
    </div>
  );
}
