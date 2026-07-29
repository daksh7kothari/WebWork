from collections import defaultdict
from typing import Optional

LATE_PERIOD_THRESHOLD = 6
LUNCH_PERIOD = 4
MIN_SIGNAL = 3
WEIGHT_BUMP = 20
MAX_WEIGHT = 100


def suggest(db) -> Optional[dict]:
    """Counting-based preference suggestion from the moves log.

    For each course that's been moved more than once, a consecutive pair of
    moves tells us the planner relocated it away from wherever it just was.
    Flight out of late slots or out of lunch is a proxy for "this soft
    constraint's weight is too low" - never an automatic change, just a
    suggestion the caller can offer the user.
    """
    from .. import models

    moves = (
        db.query(models.Move).order_by(models.Move.course_id, models.Move.created_at).all()
    )

    by_course = defaultdict(list)
    for m in moves:
        by_course[m.course_id].append(m)

    late_flight = 0
    lunch_flight = 0
    for course_moves in by_course.values():
        for prev, cur in zip(course_moves, course_moves[1:]):
            if prev.period >= LATE_PERIOD_THRESHOLD and cur.period < LATE_PERIOD_THRESHOLD:
                late_flight += 1
            if prev.period == LUNCH_PERIOD and cur.period != LUNCH_PERIOD:
                lunch_flight += 1

    if late_flight >= MIN_SIGNAL and late_flight >= lunch_flight:
        return _proposal(db, "no_late_labs", "late-slot", late_flight)
    if lunch_flight >= MIN_SIGNAL:
        return _proposal(db, "lunch_break", "lunch", lunch_flight)
    return None


def _proposal(db, kind: str, label: str, count: int) -> dict:
    current = _current_weight(db, kind)
    proposed = min(current + WEIGHT_BUMP, MAX_WEIGHT)
    return {
        "kind": kind,
        "message": f"You've moved {count} classes out of {label} slots. Raise {label} tension to {proposed}?",
        "current_weight": current,
        "proposed_weight": proposed,
    }


def _current_weight(db, kind: str) -> int:
    from .. import models

    row = db.query(models.Constraint).filter(models.Constraint.kind == kind).first()
    return row.weight if row else 0
