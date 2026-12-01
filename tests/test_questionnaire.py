from core.questionnaire import RiskAnswers, score_diabetes_risk


def test_low_risk_answers():
    answers = RiskAnswers(False, True, True, False, True)
    score, level = score_diabetes_risk(answers)
    assert score == 0
    assert "Bajo" in level


def test_high_risk_answers():
    answers = RiskAnswers(True, False, False, True, False)
    score, level = score_diabetes_risk(answers)
    assert score == 8
    assert "Elevado" in level
