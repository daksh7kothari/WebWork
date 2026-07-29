import { create } from "zustand";
import type { Problem, Plan, Constraint } from "./types";
import * as api from "./api";
import { FIXTURE_WEIGHTS } from "./fixture";

export type JobStatus = "idle" | "running" | "done" | "failed";
export type MoveError = { course_id: string; message: string; token: number };

type WebState = {
  problem: Problem | null;
  plan: Plan | null;
  planId: string | null;
  weights: Record<string, number>;
  jobStatus: JobStatus;
  jobPct: number;
  bestObjective: number | null;
  stale: boolean;
  error: string | null;
  selectedSection: string;
  hoveredCourse: string | null;
  moveError: MoveError | null;

  loadProblem: () => Promise<void>;
  setWeight: (kind: string, value: number) => void;
  setSelectedSection: (id: string) => void;
  setHoveredCourse: (id: string | null) => void;
  addConstraint: (input: Omit<Constraint, "id">) => Promise<void>;
  removeConstraint: (id: string) => Promise<void>;
  spin: () => Promise<void>;
  movePlan: (courseId: string, day: number, period: number, roomId: string) => Promise<void>;
};

export const useWebStore = create<WebState>((set, get) => ({
  problem: null,
  plan: null,
  planId: null,
  weights: { ...FIXTURE_WEIGHTS },
  jobStatus: "idle",
  jobPct: 0,
  bestObjective: null,
  stale: true,
  error: null,
  selectedSection: "",
  hoveredCourse: null,
  moveError: null,

  loadProblem: async () => {
    try {
      const problem = await api.getProblem();
      set((state) => ({
        problem,
        error: null,
        selectedSection: state.selectedSection || problem.sections[0]?.id || "",
      }));
    } catch (err) {
      set({ error: err instanceof Error ? err.message : String(err) });
    }
  },

  setWeight: (kind, value) =>
    set((state) => ({
      weights: { ...state.weights, [kind]: value },
      stale: state.plan ? true : state.stale,
    })),

  setSelectedSection: (id) => set({ selectedSection: id }),
  setHoveredCourse: (id) => set({ hoveredCourse: id }),

  addConstraint: async (input) => {
    const created = await api.addConstraint(input);
    set((state) => ({
      problem: state.problem
        ? { ...state.problem, constraints: [...state.problem.constraints, created] }
        : state.problem,
    }));
  },

  removeConstraint: async (id) => {
    await api.deleteConstraint(id);
    set((state) => ({
      problem: state.problem
        ? { ...state.problem, constraints: state.problem.constraints.filter((c) => c.id !== id) }
        : state.problem,
    }));
  },

  spin: async () => {
    set({ jobStatus: "running", jobPct: 0, error: null });
    try {
      const { plan, planId } = await api.spin(get().weights, (pct, bestObjective) =>
        set({ jobPct: pct, bestObjective })
      );
      set({ plan, planId, jobStatus: "done", jobPct: 100, stale: false });
    } catch (err) {
      set({ jobStatus: "failed", error: err instanceof Error ? err.message : String(err) });
    }
  },

  movePlan: async (courseId, day, period, roomId) => {
    const { plan, planId } = get();
    if (!plan || !planId) return;
    const { conflicts } = await api.movePlan(planId, {
      course_id: courseId,
      day,
      period,
      room_id: roomId,
    });
    const duration = plan.assignments.find((a) => a.course_id === courseId)?.duration ?? 1;
    set({
      plan: {
        ...plan,
        assignments: plan.assignments.map((a) =>
          a.course_id === courseId ? { ...a, day, period, room_id: roomId, duration } : a
        ),
      },
      moveError:
        conflicts.length > 0
          ? { course_id: courseId, message: conflicts.map((c) => c.detail).join("; "), token: Date.now() }
          : null,
    });
  },
}));
