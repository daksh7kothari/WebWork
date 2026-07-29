export type Slot = { day: number; period: number };
export type Room = { id: string; name: string; capacity: number;
                     kind: "lecture" | "lab"; has_projector: boolean };
export type Faculty = { id: string; name: string; dept: string;
                        max_hours_per_week: number; unavailable: [number, number][] };
export type Section = { id: string; name: string; strength: number };
export type Course = { id: string; code: string; name: string; section_id: string;
                       faculty_id: string; hours_per_week: number;
                       kind: "lecture" | "lab"; needs_projector: boolean };
export type Assignment = { course_id: string; section_id: string; faculty_id: string;
                           room_id: string; day: number; period: number; duration: number };
export type Violation = { kind: string; weight: number; count: number;
                          detail: string; refs: string[] };
export type Plan = { status: string; objective: number; solve_time_s: number;
                     assignments: Assignment[]; violations: Violation[];
                     kpis: Record<string, number | boolean> };

// Not in the pinned contract block above — added locally per AGENT_0_CONTRACT.md's
// "stub it locally and flag it" rule. Flagged in NOTES.md.
export type Constraint = { id: string; kind: string; hard: boolean; weight: number;
                           params: Record<string, unknown> };
export type Problem = { rooms: Room[]; faculty: Faculty[]; sections: Section[];
                        courses: Course[]; constraints: Constraint[] };
