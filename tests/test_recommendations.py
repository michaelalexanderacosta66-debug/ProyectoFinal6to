from datetime import date

from core.models import Student
from core.questionnaire import WellnessAnswers
from core.recommendations import build_wellness_plan


def test_plan_varies_with_movement_choice_and_family_context():
    student = Student("DEMO-01", date(2000, 1, 1), "unspecified")
    answers = WellnessAnswers(
        activity_frequency="rarely",
        movement_preference="dancing",
        meal_rhythm="regular",
        fruit_vegetable_frequency="most_days",
        drink_habit="mostly_water",
        sleep_quality="rested",
        screen_breaks="often",
        stress_support="often",
        family_history="yes",
    )

    plan = build_wellness_plan(answers, student, date(2026, 1, 1))
    movement = next(item for item in plan if item.focus == "Movimiento")
    family_context = next(item for item in plan if item.focus == "Contexto familiar")

    assert "bailar" in movement.action
    assert "dos momentos" in movement.cadence
    assert "no es un diagnóstico" in family_context.title.lower()
    assert not any(item.focus == "Orientación para menores" for item in plan)
