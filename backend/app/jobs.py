import json
import time
import traceback
from uuid import uuid4

from . import models
from .db import SessionLocal
from .fixtures import FIXTURE_PLAN

# Module-level in-memory job store. Dies on restart; that's fine.
JOBS: dict[str, dict] = {}


def _meta():
    return {"days": 5, "periods": 8, "lunch_period": 4}


def build_problem(db) -> dict:
    """Read the current DB state into exactly the seed.json + constraints shape."""
    rooms = db.query(models.Room).all()
    faculty = db.query(models.Faculty).all()
    sections = db.query(models.Section).all()
    courses = db.query(models.Course).all()
    constraints = db.query(models.Constraint).all()

    return {
        "meta": _meta(),
        "rooms": [
            {"id": r.id, "name": r.name, "capacity": r.capacity,
             "kind": r.kind, "has_projector": r.has_projector}
            for r in rooms
        ],
        "faculty": [
            {"id": f.id, "name": f.name, "dept": f.dept,
             "max_hours_per_week": f.max_hours_per_week,
             "unavailable": json.loads(f.unavailable)}
            for f in faculty
        ],
        "sections": [
            {"id": s.id, "name": s.name, "strength": s.strength}
            for s in sections
        ],
        "courses": [
            {"id": c.id, "code": c.code, "name": c.name, "section_id": c.section_id,
             "faculty_id": c.faculty_id, "hours_per_week": c.hours_per_week,
             "kind": c.kind, "needs_projector": c.needs_projector}
            for c in courses
        ],
        "constraints": [
            {"id": k.id, "kind": k.kind, "hard": k.hard, "weight": k.weight,
             "params": json.loads(k.params)}
            for k in constraints
        ],
    }


def _persist_plan(db, result: dict, weights: dict) -> str:
    plan_id = uuid4().hex[:8]
    plan = models.Plan(
        id=plan_id,
        status=result["status"],
        objective=result.get("objective", 0),
        solve_time_s=result.get("solve_time_s", 0.0),
        weights=json.dumps(weights),
        kpis=json.dumps(result.get("kpis", {})),
        violations=json.dumps(result.get("violations", [])),
    )
    db.add(plan)
    for a in result.get("assignments", []):
        db.add(models.Assignment(
            plan_id=plan_id,
            course_id=a["course_id"],
            section_id=a["section_id"],
            faculty_id=a["faculty_id"],
            room_id=a["room_id"],
            day=a["day"],
            period=a["period"],
            duration=a["duration"],
        ))
    db.commit()
    return plan_id


def _fake_solve(job_id: str, weights: dict, time_limit_s: int) -> dict:
    """Fallback used until agent 1's solver.run module exists."""
    JOBS[job_id].update(status="running", pct=30, best_objective=None)
    time.sleep(0.4)
    JOBS[job_id].update(status="running", pct=70, best_objective=FIXTURE_PLAN["objective"])
    time.sleep(0.4)
    return dict(FIXTURE_PLAN)


def _run_solve(job_id: str, weights: dict, time_limit_s: int):
    db = SessionLocal()
    try:
        JOBS[job_id]["status"] = "running"

        def progress_cb(pct: int, best_objective: int):
            JOBS[job_id].update(pct=pct, best_objective=best_objective)

        try:
            from solver.run import solve
            problem = build_problem(db)
            result = solve(problem, weights, time_limit_s, progress_cb=progress_cb)
        except ImportError:
            result = _fake_solve(job_id, weights, time_limit_s)

        plan_id = _persist_plan(db, result, weights)
        JOBS[job_id].update(status="done", pct=100,
                             best_objective=result.get("objective"), plan_id=plan_id)
    except Exception as e:
        traceback.print_exc()
        JOBS[job_id].update(status="failed", error=str(e))
    finally:
        db.close()
