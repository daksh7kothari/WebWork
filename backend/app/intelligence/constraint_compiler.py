from . import llm
from .constraint_kinds import KIND_SCHEMAS, KIND_TABLE_TEXT


class ValidationError(Exception):
    pass


SYSTEM_PROMPT = """You compile a university timetabling rule, written in plain English by a \
non-technical planner, into a single JSON object describing a formal constraint. You do not \
schedule anything and you never write code — you only emit data.

Time is a 5-day x 8-period grid. day: 0=Mon 1=Tue 2=Wed 3=Thu 4=Fri. period: 0-7, period 4 is lunch.

The only valid constraint kinds and their params are:
{kind_table}

Reply with ONLY a single JSON object, no prose, no markdown fences, shaped exactly like:
{{"kind": "<one of the kinds above, or null>", "hard": <bool>, "weight": <int, 0 if hard>,
  "params": {{...}}, "confidence": <float 0-1>, "restated": "<one plain sentence saying \
exactly what will be enforced>"}}

Rules:
- Use only the roster IDs given to you below. Never invent an id.
- If the request can't be mapped to one of the known kinds, or is missing information you \
cannot infer, set "kind" to null and use "restated" to explain why, with "confidence": 0.
- "restated" must describe only what the params actually enforce. If the user mentioned a \
scope (like a specific section) that your chosen kind can't represent, say so plainly rather \
than pretending it's honored.
- Weights for soft constraints default to the values in the table unless the user asks for \
more or less emphasis, in which case pick a reasonable 0-100 value.
"""


def _roster_text(db) -> str:
    from .. import models

    faculty = db.query(models.Faculty).all()
    sections = db.query(models.Section).all()
    rooms = db.query(models.Room).all()
    courses = db.query(models.Course).all()

    lines = ["FACULTY (id: name):"]
    lines += [f"  {f.id}: {f.name}" for f in faculty]
    lines.append("SECTIONS (id: name):")
    lines += [f"  {s.id}: {s.name}" for s in sections]
    lines.append("ROOMS (id: name):")
    lines += [f"  {r.id}: {r.name}" for r in rooms]
    lines.append("COURSES (id: code - section_id):")
    lines += [f"  {c.id}: {c.code} - {c.section_id}" for c in courses]
    return "\n".join(lines)


def parse_constraint(db, text: str) -> dict:
    """Ask the LLM to compile `text` into a constraint proposal.

    Returns the validated proposal dict. Never persists anything — the caller
    shows `restated` to the planner and only writes via the existing
    add-constraint path once they confirm. Raises ValidationError for any
    failure (assistant unavailable, malformed reply, unknown ids/kinds).
    """
    text = (text or "").strip()
    if not text:
        raise ValidationError("Type a rule first.")

    system = SYSTEM_PROMPT.format(kind_table=KIND_TABLE_TEXT)
    user = f"Roster:\n{_roster_text(db)}\n\nRule: \"{text}\""

    raw = llm.complete_json(system, user, max_tokens=500)
    if raw is None:
        raise ValidationError(
            "Couldn't reach the constraint assistant — add this rule with the form below instead."
        )

    return _validate(raw, db)


def _validate(raw: dict, db) -> dict:
    kind = raw.get("kind")
    restated = raw.get("restated") or ""

    try:
        confidence = float(raw.get("confidence"))
    except (TypeError, ValueError):
        confidence = 0.0

    if kind is None:
        raise ValidationError(restated or "Couldn't turn that into a constraint.")
    if kind not in KIND_SCHEMAS:
        raise ValidationError(f"Model returned an unknown constraint kind: {kind!r}")

    schema = KIND_SCHEMAS[kind]
    hard = bool(raw.get("hard", schema["hard_only"])) or schema["hard_only"]

    try:
        weight = int(raw.get("weight", 0))
    except (TypeError, ValueError):
        weight = 0
    if hard:
        weight = 0
    elif weight <= 0:
        weight = schema.get("default_weight", 10)

    params = raw.get("params")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise ValidationError("Model returned malformed params.")

    for key in params:
        if key not in schema["params"]:
            raise ValidationError(f"Unexpected param {key!r} for constraint kind {kind!r}.")

    _validate_params(kind, params, db)

    return {
        "kind": kind,
        "hard": hard,
        "weight": weight,
        "params": params,
        "confidence": confidence,
        "restated": restated or f"{kind} constraint",
    }


def _validate_params(kind: str, params: dict, db):
    if kind == "faculty_unavailable":
        faculty_id = params.get("faculty_id")
        _require_faculty(db, faculty_id)
        slots = params.get("slots")
        if not isinstance(slots, list) or not slots:
            raise ValidationError(
                "faculty_unavailable needs a non-empty list of [day, period] slots."
            )
        for slot in slots:
            _validate_slot(slot)

    elif kind == "lunch_break":
        _validate_period(params.setdefault("period", 4))

    elif kind == "max_consecutive":
        limit = params.get("limit")
        if limit is None:
            params["limit"] = 3
        elif not isinstance(limit, int) or limit < 1:
            raise ValidationError("max_consecutive.limit must be a positive integer.")

    elif kind == "faculty_preference":
        _require_faculty(db, params.get("faculty_id"))
        prefer = params.get("prefer")
        if prefer not in ("morning", "afternoon"):
            raise ValidationError('faculty_preference.prefer must be "morning" or "afternoon".')

    elif kind == "no_late_labs":
        _validate_period(params.setdefault("after_period", 5))


def _require_faculty(db, faculty_id):
    from .. import models

    if not faculty_id:
        raise ValidationError("Missing faculty_id.")
    known = {row[0] for row in db.query(models.Faculty.id).all()}
    if faculty_id not in known:
        raise ValidationError(f"Unknown faculty_id {faculty_id!r}.")


def _validate_slot(slot):
    if not (isinstance(slot, (list, tuple)) and len(slot) == 2):
        raise ValidationError(f"Invalid slot {slot!r}, expected [day, period].")
    day, period = slot
    if not isinstance(day, int) or not (0 <= day <= 4):
        raise ValidationError(f"Invalid day {day!r}, expected 0-4.")
    _validate_period(period)


def _validate_period(period):
    if not isinstance(period, int) or not (0 <= period <= 7):
        raise ValidationError(f"Invalid period {period!r}, expected 0-7.")
