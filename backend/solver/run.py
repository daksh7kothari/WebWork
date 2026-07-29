"""solve() entrypoint + CLI for standalone testing.

    cd backend && python -m solver.run ../seed.json --time-limit 20
"""

from __future__ import annotations

import argparse
import copy
import json
import time
from collections import defaultdict

from ortools.sat.python import cp_model

from . import model as model_mod
from . import schema
from .schema import DAY_NAMES, DAYS, PERIODS, TOTAL_SLOTS, ProblemData


class _ProgressCallback(cp_model.CpSolverSolutionCallback):
    def __init__(self, time_limit_s, progress_cb, t0):
        super().__init__()
        self._limit = max(float(time_limit_s), 1e-6)
        self._cb = progress_cb
        self._t0 = t0

    def OnSolutionCallback(self):
        if self._cb is None:
            return
        elapsed = time.monotonic() - self._t0
        pct = int(min(100, max(0, elapsed / self._limit * 100)))
        self._cb(pct, int(round(self.ObjectiveValue())))


def _room_detail(pd: ProblemData, course) -> str:
    section = pd.sections_by_id[course.section_id]
    return (
        f"course {course.code} ({section.name}) has no eligible room: "
        f"needs a '{course.kind}' room with capacity >= {section.strength}"
        + (" and a projector" if course.needs_projector else "")
    )


def _hours_overflow_detail(pd: ProblemData) -> str | None:
    fac_required = schema.hours_required_by_faculty(pd)
    for f in pd.faculty:
        available = TOTAL_SLOTS - len(f.unavailable)
        if fac_required[f.id] > available:
            return (
                f"faculty {f.name} needs {fac_required[f.id]} hours/week but only "
                f"{available} of {TOTAL_SLOTS} slots are available to them"
            )
    sect_required = schema.hours_required_by_section(pd)
    for s in pd.sections:
        if sect_required[s.id] > TOTAL_SLOTS:
            return (
                f"section {s.name} needs {sect_required[s.id]} hours/week but "
                f"only {TOTAL_SLOTS} slots exist in the week"
            )
    return None


def _infeasible(t0: float, detail: str) -> dict:
    return {
        "status": "INFEASIBLE",
        "objective": 0,
        "solve_time_s": round(time.monotonic() - t0, 2),
        "assignments": [],
        "violations": [{
            "kind": "infeasible", "weight": 0, "count": 1,
            "detail": detail, "refs": [],
        }],
        "kpis": {
            "room_utilisation": 0.0, "faculty_load_spread": 0,
            "section_gap_total": 0, "hard_ok": False,
        },
    }


def _extract_assignments(pd: ProblemData, built: model_mod.BuiltModel, solver: cp_model.CpSolver) -> list:
    out = []
    for (cid, d, p, rid), var in built.x.items():
        if solver.Value(var) == 1:
            course = pd.courses_by_id[cid]
            out.append({
                "course_id": cid,
                "section_id": course.section_id,
                "faculty_id": course.faculty_id,
                "room_id": rid,
                "day": d,
                "period": p,
                "duration": 2 if course.kind == "lab" else 1,
            })
    out.sort(key=lambda a: (a["day"], a["period"], a["section_id"]))
    return out


def _day_list(days) -> str:
    return ", ".join(DAY_NAMES[d] for d in sorted(days))


def _lunch_break_violations(pd: ProblemData, assignments: list, params_list: list, weight: int) -> list:
    if not params_list:
        return []
    lunch_p = params_list[0].get("period", 4)
    by_section = defaultdict(lambda: {"days": set(), "refs": []})
    for a in assignments:
        if a["period"] <= lunch_p < a["period"] + a["duration"]:
            entry = by_section[a["section_id"]]
            entry["days"].add(a["day"])
            entry["refs"].append(a["course_id"])
    out = []
    for sid, info in by_section.items():
        section = pd.sections_by_id[sid]
        out.append({
            "kind": "lunch_break", "weight": weight, "count": len(info["refs"]),
            "detail": f"{section.name} has class during lunch on {_day_list(info['days'])}",
            "refs": info["refs"],
        })
    return out


def _no_late_labs_violations(pd: ProblemData, assignments: list, params_list: list, weight: int) -> list:
    if not params_list:
        return []
    after_p = params_list[0].get("after_period", 5)
    lab_ids = {c.id for c in pd.courses if c.kind == "lab"}
    by_section = defaultdict(lambda: {"days": set(), "refs": []})
    for a in assignments:
        if a["course_id"] in lab_ids and a["period"] > after_p:
            entry = by_section[a["section_id"]]
            entry["days"].add(a["day"])
            entry["refs"].append(a["course_id"])
    out = []
    for sid, info in by_section.items():
        section = pd.sections_by_id[sid]
        out.append({
            "kind": "no_late_labs", "weight": weight, "count": len(info["refs"]),
            "detail": f"{section.name} has a late lab on {_day_list(info['days'])}",
            "refs": info["refs"],
        })
    return out


def _max_consecutive_violations(pd: ProblemData, assignments: list, params_list: list, weight: int) -> list:
    if not params_list:
        return []
    limit = params_list[0].get("limit", 3)
    window = limit + 1
    occ = defaultdict(set)
    refs_by_fd = defaultdict(list)
    for a in assignments:
        for op in range(a["period"], a["period"] + a["duration"]):
            occ[(a["faculty_id"], a["day"])].add(op)
        refs_by_fd[(a["faculty_id"], a["day"])].append(a["course_id"])

    by_faculty = defaultdict(lambda: {"days": set(), "count": 0, "refs": []})
    for (fid, d), periods in occ.items():
        day_violation = 0
        for wstart in range(0, PERIODS - limit):
            window_count = sum(1 for p in range(wstart, wstart + window) if p in periods)
            day_violation += max(0, window_count - limit)
        if day_violation > 0:
            entry = by_faculty[fid]
            entry["days"].add(d)
            entry["count"] += day_violation
            entry["refs"].extend(refs_by_fd[(fid, d)])

    out = []
    for fid, info in by_faculty.items():
        faculty = pd.faculty_by_id[fid]
        out.append({
            "kind": "max_consecutive", "weight": weight, "count": info["count"],
            "detail": (
                f"{faculty.name} teaches more than {limit} periods in a row on "
                f"{_day_list(info['days'])}"
            ),
            "refs": sorted(set(info["refs"])),
        })
    return out


def _faculty_preference_violations(pd: ProblemData, assignments: list, params_list: list, weight: int) -> list:
    out = []
    for params in params_list:
        fac_id = params["faculty_id"]
        prefer = params.get("prefer", "morning")
        wrong_periods = range(4, PERIODS) if prefer == "morning" else range(0, 4)
        wrong_word = "afternoon" if prefer == "morning" else "morning"
        days = set()
        refs = []
        for a in assignments:
            if a["faculty_id"] == fac_id and a["period"] in wrong_periods:
                days.add(a["day"])
                refs.append(a["course_id"])
        if refs:
            faculty = pd.faculty_by_id[fac_id]
            out.append({
                "kind": "faculty_preference", "weight": weight, "count": len(refs),
                "detail": (
                    f"{faculty.name} prefers {prefer} but is scheduled in the "
                    f"{wrong_word} on {_day_list(days)}"
                ),
                "refs": refs,
            })
    return out


def _room_fit_violations(pd: ProblemData, assignments: list, weight: int) -> list:
    refs = []
    total_waste = 0
    for a in assignments:
        section = pd.sections_by_id[a["section_id"]]
        room = pd.rooms_by_id[a["room_id"]]
        waste = room.capacity - section.strength
        if waste > 0:
            refs.append(a["course_id"])
            total_waste += waste
    if not refs:
        return []
    return [{
        "kind": "room_fit", "weight": weight, "count": len(refs),
        "detail": (
            f"{len(refs)} classes are scheduled in rooms larger than needed "
            f"({total_waste} unused seats total)"
        ),
        "refs": refs,
    }]


def _compact_section_violations(pd: ProblemData, assignments: list, weight: int) -> list:
    occ = defaultdict(set)
    refs_by_sd = defaultdict(list)
    for a in assignments:
        for op in range(a["period"], a["period"] + a["duration"]):
            occ[(a["section_id"], a["day"])].add(op)
        refs_by_sd[(a["section_id"], a["day"])].append(a["course_id"])

    by_section = defaultdict(lambda: {"days": set(), "count": 0, "refs": []})
    for (sid, d), periods in occ.items():
        if not periods:
            continue
        span = max(periods) - min(periods) + 1
        gap = span - len(periods)
        if gap > 0:
            entry = by_section[sid]
            entry["days"].add(d)
            entry["count"] += gap
            entry["refs"].extend(refs_by_sd[(sid, d)])

    out = []
    for sid, info in by_section.items():
        section = pd.sections_by_id[sid]
        out.append({
            "kind": "compact_section", "weight": weight, "count": info["count"],
            "detail": f"{section.name} has idle gaps between classes on {_day_list(info['days'])}",
            "refs": sorted(set(info["refs"])),
        })
    return out


def _stability_violations(pd: ProblemData, assignments: list) -> list:
    if not pd.previous_assignments:
        return []
    new_slots = {(a["course_id"], a["day"], a["period"]) for a in assignments}
    prev_slots = {
        (p["course_id"], p["day"], p["period"])
        for p in pd.previous_assignments if p.get("course_id") in pd.courses_by_id
    }
    moved = prev_slots - new_slots
    if not moved:
        return []
    by_section = defaultdict(lambda: {"days": set(), "refs": []})
    for cid, d, p in moved:
        course = pd.courses_by_id[cid]
        entry = by_section[course.section_id]
        entry["days"].add(d)
        entry["refs"].append(cid)
    out = []
    for sid, info in by_section.items():
        section = pd.sections_by_id[sid]
        out.append({
            "kind": "stability", "weight": schema.STABILITY_WEIGHT, "count": len(info["refs"]),
            "detail": f"{section.name} has classes moved from their previous slot on {_day_list(info['days'])}",
            "refs": info["refs"],
        })
    return out


def _build_violations(pd: ProblemData, assignments: list, weights: dict) -> list:
    by_kind = schema.group_soft_constraints(pd)
    out = []
    out.extend(_lunch_break_violations(
        pd, assignments, by_kind.get("lunch_break", []), weights["lunch_break"]))
    out.extend(_no_late_labs_violations(
        pd, assignments, by_kind.get("no_late_labs", []), weights["no_late_labs"]))
    out.extend(_max_consecutive_violations(
        pd, assignments, by_kind.get("max_consecutive", []), weights["max_consecutive"]))
    out.extend(_faculty_preference_violations(
        pd, assignments, by_kind.get("faculty_preference", []), weights["faculty_preference"]))
    out.extend(_room_fit_violations(pd, assignments, weights["room_fit"]))
    if "compact_section" in by_kind:
        out.extend(_compact_section_violations(pd, assignments, weights["compact_section"]))
    out.extend(_stability_violations(pd, assignments))
    return out


def _build_kpis(pd: ProblemData, assignments: list) -> dict:
    used_slots = sum(a["duration"] for a in assignments)
    room_utilisation = round(used_slots / (len(pd.rooms) * TOTAL_SLOTS), 2) if pd.rooms else 0.0

    load = {f.id: 0 for f in pd.faculty}
    for a in assignments:
        load[a["faculty_id"]] += a["duration"]
    faculty_load_spread = (max(load.values()) - min(load.values())) if load else 0

    section_gap_total = _compact_section_total(pd, assignments)

    return {
        "room_utilisation": room_utilisation,
        "faculty_load_spread": faculty_load_spread,
        "section_gap_total": section_gap_total,
        "hard_ok": True,
    }


def _compact_section_total(pd: ProblemData, assignments: list) -> int:
    occ = {(s.id, d): set() for s in pd.sections for d in range(DAYS)}
    for a in assignments:
        for op in range(a["period"], a["period"] + a["duration"]):
            occ[(a["section_id"], a["day"])].add(op)
    total = 0
    for periods in occ.values():
        if not periods:
            continue
        span = max(periods) - min(periods) + 1
        total += span - len(periods)
    return total


def solve(problem: dict, weights: dict, time_limit_s: int = 20, progress_cb=None) -> dict:
    t0 = time.monotonic()
    problem_copy = copy.deepcopy(problem)
    pd = schema.parse_problem(problem_copy)
    w = schema.merge_weights(weights)

    for c in pd.courses:
        if not schema.eligible_rooms_for(pd, c):
            return _infeasible(t0, _room_detail(pd, c))

    overflow = _hours_overflow_detail(pd)
    if overflow:
        return _infeasible(t0, overflow)

    built = model_mod.build(pd, w)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit_s)
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = 8
    # Parallel workers race non-deterministically on wall-clock timing by
    # default even with a fixed seed; interleave_search makes the 8-worker
    # portfolio search reproducible run-to-run.
    solver.parameters.interleave_search = True

    cb = _ProgressCallback(time_limit_s, progress_cb, t0)
    status = solver.Solve(built.model, cb)

    if status == cp_model.INFEASIBLE:
        detail = _hours_overflow_detail(pd) or "hard constraints cannot be satisfied simultaneously"
        return _infeasible(t0, detail)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return _infeasible(t0, "solver found no feasible plan within the time limit")

    assignments = _extract_assignments(pd, built, solver)
    status_str = "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE"

    return {
        "status": status_str,
        "objective": int(round(solver.ObjectiveValue())),
        "solve_time_s": round(time.monotonic() - t0, 2),
        "assignments": assignments,
        "violations": _build_violations(pd, assignments, w),
        "kpis": _build_kpis(pd, assignments),
    }


def _print_grid(problem: dict, result: dict):
    sections = {s["id"]: s["name"] for s in problem["sections"]}
    courses = {c["id"]: c for c in problem["courses"]}

    by_section = {sid: {} for sid in sections}
    for a in result["assignments"]:
        course = courses[a["course_id"]]
        for op in range(a["period"], a["period"] + a["duration"]):
            by_section[a["section_id"]][(a["day"], op)] = course["code"]

    col_w = 8
    for sid, name in sections.items():
        header = name.ljust(col_w) + "".join(f"P{p}".ljust(col_w) for p in range(PERIODS))
        print(header)
        for d in range(DAYS):
            row = DAY_NAMES[d].ljust(col_w)
            for p in range(PERIODS):
                cell = by_section[sid].get((d, p), "--")
                row += cell.ljust(col_w)
            print(row)
        print()


def main():
    parser = argparse.ArgumentParser(description="Standalone CP-SAT timetabling solver")
    parser.add_argument("problem_file")
    parser.add_argument("--time-limit", type=int, default=20)
    args = parser.parse_args()

    with open(args.problem_file) as f:
        problem = json.load(f)

    weights = problem.get("default_weights", schema.DEFAULT_WEIGHTS)
    result = solve(problem, weights, time_limit_s=args.time_limit)

    print(json.dumps(result, indent=2))
    print()
    _print_grid(problem, result)


if __name__ == "__main__":
    main()
