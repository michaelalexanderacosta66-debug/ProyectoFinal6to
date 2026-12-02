from datetime import date

from core.evaluation import create_evaluation
from core.models import Measurements, Student
from core.questionnaire import WELLNESS_QUESTIONS, WellnessAnswers


def example_answers():
    return WellnessAnswers(
        activity_frequency="rarely",
        movement_preference="walking",
        meal_rhythm="sometimes_skip",
        fruit_vegetable_frequency="some_days",
        drink_habit="mixed",
        sleep_quality="variable",
        screen_breaks="sometimes",
        stress_support="sometimes",
        family_history="unsure",
    )


def test_create_evaluation_keeps_minor_results_contextual():
    student = Student("DEMO-01", date(2010, 1, 1), "female")
    measurements = Measurements(weight_kg=60, height_cm=160)
    answers = example_answers()

    evaluation = create_evaluation(
        student,
        measurements,
        answers,
        evaluated_on=date(2026, 1, 1),
    )

    assert evaluation.bmi == 23.4
    assert "Menor de 18 años" in evaluation.bmi_interpretation
    assert evaluation.created_at == date(2026, 1, 1)
    assert any(item.focus == "Orientación para menores" for item in evaluation.wellness_plan)
    assert any(item.focus == "Contexto familiar" for item in evaluation.wellness_plan)
    assert len(evaluation.wellness_plan) == len(WELLNESS_QUESTIONS)
