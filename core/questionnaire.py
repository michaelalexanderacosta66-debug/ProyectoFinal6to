from dataclasses import dataclass


@dataclass(frozen=True)
class RiskAnswers:
    family_history: bool
    physically_active: bool
    balanced_diet: bool
    sugary_drinks_often: bool
    adequate_sleep: bool


def score_diabetes_risk(answers: RiskAnswers) -> tuple[int, str]:
    """Escala educativa propia; no es una herramienta clínica validada."""
    score = 0
    score += 2 if answers.family_history else 0
    score += 0 if answers.physically_active else 2
    score += 0 if answers.balanced_diet else 1
    score += 2 if answers.sugary_drinks_often else 0
    score += 0 if answers.adequate_sleep else 1

    if score <= 2:
        level = "Bajo dentro de esta escala orientativa"
    elif score <= 5:
        level = "Moderado dentro de esta escala orientativa"
    else:
        level = "Elevado dentro de esta escala orientativa"
    return score, level
