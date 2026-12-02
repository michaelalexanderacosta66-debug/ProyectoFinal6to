from datetime import date

from core.health import calculate_bmi, interpret_bmi_for_age
from core.models import Evaluation, Measurements, Student
from core.questionnaire import WellnessAnswers
from core.recommendations import build_wellness_plan


def create_evaluation(
    student: Student,
    measurements: Measurements,
    answers: WellnessAnswers,
    evaluated_on: date | None = None,
) -> Evaluation:
    created_at = evaluated_on or date.today()
    bmi = calculate_bmi(measurements.weight_kg, measurements.height_cm)
    interpretation = interpret_bmi_for_age(
        bmi,
        student.birth_date,
        student.sex,
        created_at,
    )
    wellness_plan = build_wellness_plan(
        answers,
        student,
        created_at,
    )

    return Evaluation(
        student=student,
        measurements=measurements,
        bmi=bmi,
        bmi_interpretation=interpretation,
        wellness_plan=wellness_plan,
        created_at=created_at,
    )
