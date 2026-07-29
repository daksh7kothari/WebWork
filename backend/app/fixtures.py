"""Canned plan for stubbing before agent 1's solver lands. Delete when it does.

Used by jobs.py as a fallback whenever `solver.run.solve` cannot be imported.
"""

FIXTURE_PLAN = {
    "status": "FEASIBLE",
    "objective": 185,
    "solve_time_s": 4.2,
    "assignments": [
        {"course_id": "c1", "section_id": "s1", "faculty_id": "f1",
         "room_id": "r1", "day": 0, "period": 0, "duration": 1},
        {"course_id": "c2", "section_id": "s1", "faculty_id": "f2",
         "room_id": "r2", "day": 0, "period": 1, "duration": 1},
        {"course_id": "c4", "section_id": "s1", "faculty_id": "f1",
         "room_id": "r3", "day": 1, "period": 2, "duration": 2},
        {"course_id": "c11", "section_id": "s3", "faculty_id": "f4",
         "room_id": "r1", "day": 2, "period": 4, "duration": 1},
    ],
    "violations": [
        {"kind": "lunch_break", "weight": 40, "count": 1,
         "detail": "ECE-3A has class during lunch on Wed", "refs": ["c11"]},
    ],
    "kpis": {
        "room_utilisation": 0.62,
        "faculty_load_spread": 4,
        "section_gap_total": 6,
        "hard_ok": True,
    },
}
