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
class Evaluation:
    student: Student
    measurements: Measurements
    bmi: float
    bmi_interpretation: str
    questionnaire_score: int
    questionnaire_level: str
    recommendations: tuple[str, ...]
    created_at: date
