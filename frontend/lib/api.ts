import type { Problem, Plan, Constraint } from "./types";
import { FIXTURE_PROBLEM, FIXTURE_PLAN } from "./fixture";

// Flip to true if uvicorn dies mid-presentation — the guaranteed-working
// fixture path. Backend is confirmed reachable (solver.run landed and is
// wired end to end), so this defaults to the live path.
export const USE_FIXTURE = false;

const API_BASE = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";
const POLL_INTERVAL_MS = 500;
const POLL_MAX_ATTEMPTS = 120;

class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    throw new ApiError(`Backend not reachable — is uvicorn running on :8000?`);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ApiError(body?.detail ?? `${path} failed with ${res.status}`);
  }
  return res.json() as Promise<T>;
}

const get = <T>(path: string) => request<T>(path);
const post = <T>(path: string, body?: unknown) =>
  request<T>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
const del = <T>(path: string) => request<T>(path, { method: "DELETE" });

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function getHealth(): Promise<{ ok: boolean }> {
  if (USE_FIXTURE) return { ok: true };
  return get("/api/health");
}

// In-memory so the fixture path reflects adds/deletes without a backend.
let fixtureConstraints: Constraint[] = [...FIXTURE_PROBLEM.constraints];
let fixtureConstraintSeq = fixtureConstraints.length;

export async function getProblem(): Promise<Problem> {
  if (USE_FIXTURE) return { ...FIXTURE_PROBLEM, constraints: fixtureConstraints };
  return get("/api/problem");
}

export async function addConstraint(
  input: Omit<Constraint, "id">
): Promise<Constraint> {
  if (USE_FIXTURE) {
    const created: Constraint = { id: `fx${++fixtureConstraintSeq}`, ...input };
    fixtureConstraints = [...fixtureConstraints, created];
    return created;
  }
  return post("/api/constraints", input);
}

export async function deleteConstraint(id: string): Promise<{ ok: true }> {
  if (USE_FIXTURE) {
    fixtureConstraints = fixtureConstraints.filter((c) => c.id !== id);
    return { ok: true };
  }
  return del(`/api/constraints/${id}`);
}

type SolveStatus = {
  status: "queued" | "running" | "done" | "failed";
  pct: number;
  best_objective: number | null;
  plan_id?: string;
  error?: string;
};

export async function spin(
  weights: Record<string, number>,
  onProgress: (pct: number, bestObjective: number | null) => void,
  timeLimitS = 20
): Promise<{ plan: Plan; planId: string }> {
  if (USE_FIXTURE) {
    for (const pct of [15, 40, 65, 90, 100]) {
      await sleep(180);
      onProgress(pct, Math.round(FIXTURE_PLAN.objective * (pct / 100)));
    }
    return { plan: FIXTURE_PLAN, planId: "fixture-plan" };
  }

  const { job_id } = await post<{ job_id: string }>("/api/solve", {
    weights,
    time_limit_s: timeLimitS,
  });

  for (let attempt = 0; attempt < POLL_MAX_ATTEMPTS; attempt++) {
    await sleep(POLL_INTERVAL_MS);
    const j = await get<SolveStatus>(`/api/solve/${job_id}`);
    onProgress(j.pct, j.best_objective);
    if (j.status === "done" && j.plan_id) {
      const plan = await get<Plan>(`/api/plans/${j.plan_id}`);
      return { plan, planId: j.plan_id };
    }
    if (j.status === "failed") throw new ApiError(j.error ?? "Solve failed");
  }
  throw new ApiError("Solve timed out — backend stopped responding");
}

export async function getPlan(planId: string): Promise<Plan> {
  if (USE_FIXTURE) return FIXTURE_PLAN;
  return get(`/api/plans/${planId}`);
}

export type MoveConflict = { kind: string; detail: string };

export async function movePlan(
  planId: string,
  body: { course_id: string; day: number; period: number; room_id: string }
): Promise<{ ok: boolean; conflicts: MoveConflict[] }> {
  if (USE_FIXTURE) return { ok: true, conflicts: [] };
  return post(`/api/plans/${planId}/move`, body);
}
