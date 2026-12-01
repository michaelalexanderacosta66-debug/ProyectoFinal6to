from datetime import date


def validate_weight(weight_kg: float) -> float:
    if not 20 <= weight_kg <= 300:
        raise ValueError("El peso debe estar entre 20 y 300 kg.")
    return round(weight_kg, 2)


def validate_height(height_cm: float) -> float:
    if not 50 <= height_cm <= 230:
        raise ValueError("La estatura debe estar entre 50 y 230 cm.")
    return round(height_cm, 1)


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    weight_kg = validate_weight(weight_kg)
    height_cm = validate_height(height_cm)
    return round(weight_kg / ((height_cm / 100) ** 2), 1)


def age_in_years(birth_date: date, on_date: date | None = None) -> int:
    today = on_date or date.today()
    if birth_date > today:
        raise ValueError("La fecha de nacimiento no puede ser futura.")
    years = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        years -= 1
    return years


def interpret_adult_bmi(bmi: float) -> str:
    if bmi < 18.5:
        return "Bajo peso"
    if bmi < 25:
        return "Rango de referencia"
    if bmi < 30:
        return "Sobrepeso"
    return "Obesidad"


def interpret_bmi_for_age(
    bmi: float, birth_date: date, sex: str, on_date: date | None = None
) -> str:
    age = age_in_years(birth_date, on_date)
    if age >= 18:
        return interpret_adult_bmi(bmi)
    if sex not in ("female", "male", "unspecified"):
        raise ValueError("El sexo seleccionado no es válido.")
    return (
        "Menor de 18 años: requiere evaluación con tablas oficiales de "
        "crecimiento OMS por edad y sexo; el IMC aislado no clasifica "
        "automáticamente a menores."
    )
