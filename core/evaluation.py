from datetime import date

from core.health import calculate_bmi, interpret_bmi_for_age
from core.models import Evaluation, Measurements, Student
from core.questionnaire import RiskAnswers, score_diabetes_risk
from core.recommendations import build_recommendations


def create_evaluation(
    student: Student,
    measurements: Measurements,
    answers: RiskAnswers,
    evaluated_on: date | None = None,
) -> Evaluation:
    bmi = calculate_bmi(measurements.weight_kg, measurements.height_cm)
    interpretation = interpret_bmi_for_age(
        bmi,
        student.birth_date,
        student.sex,
        evaluated_on,
    )
    score, level = score_diabetes_risk(answers)
    recommendations = build_recommendations(
        interpretation,
        level,
        student,
    )

    return Evaluation(
        student=student,
        measurements=measurements,
        bmi=bmi,
        bmi_interpretation=interpretation,
        questionnaire_score=score,
        questionnaire_level=level,
        recommendations=recommendations,
        created_at=evaluated_on or date.today(),
    )
