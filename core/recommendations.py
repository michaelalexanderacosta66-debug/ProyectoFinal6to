from datetime import date

from core.health import age_in_years
from core.models import Student


def build_recommendations(
    interpretation: str,
    questionnaire_level: str,
    student: Student,
) -> tuple[str, ...]:
    items = [
        "Mantén una alimentación variada con verduras, frutas, proteínas y granos.",
        "Consume agua con regularidad y limita bebidas azucaradas.",
        "Realiza actividad física apropiada a tu edad de forma progresiva.",
        "Mantén horarios regulares de sueño y descansos adecuados.",
    ]
    age = age_in_years(student.birth_date)
    if age < 18:
        items.append(
            "Si tienes inquietudes sobre tu crecimiento o alimentación, "
            "consulta con un profesional de salud que acompañe a menores."
        )
    if "Elevado" in questionnaire_level:
        items.append(
            "Considera conversar con un profesional de salud sobre tus factores "
            "de riesgo; este resultado no es un diagnóstico."
        )
    if "Obesidad" in interpretation or "Sobrepeso" in interpretation:
        items.append(
            "No hagas dietas restrictivas por iniciativa propia; busca orientación "
            "profesional para hábitos sostenibles."
        )
    return tuple(items)
