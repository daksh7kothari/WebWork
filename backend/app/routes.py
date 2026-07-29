import json
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import models
from .db import SessionLocal
from .jobs import JOBS, _run_solve

router = APIRouter()


def _db() -> Session:
    return SessionLocal()


# ---------- schemas ----------

class ConstraintIn(BaseModel):
    kind: str
    hard: bool = False
    weight: int = 0
    params: dict = {}


class SolveRequest(BaseModel):
    weights: dict = {}
    time_limit_s: int = 20


class MoveRequest(BaseModel):
    course_id: str
    day: int
    period: int
    room_id: str


# ---------- health / problem ----------

@router.get("/api/health")
def health():
    return {"ok": True}


@router.get("/api/problem")
def get_problem():
    from .jobs import build_problem
    db = _db()
    try:
        return build_problem(db)
    finally:
        db.close()


# ---------- constraints ----------

@router.post("/api/constraints")
def create_constraint(body: ConstraintIn):
    db = _db()
    try:
        cid = uuid4().hex[:8]
        row = models.Constraint(
            id=cid, kind=body.kind, hard=body.hard, weight=body.weight,
            params=json.dumps(body.params),
        )
        db.add(row)
        db.commit()
        return {"id": cid, "kind": row.kind, "hard": row.hard,
                "weight": row.weight, "params": body.params}
    finally:
        db.close()


@router.delete("/api/constraints/{constraint_id}")
def delete_constraint(constraint_id: str):
    db = _db()
    try:
        row = db.query(models.Constraint).filter_by(id=constraint_id).first()
        if row:
            db.delete(row)
            db.commit()
        return {"ok": True}
    finally:
        db.close()


# ---------- solve ----------

@router.post("/api/solve")
def start_solve(body: SolveRequest, bg: BackgroundTasks):
    job_id = uuid4().hex[:8]
    JOBS[job_id] = {"status": "queued", "pct": 0, "best_objective": None, "plan_id": None}
    bg.add_task(_run_solve, job_id, body.weights, body.time_limit_s)
    return {"job_id": job_id}


@router.get("/api/solve/{job_id}")
def solve_status(job_id: str):
    job = JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="unknown job id")
    resp = {
        "status": job["status"],
        "pct": job.get("pct", 0),
        "best_objective": job.get("best_objective"),
    }
    if job.get("plan_id"):
        resp["plan_id"] = job["plan_id"]
    if job["status"] == "failed":
        resp["error"] = job.get("error", "solve failed")
    return resp


# ---------- plans ----------

@router.get("/api/plans/{plan_id}")
def get_plan(plan_id: str):
    db = _db()
    try:
        plan = db.query(models.Plan).filter_by(id=plan_id).first()
        if plan is None:
            raise HTTPException(status_code=404, detail="unknown plan id")
        assignments = db.query(models.Assignment).filter_by(plan_id=plan_id).all()
        return {
            "status": plan.status,
            "objective": plan.objective,
            "solve_time_s": plan.solve_time_s,
            "assignments": [
                {"course_id": a.course_id, "section_id": a.section_id,
                 "faculty_id": a.faculty_id, "room_id": a.room_id,
                 "day": a.day, "period": a.period, "duration": a.duration}
                for a in assignments
            ],
            "violations": json.loads(plan.violations),
            "kpis": json.loads(plan.kpis),
        }
    finally:
        db.close()


def _slots(period: int, duration: int):
    return [period, period + 1] if duration == 2 else [period]


@router.post("/api/plans/{plan_id}/move")
def move_assignment(plan_id: str, body: MoveRequest):
    db = _db()
    try:
        assignment = (
            db.query(models.Assignment)
            .filter_by(plan_id=plan_id, course_id=body.course_id)
            .first()
        )
        if assignment is None:
            raise HTTPException(status_code=404, detail="assignment not found in plan")

        course = db.query(models.Course).filter_by(id=body.course_id).first()
        if course is None:
            raise HTTPException(status_code=404, detail="unknown course")
        section = db.query(models.Section).filter_by(id=course.section_id).first()
        room = db.query(models.Room).filter_by(id=body.room_id).first()
        if room is None:
            raise HTTPException(status_code=404, detail="unknown room")

        duration = 2 if course.kind == "lab" else 1
        conflicts = []

        if course.kind == "lab" and body.period >= 7:
            conflicts.append({
                "kind": "lab_block",
                "detail": f"{course.code} is a lab and needs periods {body.period} and "
                          f"{body.period + 1}, which runs past the end of the day",
            })

        if room.capacity < section.strength:
            conflicts.append({
                "kind": "room_capacity",
                "detail": f"{room.name} (cap {room.capacity}) is too small for "
                          f"{section.name} ({section.strength})",
            })

        if course.kind == "lab" and room.kind != "lab":
            conflicts.append({
                "kind": "room_kind",
                "detail": f"{course.code} is a lab course but {room.name} is not a lab room",
            })

        moved_slots = _slots(body.period, duration)
        others = (
            db.query(models.Assignment)
            .filter(models.Assignment.plan_id == plan_id,
                    models.Assignment.course_id != body.course_id)
            .all()
        )
        for other in others:
            if other.day != body.day:
                continue
            other_slots = _slots(other.period, other.duration)
            if not set(moved_slots) & set(other_slots):
                continue
            if other.room_id == body.room_id:
                conflicts.append({
                    "kind": "no_clash_room",
                    "detail": f"{room.name} is already booked by {other.course_id} "
                              f"on day {body.day} at period {other.period}",
                })
            if other.faculty_id == course.faculty_id:
                conflicts.append({
                    "kind": "no_clash_faculty",
                    "detail": f"Faculty for {course.code} already teaches {other.course_id} "
                              f"on day {body.day} at period {other.period}",
                })
            if other.section_id == course.section_id:
                conflicts.append({
                    "kind": "no_clash_section",
                    "detail": f"{section.name} already has {other.course_id} "
                              f"on day {body.day} at period {other.period}",
                })

        # Apply the move regardless of conflicts — the override is the point.
        assignment.day = body.day
        assignment.period = body.period
        assignment.room_id = body.room_id
        assignment.duration = duration

        db.add(models.Move(
            plan_id=plan_id, course_id=body.course_id, day=body.day,
            period=body.period, room_id=body.room_id,
            conflicts=json.dumps(conflicts),
        ))
        db.commit()

        return {"ok": len(conflicts) == 0, "conflicts": conflicts}
    finally:
        db.close()
