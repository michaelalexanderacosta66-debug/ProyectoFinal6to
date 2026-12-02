from datetime import date

from core.health import age_in_years
from core.models import PlanItem, Student
from core.questionnaire import WellnessAnswers


_MOVEMENTS = {
    "walking": "caminar",
    "dancing": "bailar",
    "cycling": "andar en bicicleta",
    "sports": "practicar el deporte que te guste",
    "stretching": "hacer estiramientos suaves",
    "other": "elegir otro movimiento que disfrutes",
}


def build_wellness_plan(
    answers: WellnessAnswers,
    student: Student,
    on_date: date | None = None,
) -> tuple[PlanItem, ...]:
    movement = _MOVEMENTS[answers.movement_preference]
    movement_plans = {
        "rarely": (
            "Empieza con algo pequeño",
            f"Prueba {movement} a un ritmo cómodo. Puedes parar o cambiar de actividad si no te sienta bien.",
            "Elige dos momentos flexibles esta semana.",
        ),
        "some_days": (
            "Conserva lo que ya te funciona",
            f"Mantén {movement} u otra actividad que disfrutes y alterna con pausas.",
            "Aprovecha los días que ya tienes disponibles.",
        ),
        "often": (
            "Varía y deja espacio para descansar",
            f"Alterna {movement} con otras actividades agradables; no hace falta aumentar la intensidad.",
            "Sigue un ritmo cómodo y reserva tiempo para descansar.",
        ),
    }
    movement_title, movement_action, movement_cadence = movement_plans[
        answers.activity_frequency
    ]

    meal_plans = {
        "regular": (
            "Mantén horarios que te resulten prácticos",
            "Continúa con una rutina flexible que encaje con tus clases y actividades.",
            "A lo largo de la semana.",
        ),
        "sometimes_skip": (
            "Prepara una alternativa sencilla",
            "Si puedes, piensa en una opción fácil de llevar para los días con poco tiempo.",
            "Tenla en cuenta para los días más ocupados.",
        ),
        "often_skip": (
            "Busca apoyo para organizar tus comidas",
            "Si a menudo no logras comer a tus horas, conversa con una persona adulta de confianza para encontrar opciones que se ajusten a tu rutina.",
            "Empieza por identificar los días en que más lo necesitas.",
        ),
    }
    meal_title, meal_action, meal_cadence = meal_plans[answers.meal_rhythm]

    produce_plans = {
        "most_days": (
            "Sigue buscando variedad",
            "Mantén frutas y verduras que te gusten dentro de las comidas que ya haces.",
            "Prueba opciones distintas cuando estén disponibles.",
        ),
        "some_days": (
            "Añade una opción que disfrutes",
            "Cuando puedas, incluye una fruta o verdura en una comida habitual.",
            "Elige una comida de esta semana para probarlo.",
        ),
        "rarely": (
            "Prueba un cambio pequeño",
            "Si tienes acceso, escoge una fruta o verdura sencilla que te guste; no necesitas cambiar toda tu alimentación.",
            "Empieza con una opción, según disponibilidad.",
        ),
    }
    produce_title, produce_action, produce_cadence = produce_plans[
        answers.fruit_vegetable_frequency
    ]

    drink_plans = {
        "mostly_water": (
            "Continúa con una hidratación flexible",
            "Ten agua disponible y bebe según tu sed, actividad y clima; las necesidades varían.",
            "A lo largo del día, sin una meta fija.",
        ),
        "mixed": (
            "Incluye agua entre tus opciones",
            "Puedes alternar agua con otras bebidas cuando te resulte cómodo.",
            "Prueba tener agua a mano en una actividad diaria.",
        ),
        "often_sugary": (
            "Prueba una alternativa cuando te apetezca",
            "Si quieres, cambia alguna bebida azucarada por agua; no hace falta prohibirte alimentos o bebidas.",
            "Empieza con una ocasión que te resulte sencilla.",
        ),
    }
    drink_title, drink_action, drink_cadence = drink_plans[answers.drink_habit]

    sleep_plans = {
        "rested": (
            "Cuida la rutina que ya te ayuda",
            "Mantén las actividades tranquilas que suelen ayudarte a descansar.",
            "Repite lo que te funciona antes de dormir.",
        ),
        "variable": (
            "Busca una señal de cierre del día",
            "Prueba una actividad calmada y una hora de descanso parecida cuando tu rutina lo permita.",
            "Elige una rutina breve para los días de clase.",
        ),
        "difficult": (
            "Pide apoyo si el descanso sigue costando",
            "Puedes probar una rutina tranquila antes de dormir. Si la dificultad persiste o afecta tu día, coméntalo con una persona de confianza o un profesional.",
            "Prueba una rutina sencilla y observa cómo te sientes.",
        ),
    }
    sleep_title, sleep_action, sleep_cadence = sleep_plans[answers.sleep_quality]

    break_plans = {
        "often": (
            "Conserva tus pausas",
            "Sigue alternando el tiempo de pantalla o estudio con momentos para moverte y mirar a lo lejos.",
            "Mantén las pausas que ya haces.",
        ),
        "sometimes": (
            "Asocia una pausa a un cambio de actividad",
            "Al terminar una tarea, levántate un momento, estírate suavemente o descansa la vista.",
            "Prueba hacerlo al cambiar de asignatura.",
        ),
        "rarely": (
            "Agrega pausas pequeñas",
            "Pon un recordatorio amable para levantarte o descansar la vista entre tareas.",
            "Empieza con una pausa en una sesión de estudio.",
        ),
    }
    break_title, break_action, break_cadence = break_plans[answers.screen_breaks]

    support_plans = {
        "often": (
            "Mantén tus espacios de apoyo",
            "Continúa con las actividades o personas que te ayudan a sentirte acompañado.",
            "Reserva tiempo para algo que disfrutes.",
        ),
        "sometimes": (
            "Elige una pausa que te haga bien",
            "Prueba una actividad tranquila, un pasatiempo o hablar con alguien de confianza.",
            "Busca un momento breve en un día ocupado.",
        ),
        "rarely": (
            "No tienes que resolver todo a solas",
            "Si te sientes abrumado, identifica una persona de confianza con quien puedas conversar.",
            "Pedir apoyo es una opción cuando lo necesites.",
        ),
    }
    support_title, support_action, support_cadence = support_plans[
        answers.stress_support
    ]

    plan = [
        PlanItem("Movimiento", movement_title, movement_action, movement_cadence),
        PlanItem("Alimentación", meal_title, meal_action, meal_cadence),
        PlanItem("Variedad", produce_title, produce_action, produce_cadence),
        PlanItem("Hidratación", drink_title, drink_action, drink_cadence),
        PlanItem("Descanso", sleep_title, sleep_action, sleep_cadence),
        PlanItem("Pausas", break_title, break_action, break_cadence),
        PlanItem("Bienestar emocional", support_title, support_action, support_cadence),
    ]

    if answers.family_history == "yes":
        plan.append(
            PlanItem(
                "Contexto familiar",
                "Un antecedente no es un diagnóstico",
                "Si lo deseas, puedes comentar tus antecedentes familiares con un profesional durante un chequeo preventivo.",
                "Solo si te resulta útil o tienes preguntas.",
            )
        )

    if answers.family_history == "unsure":
        plan.append(
            PlanItem(
                "Contexto familiar",
                "No necesitas adivinar",
                "Si te interesa conocer tus antecedentes, puedes conversarlo con tu familia; no es necesario responder para recibir orientación.",
                "Opcional.",
            )
        )

    if age_in_years(student.birth_date, on_date) < 18:
        plan.append(
            PlanItem(
                "Orientación para menores",
                "Consulta tus dudas con apoyo",
                "El IMC por sí solo no clasifica a menores. Si te preocupa tu crecimiento o alimentación, conversa con una persona adulta de confianza y un profesional de salud.",
                "Cuando tengas una inquietud; no es una urgencia ni un diagnóstico.",
            )
        )

    return tuple(plan)
