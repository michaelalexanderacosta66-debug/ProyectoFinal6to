from dataclasses import dataclass
from datetime import date
from typing import Literal


Sex = Literal["female", "male", "unspecified"]


@dataclass(frozen=True)
class Student:
    identifier: str
    birth_date: date
    sex: Sex


@dataclass(frozen=True)
class Measurements:
    weight_kg: float
    height_cm: float


@dataclass(frozen=True)
class PlanItem:
    focus: str
    title: str
    action: str
    cadence: str


@dataclass(frozen=True)
class Evaluation:
    student: Student
    measurements: Measurements
    bmi: float
    bmi_interpretation: str
    wellness_plan: tuple[PlanItem, ...]
    created_at: date
