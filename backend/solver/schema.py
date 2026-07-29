"""Dataclasses + validation for the timetabling problem input.

Pure data layer: no OR-Tools here. `parse_problem` is read-only over the
input dict -- it never mutates it and copies every nested mutable
structure into the returned ProblemData, since callers (agent 2's API
layer) may reuse the same dict across calls.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

DAYS = 5
PERIODS = 8
TOTAL_SLOTS = DAYS * PERIODS  # 40
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri"]

DEFAULT_WEIGHTS = {
    "lunch_break": 40,
    "max_consecutive": 25,
    "compact_section": 15,
    "faculty_preference": 10,
    "no_late_labs": 20,
    "room_fit": 5,
}

# Soft constraint kinds that come from the `constraints` list (gate
# activation + supply params). room_fit is deliberately absent: it is
# always active and needs no gating row.
KNOWN_SOFT_KINDS = {
    "lunch_break",
    "max_consecutive",
    "compact_section",
    "faculty_preference",
    "no_late_labs",
}

STABILITY_WEIGHT = 30


class SchemaError(Exception):
    pass


@dataclass
class Room:
    id: str
    name: str
    capacity: int
    kind: str
    has_projector: bool


@dataclass
class Faculty:
    id: str
    name: str
    dept: str
    max_hours_per_week: int
    unavailable: set  # set[tuple[int, int]]


@dataclass
class Section:
    id: str
    name: str
    strength: int


@dataclass
class Course:
    id: str
    code: str
    name: str
    section_id: str
    faculty_id: str
    hours_per_week: int
    kind: str
    needs_projector: bool


@dataclass
class ConstraintSpec:
    id: str
    kind: str
    hard: bool
    weight: int
    params: dict


@dataclass
class ProblemData:
    rooms: list
    faculty: list
    sections: list
    courses: list
    constraints: list
    previous_assignments: list | None
    rooms_by_id: dict = field(default_factory=dict)
    faculty_by_id: dict = field(default_factory=dict)
    sections_by_id: dict = field(default_factory=dict)
    courses_by_id: dict = field(default_factory=dict)


def _require_keys(obj, keys, ctx):
    for k in keys:
        if k not in obj:
            raise SchemaError(f"{ctx} missing required field '{k}'")


def _check_unique(ids, ctx):
    seen = set()
    for i in ids:
        if i in seen:
            raise SchemaError(f"duplicate {ctx} id '{i}'")
        seen.add(i)


def parse_problem(problem: dict) -> ProblemData:
    for key in ("rooms", "faculty", "sections", "courses"):
        if key not in problem or not isinstance(problem[key], list):
            raise SchemaError(f"problem.{key} must be present and be a list")

    rooms = []
    for r in problem["rooms"]:
        _require_keys(r, ("id", "name", "capacity", "kind"), "room")
        if r["kind"] not in ("lecture", "lab"):
            raise SchemaError(f"room {r['id']} has invalid kind '{r['kind']}'")
        if not isinstance(r["capacity"], int) or r["capacity"] <= 0:
            raise SchemaError(f"room {r['id']} capacity must be a positive int")
        rooms.append(Room(
            id=r["id"], name=r["name"], capacity=r["capacity"],
            kind=r["kind"], has_projector=bool(r.get("has_projector", False)),
        ))
    _check_unique([r.id for r in rooms], "room")

    faculty = []
    for f in problem["faculty"]:
        _require_keys(f, ("id", "name", "max_hours_per_week"), "faculty")
        unavail = set()
        for entry in f.get("unavailable", []):
            if len(entry) != 2:
                raise SchemaError(f"faculty {f['id']} has malformed unavailable entry {entry}")
            d, p = entry
            if not (0 <= d < DAYS and 0 <= p < PERIODS):
                raise SchemaError(
                    f"faculty {f['id']} unavailable entry {entry} out of range "
                    f"(days 0-{DAYS - 1}, periods 0-{PERIODS - 1})"
                )
            unavail.add((d, p))
        faculty.append(Faculty(
            id=f["id"], name=f["name"], dept=f.get("dept", ""),
            max_hours_per_week=f["max_hours_per_week"], unavailable=unavail,
        ))
    _check_unique([f.id for f in faculty], "faculty")

    sections = []
    for s in problem["sections"]:
        _require_keys(s, ("id", "name", "strength"), "section")
        if not isinstance(s["strength"], int) or s["strength"] <= 0:
            raise SchemaError(f"section {s['id']} strength must be a positive int")
        sections.append(Section(id=s["id"], name=s["name"], strength=s["strength"]))
    _check_unique([s.id for s in sections], "section")

    faculty_ids = {f.id for f in faculty}
    section_ids = {s.id for s in sections}

    courses = []
    for c in problem["courses"]:
        _require_keys(
            c, ("id", "code", "name", "section_id", "faculty_id", "hours_per_week", "kind"),
            "course",
        )
        if c["section_id"] not in section_ids:
            raise SchemaError(f"course {c['id']} references unknown section_id '{c['section_id']}'")
        if c["faculty_id"] not in faculty_ids:
            raise SchemaError(f"course {c['id']} references unknown faculty_id '{c['faculty_id']}'")
        if c["kind"] not in ("lecture", "lab"):
            raise SchemaError(f"course {c['id']} has invalid kind '{c['kind']}'")
        hpw = c["hours_per_week"]
        if not isinstance(hpw, int) or hpw <= 0:
            raise SchemaError(f"course {c['id']} hours_per_week must be a positive int")
        if c["kind"] == "lab" and hpw % 2 != 0:
            raise SchemaError(
                f"course {c['id']} is a lab with odd hours_per_week={hpw}; "
                "labs must be an even number of periods (2-period blocks)"
            )
        courses.append(Course(
            id=c["id"], code=c["code"], name=c["name"], section_id=c["section_id"],
            faculty_id=c["faculty_id"], hours_per_week=hpw, kind=c["kind"],
            needs_projector=bool(c.get("needs_projector", False)),
        ))
    _check_unique([c.id for c in courses], "course")

    constraints = []
    for k in problem.get("constraints", []) or []:
        _require_keys(k, ("id", "kind", "hard"), "constraint")
        constraints.append(ConstraintSpec(
            id=k["id"], kind=k["kind"], hard=bool(k["hard"]),
            weight=int(k.get("weight", 0)), params=dict(k.get("params", {}) or {}),
        ))

    previous_assignments = None
    if problem.get("previous_assignments"):
        previous_assignments = [dict(a) for a in problem["previous_assignments"]]

    pd = ProblemData(
        rooms=rooms, faculty=faculty, sections=sections, courses=courses,
        constraints=constraints, previous_assignments=previous_assignments,
        rooms_by_id={r.id: r for r in rooms},
        faculty_by_id={f.id: f for f in faculty},
        sections_by_id={s.id: s for s in sections},
        courses_by_id={c.id: c for c in courses},
    )
    return pd


def merge_weights(weights: dict | None) -> dict:
    merged = dict(DEFAULT_WEIGHTS)
    for k, v in (weights or {}).items():
        if k in DEFAULT_WEIGHTS:
            merged[k] = int(round(v))
    return merged


def eligible_rooms_for(pd: ProblemData, course: Course) -> list:
    section = pd.sections_by_id[course.section_id]
    out = []
    for r in pd.rooms:
        if r.kind != course.kind:
            continue
        if r.capacity < section.strength:
            continue
        if course.needs_projector and not r.has_projector:
            continue
        out.append(r)
    return out


def group_soft_constraints(pd: ProblemData) -> dict:
    """kind -> list[params], for each active (kind in KNOWN_SOFT_KINDS, hard=false)
    row in pd.constraints. Shared by model.py (objective construction) and
    run.py (violation reporting) so activation logic lives in one place."""
    by_kind = defaultdict(list)
    for entry in pd.constraints:
        if entry.kind in KNOWN_SOFT_KINDS and not entry.hard:
            by_kind[entry.kind].append(entry.params)
    return dict(by_kind)


def hours_required_by_faculty(pd: ProblemData) -> dict:
    out = {f.id: 0 for f in pd.faculty}
    for c in pd.courses:
        out[c.faculty_id] += c.hours_per_week
    return out


def hours_required_by_section(pd: ProblemData) -> dict:
    out = {s.id: 0 for s in pd.sections}
    for c in pd.courses:
        out[c.section_id] += c.hours_per_week
    return out
