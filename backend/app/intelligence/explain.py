import json
from typing import Optional

from . import llm


class NotFound(Exception):
    pass


class Unavailable(Exception):
    pass


EXPLAIN_SYSTEM = """You explain a university timetable solve to a non-technical planner in \
plain language. Ground every claim in the violations, weights and KPIs given to you below — \
never invent a constraint, a reason, or a class that isn't in the input. Two or three sentences. \
Name real section, faculty, and course identifiers where relevant. Avoid jargon like \
"objective function" or "penalty weight" — say "tension" and "tangle" instead, matching the \
app's own vocabulary."""


def _render_plan(plan_row, assignments) -> str:
    kpis = json.loads(plan_row.kpis or "{}")
    weights = json.loads(plan_row.weights or "{}")
    violations = json.loads(plan_row.violations or "[]")

    lines = [
        f"Status: {plan_row.status}, objective: {plan_row.objective}",
        f"KPIs: {kpis}",
        f"Tension (weights): {weights}",
    ]
    if violations:
        lines.append("Tangles:")
        for v in violations:
            refs = ", ".join(v.get("refs", []))
            lines.append(
                f"  - {v.get('kind')} (weight {v.get('weight')}, count {v.get('count')}): "
                f"{v.get('detail')} [refs: {refs}]"
            )
    else:
        lines.append("Tangles: none")
    lines.append(f"Threads scheduled: {len(assignments)}")
    return "\n".join(lines)


def explain(db, plan_id: str, question: Optional[str] = None) -> str:
    from .. import models

    plan_row = db.query(models.Plan).filter(models.Plan.id == plan_id).first()
    if plan_row is None:
        raise NotFound(f"No plan {plan_id!r}")
    assignments = (
        db.query(models.Assignment).filter(models.Assignment.plan_id == plan_id).all()
    )

    rendering = _render_plan(plan_row, assignments)
    user_prompt = f"Plan data:\n{rendering}\n\n"
    if question:
        user_prompt += f'Planner asks: "{question}"\nAnswer that question specifically, grounded in the data above.'
    else:
        user_prompt += 'Answer the default question: "Why does this plan look like this?"'

    text = llm.complete_text(EXPLAIN_SYSTEM, user_prompt, max_tokens=400)
    if text is None:
        raise Unavailable("explain assistant unavailable")
    return text
