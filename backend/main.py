import json
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models
from app.db import Base, SessionLocal, engine
from app.routes import router
from app.intelligence.router import router as intelligence_router

SEED_PATH = os.path.join(os.path.dirname(__file__), "..", "seed.json")


def _seed_if_empty():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Room).first() is not None:
            return  # DB already populated, leave it alone

        with open(SEED_PATH, "r", encoding="utf-8") as f:
            seed = json.load(f)

        for r in seed["rooms"]:
            db.add(models.Room(id=r["id"], name=r["name"], capacity=r["capacity"],
                                kind=r["kind"], has_projector=r["has_projector"]))
        for f_ in seed["faculty"]:
            db.add(models.Faculty(id=f_["id"], name=f_["name"], dept=f_["dept"],
                                   max_hours_per_week=f_["max_hours_per_week"],
                                   unavailable=json.dumps(f_["unavailable"])))
        for s in seed["sections"]:
            db.add(models.Section(id=s["id"], name=s["name"], strength=s["strength"]))
        for c in seed["courses"]:
            db.add(models.Course(id=c["id"], code=c["code"], name=c["name"],
                                  section_id=c["section_id"], faculty_id=c["faculty_id"],
                                  hours_per_week=c["hours_per_week"], kind=c["kind"],
                                  needs_projector=c["needs_projector"]))
        for k in seed["constraints"]:
            db.add(models.Constraint(id=k["id"], kind=k["kind"], hard=k["hard"],
                                      weight=k["weight"], params=json.dumps(k["params"])))
        db.commit()
    finally:
        db.close()


def create_app() -> FastAPI:
    app = FastAPI(title="WEBWORK API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)
    app.include_router(intelligence_router)

    @app.on_event("startup")
    def on_startup():
        _seed_if_empty()

    return app


app = create_app()
