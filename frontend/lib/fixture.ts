import type { Problem, Plan } from "./types";

// Hand-built from seed.json so the UI has something real to render before
// agent 2's API is up. Mirrors the actual resource data; FIXTURE_PLAN only
// schedules section s1 (CSE-3A) — enough to prove the grid, panels and
// tangle list without hand-solving all three sections.

export const FIXTURE_PROBLEM: Problem = {
  rooms: [
    { id: "r1", name: "Lecture Hall A", capacity: 120, kind: "lecture", has_projector: true },
    { id: "r2", name: "Lecture Hall B", capacity: 45, kind: "lecture", has_projector: true },
    { id: "r3", name: "Computing Lab 1", capacity: 40, kind: "lab", has_projector: true },
    { id: "r4", name: "Electronics Lab", capacity: 32, kind: "lab", has_projector: false },
  ],
  faculty: [
    { id: "f1", name: "Dr Rao", dept: "CSE", max_hours_per_week: 18, unavailable: [[4, 4], [4, 5], [4, 6], [4, 7]] },
    { id: "f2", name: "Dr Iyer", dept: "CSE", max_hours_per_week: 16, unavailable: [] },
    { id: "f3", name: "Prof Menon", dept: "CSE", max_hours_per_week: 14, unavailable: [[1, 0], [1, 1]] },
    { id: "f4", name: "Dr Banerjee", dept: "ECE", max_hours_per_week: 16, unavailable: [] },
    { id: "f5", name: "Prof Krishnan", dept: "MATH", max_hours_per_week: 18, unavailable: [[0, 0], [0, 1]] },
    { id: "f6", name: "Dr Fernandes", dept: "PHYS", max_hours_per_week: 12, unavailable: [[2, 0], [2, 1], [2, 2], [2, 3], [2, 4], [2, 5], [2, 6], [2, 7]] },
  ],
  sections: [
    { id: "s1", name: "CSE-3A", strength: 38 },
    { id: "s2", name: "CSE-3B", strength: 34 },
    { id: "s3", name: "ECE-3A", strength: 30 },
  ],
  courses: [
    { id: "c1", code: "CS201", name: "Data structures", section_id: "s1", faculty_id: "f1", hours_per_week: 4, kind: "lecture", needs_projector: true },
    { id: "c2", code: "CS202", name: "Operating systems", section_id: "s1", faculty_id: "f2", hours_per_week: 3, kind: "lecture", needs_projector: true },
    { id: "c3", code: "MA201", name: "Discrete mathematics", section_id: "s1", faculty_id: "f5", hours_per_week: 3, kind: "lecture", needs_projector: false },
    { id: "c4", code: "CS251", name: "Data structures lab", section_id: "s1", faculty_id: "f1", hours_per_week: 4, kind: "lab", needs_projector: false },
    { id: "c5", code: "HS201", name: "Technical communication", section_id: "s1", faculty_id: "f3", hours_per_week: 2, kind: "lecture", needs_projector: false },
    { id: "c6", code: "CS201", name: "Data structures", section_id: "s2", faculty_id: "f3", hours_per_week: 4, kind: "lecture", needs_projector: true },
    { id: "c7", code: "CS203", name: "Computer networks", section_id: "s2", faculty_id: "f2", hours_per_week: 3, kind: "lecture", needs_projector: true },
    { id: "c8", code: "MA201", name: "Discrete mathematics", section_id: "s2", faculty_id: "f5", hours_per_week: 3, kind: "lecture", needs_projector: false },
    { id: "c9", code: "CS252", name: "Networks lab", section_id: "s2", faculty_id: "f2", hours_per_week: 2, kind: "lab", needs_projector: false },
    { id: "c10", code: "HS201", name: "Technical communication", section_id: "s2", faculty_id: "f3", hours_per_week: 2, kind: "lecture", needs_projector: false },
    { id: "c11", code: "EC201", name: "Signals and systems", section_id: "s3", faculty_id: "f4", hours_per_week: 4, kind: "lecture", needs_projector: true },
    { id: "c12", code: "PH201", name: "Applied physics", section_id: "s3", faculty_id: "f6", hours_per_week: 3, kind: "lecture", needs_projector: false },
    { id: "c13", code: "MA201", name: "Discrete mathematics", section_id: "s3", faculty_id: "f5", hours_per_week: 3, kind: "lecture", needs_projector: false },
    { id: "c14", code: "EC251", name: "Electronics lab", section_id: "s3", faculty_id: "f4", hours_per_week: 4, kind: "lab", needs_projector: false },
    { id: "c15", code: "PH251", name: "Physics lab", section_id: "s3", faculty_id: "f6", hours_per_week: 2, kind: "lab", needs_projector: false },
  ],
  constraints: [
    { id: "k1", kind: "lunch_break", hard: false, weight: 40, params: { period: 4 } },
    { id: "k2", kind: "max_consecutive", hard: false, weight: 25, params: { limit: 3 } },
    { id: "k3", kind: "compact_section", hard: false, weight: 15, params: {} },
    { id: "k4", kind: "no_late_labs", hard: false, weight: 20, params: { after_period: 5 } },
    { id: "k5", kind: "faculty_preference", hard: false, weight: 10, params: { faculty_id: "f5", prefer: "morning" } },
  ],
};

export const FIXTURE_WEIGHTS: Record<string, number> = {
  lunch_break: 40,
  max_consecutive: 25,
  compact_section: 15,
  faculty_preference: 10,
  no_late_labs: 20,
  room_fit: 5,
};

export const FIXTURE_PLAN: Plan = {
  status: "OPTIMAL",
  objective: 60,
  solve_time_s: 3.8,
  assignments: [
    { course_id: "c1", section_id: "s1", faculty_id: "f1", room_id: "r1", day: 0, period: 1, duration: 1 },
    { course_id: "c1", section_id: "s1", faculty_id: "f1", room_id: "r1", day: 1, period: 0, duration: 1 },
    { course_id: "c1", section_id: "s1", faculty_id: "f1", room_id: "r1", day: 2, period: 1, duration: 1 },
    { course_id: "c1", section_id: "s1", faculty_id: "f1", room_id: "r1", day: 3, period: 1, duration: 1 },

    { course_id: "c2", section_id: "s1", faculty_id: "f2", room_id: "r2", day: 0, period: 2, duration: 1 },
    { course_id: "c2", section_id: "s1", faculty_id: "f2", room_id: "r2", day: 1, period: 4, duration: 1 },
    { course_id: "c2", section_id: "s1", faculty_id: "f2", room_id: "r2", day: 2, period: 0, duration: 1 },

    { course_id: "c3", section_id: "s1", faculty_id: "f5", room_id: "r2", day: 1, period: 2, duration: 1 },
    { course_id: "c3", section_id: "s1", faculty_id: "f5", room_id: "r2", day: 2, period: 2, duration: 1 },
    { course_id: "c3", section_id: "s1", faculty_id: "f5", room_id: "r2", day: 3, period: 0, duration: 1 },

    { course_id: "c4", section_id: "s1", faculty_id: "f1", room_id: "r3", day: 0, period: 5, duration: 2 },
    { course_id: "c4", section_id: "s1", faculty_id: "f1", room_id: "r3", day: 2, period: 5, duration: 2 },

    { course_id: "c5", section_id: "s1", faculty_id: "f3", room_id: "r2", day: 0, period: 3, duration: 1 },
    { course_id: "c5", section_id: "s1", faculty_id: "f3", room_id: "r2", day: 1, period: 6, duration: 1 },
  ],
  violations: [
    {
      kind: "lunch_break", weight: 40, count: 1,
      detail: "CSE-3A has Operating systems during lunch on Tue",
      refs: ["c2"],
    },
    {
      kind: "no_late_labs", weight: 20, count: 1,
      detail: "CSE-3A's Data structures lab runs into period 6 on Mon",
      refs: ["c4"],
    },
  ],
  kpis: {
    room_utilisation: 0.42,
    faculty_load_spread: 4,
    section_gap_total: 6,
    hard_ok: true,
  },
};
