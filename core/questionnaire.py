from dataclasses import dataclass


WELLNESS_QUESTIONS: tuple[
    tuple[str, str, tuple[tuple[str, str], ...]], ...
] = (
    (
        "activity_frequency",
        "¿Cuántos días a la semana haces alguna actividad que disfrutas?",
        (
            ("rarely", "0–1 días"),
            ("some_days", "2–3 días"),
            ("often", "4 o más días"),
        ),
    ),
    (
        "movement_preference",
        "¿Qué tipo de movimiento prefieres?",
        (
            ("walking", "Caminar"),
            ("dancing", "Bailar"),
            ("cycling", "Andar en bicicleta"),
            ("sports", "Practicar un deporte"),
            ("stretching", "Estiramientos o movilidad suave"),
            ("other", "Otra actividad"),
        ),
    ),
    (
        "meal_rhythm",
        "¿Cómo suelen ser tus horarios de comida?",
        (
            ("regular", "Bastante regulares"),
            ("sometimes_skip", "A veces se me pasa una comida"),
            ("often_skip", "A menudo no logro comer a mis horas"),
        ),
    ),
    (
        "fruit_vegetable_frequency",
        "¿Con qué frecuencia incluyes frutas o verduras?",
        (
            ("most_days", "La mayoría de los días"),
            ("some_days", "Algunos días"),
            ("rarely", "Pocas veces"),
        ),
    ),
    (
        "drink_habit",
        "¿Qué sueles beber durante el día?",
        (
            ("mostly_water", "Principalmente agua"),
            ("mixed", "Agua y otras bebidas"),
            ("often_sugary", "Bebidas azucaradas con frecuencia"),
        ),
    ),
    (
        "sleep_quality",
        "¿Cómo sientes tu descanso últimamente?",
        (
            ("rested", "Generalmente descanso bien"),
            ("variable", "Varía según el día"),
            ("difficult", "A menudo me cuesta descansar"),
        ),
    ),
    (
        "screen_breaks",
        "¿Con qué frecuencia haces pausas al estudiar o usar pantallas?",
        (
            ("often", "Con frecuencia"),
            ("sometimes", "A veces"),
            ("rarely", "Casi nunca"),
        ),
    ),
    (
        "stress_support",
        "¿Qué tan seguido encuentras un momento para relajarte o pedir apoyo?",
        (
            ("often", "A menudo"),
            ("sometimes", "A veces"),
            ("rarely", "Pocas veces"),
        ),
    ),
    (
        "family_history",
        "Antecedentes familiares de diabetes (opcional)",
        (
            ("yes", "Sí"),
            ("no", "No"),
            ("unsure", "No lo sé"),
            ("prefer_not_to_say", "Prefiero no responder"),
        ),
    ),
)


@dataclass(frozen=True)
class WellnessAnswers:
    activity_frequency: str
    movement_preference: str
    meal_rhythm: str
    fruit_vegetable_frequency: str
    drink_habit: str
    sleep_quality: str
    screen_breaks: str
    stress_support: str
    family_history: str

    def __post_init__(self) -> None:
        for field_name, _, options in WELLNESS_QUESTIONS:
            allowed_values = {value for value, _ in options}
            if getattr(self, field_name) not in allowed_values:
                raise ValueError(f"Respuesta inválida para «{field_name}».")
