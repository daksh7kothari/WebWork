from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from .db import Base


class Room(Base):
    __tablename__ = "rooms"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)
    kind = Column(String, nullable=False)
    has_projector = Column(Boolean, default=False)


class Faculty(Base):
    __tablename__ = "faculty"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    dept = Column(String, nullable=False)
    max_hours_per_week = Column(Integer, nullable=False)
    unavailable = Column(Text, default="[]")  # JSON list of [day, period]


class Section(Base):
    __tablename__ = "sections"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    strength = Column(Integer, nullable=False)


class Course(Base):
    __tablename__ = "courses"
    id = Column(String, primary_key=True)
    code = Column(String, nullable=False)
    name = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    faculty_id = Column(String, nullable=False)
    hours_per_week = Column(Integer, nullable=False)
    kind = Column(String, nullable=False)
    needs_projector = Column(Boolean, default=False)


class Constraint(Base):
    __tablename__ = "constraints"
    id = Column(String, primary_key=True)
    kind = Column(String, nullable=False)
    hard = Column(Boolean, nullable=False, default=False)
    weight = Column(Integer, default=0)
    params = Column(Text, default="{}")  # JSON object


class Plan(Base):
    __tablename__ = "plans"
    id = Column(String, primary_key=True)
    status = Column(String, nullable=False)
    objective = Column(Integer, default=0)
    solve_time_s = Column(Float, default=0.0)
    weights = Column(Text, default="{}")  # JSON object
    kpis = Column(Text, default="{}")  # JSON object
    violations = Column(Text, default="[]")  # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)


class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_id = Column(String, nullable=False, index=True)
    course_id = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    faculty_id = Column(String, nullable=False)
    room_id = Column(String, nullable=False)
    day = Column(Integer, nullable=False)
    period = Column(Integer, nullable=False)
    duration = Column(Integer, nullable=False, default=1)


class Move(Base):
    __tablename__ = "moves"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_id = Column(String, nullable=False, index=True)
    course_id = Column(String, nullable=False)
    day = Column(Integer, nullable=False)
    period = Column(Integer, nullable=False)
    room_id = Column(String, nullable=False)
    conflicts = Column(Text, default="[]")  # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)
