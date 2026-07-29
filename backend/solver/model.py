"""Builds the CP-SAT model for the timetabling problem.

Variable design: x[(course_id, day, period, room_id)] is a BoolVar. For a
lab course the var means "the 2-period block starts at this period".

Discrete slot-grid booleans, not NewOptionalIntervalVar -- simpler and
faster for a fixed 5x8 grid than continuous-time intervals.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from . import schema
from .schema import DAYS, PERIODS, ProblemData


@dataclass
class BuiltModel:
    model: cp_model.CpModel
    x: dict  # (course_id, day, period, room_id) -> BoolVar
    room_slot: dict = field(default_factory=dict)   # (room_id, day, period) -> [BoolVar]
    fac_slot: dict = field(default_factory=dict)     # (faculty_id, day, period) -> [BoolVar]
    sect_slot: dict = field(default_factory=dict)    # (section_id, day, period) -> [BoolVar]
    room_fit: dict = field(default_factory=dict)     # (course_id, room_id) -> int


def build(pd: ProblemData, weights: dict) -> BuiltModel:
    model = cp_model.CpModel()

    x = {}
    room_slot = defaultdict(list)
    fac_slot = defaultdict(list)
    sect_slot = defaultdict(list)
    course_vars = defaultdict(list)
    room_fit = {}

    for c in pd.courses:
        section = pd.sections_by_id[c.section_id]
        eligible_rooms = schema.eligible_rooms_for(pd, c)
        faculty = pd.faculty_by_id[c.faculty_id]
        is_lab = c.kind == "lab"
        # Lab starts at period==PERIODS-1 would spill past the grid -- banned
        # simply by never creating that variable.
        max_start = PERIODS - 1 if is_lab else PERIODS

        for r in eligible_rooms:
            room_fit[(c.id, r.id)] = r.capacity - section.strength

        for d in range(DAYS):
            for p in range(max_start):
                if (d, p) in faculty.unavailable:
                    continue
                if is_lab and (d, p + 1) in faculty.unavailable:
                    continue
                for r in eligible_rooms:
                    var = model.NewBoolVar(f"x_{c.id}_{d}_{p}_{r.id}")
                    x[(c.id, d, p, r.id)] = var
                    course_vars[c.id].append(var)

                    occupied_periods = (p, p + 1) if is_lab else (p,)
                    for op in occupied_periods:
                        room_slot[(r.id, d, op)].append(var)
                        fac_slot[(c.faculty_id, d, op)].append(var)
                        sect_slot[(c.section_id, d, op)].append(var)

    # Hard: each course scheduled exactly hours_per_week times (labs count
    # in 2-period blocks, so a block-start counts for 2 hours).
    for c in pd.courses:
        expected = c.hours_per_week // 2 if c.kind == "lab" else c.hours_per_week
        model.Add(sum(course_vars[c.id]) == expected)

    # Hard: no_clash_room / no_clash_faculty / no_clash_section, and
    # lab_block falls out for free since a lab var occupies both slots
    # atomically in all three dicts above.
    for slots in (room_slot, fac_slot, sect_slot):
        for key, vars_ in slots.items():
            if len(vars_) > 1:
                model.AddAtMostOne(vars_)

    # Soft constraints: a kind is active if it appears in pd.constraints
    # with hard=false (room_fit is the one exception -- always active).
    # The *magnitude* used is always weights[kind] from the solve() call,
    # never the constraint row's own `weight` field -- that field only
    # gates activation and supplies params.
    by_kind = schema.group_soft_constraints(pd)

    objective_terms = []

    for params in by_kind.get("lunch_break", []):
        lunch_p = params.get("period", 4)
        term = sum(
            sum(vars_) for (sid, d, p), vars_ in sect_slot.items() if p == lunch_p
        )
        objective_terms.append(weights["lunch_break"] * term)

    lab_ids = {c.id for c in pd.courses if c.kind == "lab"}
    for params in by_kind.get("no_late_labs", []):
        after_p = params.get("after_period", 5)
        term = sum(
            var for (cid, d, p, rid), var in x.items() if cid in lab_ids and p > after_p
        )
        objective_terms.append(weights["no_late_labs"] * term)

    for params in by_kind.get("max_consecutive", []):
        limit = params.get("limit", 3)
        window = limit + 1
        mc_terms = []
        for f in pd.faculty:
            for d in range(DAYS):
                for wstart in range(0, PERIODS - limit):
                    window_sum = sum(
                        sum(fac_slot.get((f.id, d, p), []))
                        for p in range(wstart, wstart + window)
                    )
                    over = model.NewIntVar(0, window, f"mc_{f.id}_{d}_{wstart}")
                    model.Add(over >= window_sum - limit)
                    mc_terms.append(over)
        objective_terms.append(weights["max_consecutive"] * sum(mc_terms))

    for params in by_kind.get("faculty_preference", []):
        fac_id = params["faculty_id"]
        prefer = params.get("prefer", "morning")
        if prefer == "morning":
            wrong_periods = range(4, PERIODS)
        else:
            wrong_periods = range(0, 4)
        term = sum(
            var for (cid, d, p, rid), var in x.items()
            if pd.courses_by_id[cid].faculty_id == fac_id and p in wrong_periods
        )
        objective_terms.append(weights["faculty_preference"] * term)

    # room_fit is always active (no gating row in pd.constraints); the
    # capacity-strength delta is a precomputed constant coefficient on
    # each var, so it costs nothing extra at solve time.
    room_fit_term = sum(
        room_fit[(cid, rid)] * var for (cid, d, p, rid), var in x.items()
    )
    objective_terms.append(weights["room_fit"] * room_fit_term)

    if "compact_section" in by_kind:
        gap_terms = []
        for s in pd.sections:
            for d in range(DAYS):
                occ = [sect_slot.get((s.id, d, p), []) for p in range(PERIODS)]
                periods_used = sum(sum(o) for o in occ)

                # Sentinel trick: an unoccupied period contributes -1 to the
                # max-candidate and PERIODS to the min-candidate, so it can
                # never win unless every period that day is empty (guarded
                # below by has_any).
                last_vals = [sum(o) * (p + 1) - 1 for p, o in enumerate(occ)]
                first_vals = [sum(o) * (p - PERIODS) + PERIODS for p, o in enumerate(occ)]

                last_raw = model.NewIntVar(-1, PERIODS - 1, f"last_{s.id}_{d}")
                first_raw = model.NewIntVar(0, PERIODS, f"first_{s.id}_{d}")
                model.AddMaxEquality(last_raw, last_vals)
                model.AddMinEquality(first_raw, first_vals)

                has_any = model.NewBoolVar(f"has_any_{s.id}_{d}")
                model.Add(periods_used >= 1).OnlyEnforceIf(has_any)
                model.Add(periods_used == 0).OnlyEnforceIf(has_any.Not())

                gap = model.NewIntVar(0, PERIODS, f"gap_{s.id}_{d}")
                model.Add(gap == last_raw - first_raw + 1 - periods_used).OnlyEnforceIf(has_any)
                model.Add(gap == 0).OnlyEnforceIf(has_any.Not())
                gap_terms.append(gap)

        objective_terms.append(weights["compact_section"] * sum(gap_terms))

    # Stretch: stability. Penalize any course whose (day, period) start moved
    # from its previous solve -- keeps manual-edit re-solves from churning
    # the whole timetable. Room-only moves are not penalized. Fixed weight,
    # not user-tunable (not one of the contract's six weights).
    if pd.previous_assignments:
        stability_terms = []
        for prev in pd.previous_assignments:
            cid = prev.get("course_id")
            d = prev.get("day")
            p = prev.get("period")
            course = pd.courses_by_id.get(cid)
            if course is None:
                continue
            stayed_vars = [
                x[(cid, d, p, r.id)]
                for r in schema.eligible_rooms_for(pd, course)
                if (cid, d, p, r.id) in x
            ]
            if not stayed_vars:
                # No variable exists for this course at that exact slot
                # anymore (e.g. faculty became unavailable there) -- it is
                # necessarily fully moved.
                stability_terms.append(1)
                continue
            stability_terms.append(1 - sum(stayed_vars))
        if stability_terms:
            objective_terms.append(schema.STABILITY_WEIGHT * sum(stability_terms))

    if objective_terms:
        model.Minimize(sum(objective_terms))

    return BuiltModel(
        model=model, x=x, room_slot=dict(room_slot), fac_slot=dict(fac_slot),
        sect_slot=dict(sect_slot), room_fit=room_fit,
    )
