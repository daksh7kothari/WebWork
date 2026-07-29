from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..db import SessionLocal
from . import constraint_compiler, explain as explain_mod, preferences

router = APIRouter()


class ParseConstraintRequest(BaseModel):
    text: str


class ExplainRequest(BaseModel):
    plan_id: str
    question: Optional[str] = None


@router.post("/api/parse-constraint")
def parse_constraint(body: ParseConstraintRequest):
    db = SessionLocal()
    try:
        try:
            return constraint_compiler.parse_constraint(db, body.text)
        except constraint_compiler.ValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.close()


@router.post("/api/explain")
def explain_plan(body: ExplainRequest):
    db = SessionLocal()
    try:
        try:
            text = explain_mod.explain(db, body.plan_id, body.question)
        except explain_mod.NotFound as e:
            raise HTTPException(status_code=404, detail=str(e))
        except explain_mod.Unavailable:
            raise HTTPException(status_code=503, detail="Explain assistant unavailable")
        return {"explanation": text}
    finally:
        db.close()


# Not in the pinned contract's endpoint table - stretch, Part 3 preference
# learning. Flagged in NOTES.md per AGENT_0_CONTRACT.md's "stub it locally
# and flag it" rule.
@router.get("/api/preferences/suggestion")
def preference_suggestion():
    db = SessionLocal()
    try:
        return {"suggestion": preferences.suggest(db)}
    finally:
        db.close()
