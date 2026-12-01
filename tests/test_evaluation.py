from datetime import date

from core.evaluation import create_evaluation
from core.models import Measurements, Student
from core.questionnaire import RiskAnswers


def test_create_evaluation_keeps_minor_results_contextual():
    student = Student("DEMO-01", date(2010, 1, 1), "female")
    measurements = Measurements(weight_kg=60, height_cm=160)
    answers = RiskAnswers(False, True, True, False, True)

    evaluation = create_evaluation(
        student,
        measurements,
        answers,
        evaluated_on=date(2026, 1, 1),
    )

    assert evaluation.bmi == 23.4
    assert "Menor de 18 años" in evaluation.bmi_interpretation
    assert evaluation.created_at == date(2026, 1, 1)
