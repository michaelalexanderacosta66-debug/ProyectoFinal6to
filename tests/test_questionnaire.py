import pytest

from core.questionnaire import WELLNESS_QUESTIONS, WellnessAnswers


def example_answers(**overrides):
    values = {field: options[0][0] for field, _, options in WELLNESS_QUESTIONS}
    values.update(overrides)
    return WellnessAnswers(**values)


def test_questionnaire_has_multiple_choices_for_each_habit():
    assert len(WELLNESS_QUESTIONS) == 9
    assert all(len(options) >= 3 for _, _, options in WELLNESS_QUESTIONS)
    assert len(example_answers().__dataclass_fields__) == 9


def test_answers_reject_unknown_option_values():
    with pytest.raises(ValueError, match="activity_frequency"):
        example_answers(activity_frequency="daily")
