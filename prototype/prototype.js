const screenIds = [
  "inicio",
  "identificacion",
  "mediciones",
  "cuestionario",
  "resultados",
];
const flowStepIds = screenIds.slice(1);

const state = {
  weightKg: null,
  heightCm: null,
  birthDate: null,
  sex: "unspecified",
};

const screens = screenIds.map((id) => document.getElementById(id));
const stepAnnouncement = document.getElementById("step-announcement");
const birthDateInput = document.getElementById("birth-date");
const stepProgress = document.getElementById("step-progress");
const stepStatus = document.getElementById("step-status");
const stepTrack = document.getElementById("step-track");
const stepProgressFill = document.getElementById("step-progress-fill");
const metricAnimationFrames = new Map();
const reducedMotionPreference = window.matchMedia(
  "(prefers-reduced-motion: reduce)",
);

function showScreen(screenId) {
  screens.forEach((screen) => {
    screen.hidden = screen.id !== screenId;
  });
  const screen = document.getElementById(screenId);
  const heading = screen.querySelector("h1, h2").textContent;
  const step = flowStepIds.indexOf(screenId) + 1;
  stepProgress.hidden = step === 0;
  if (step > 0) {
    const progressText = `Paso ${step} de ${flowStepIds.length} · ${heading}`;
    stepStatus.textContent = progressText;
    stepTrack.setAttribute("aria-valuenow", String(step));
    stepTrack.setAttribute("aria-valuetext", progressText);
    stepProgressFill.style.transform = `scaleX(${step / flowStepIds.length})`;
  }
  stepAnnouncement.textContent =
    step > 0 ? `${heading}, paso ${step} de 4` : heading;
  window.scrollTo({
    top: 0,
    behavior: reducedMotionPreference.matches ? "auto" : "smooth",
  });
}

function ageAt(birthDate, today = new Date()) {
  let age = today.getFullYear() - birthDate.getFullYear();
  const beforeBirthday =
    today.getMonth() < birthDate.getMonth() ||
    (today.getMonth() === birthDate.getMonth() &&
      today.getDate() < birthDate.getDate());
  if (beforeBirthday) age -= 1;
  return age;
}

function bmiInterpretation(bmi, age) {
  if (age < 18) {
    return (
      "Menor de 18 años: requiere evaluación con tablas oficiales de " +
      "crecimiento por edad y sexo. El IMC aislado no clasifica a menores."
    );
  }
  if (bmi < 18.5) return "Bajo peso";
  if (bmi < 25) return "Rango de referencia";
  if (bmi < 30) return "Sobrepeso";
  return "Obesidad";
}

function animateMetric(elementId, metricTitle, target, unit) {
  const element = document.getElementById(elementId);
  const previousFrame = metricAnimationFrames.get(elementId);
  if (previousFrame !== undefined) cancelAnimationFrame(previousFrame);

  const finalValue = `${target.toFixed(1)}${unit ? ` ${unit}` : ""}`;
  element.setAttribute("aria-label", `${metricTitle}: ${finalValue}`);
  const renderValue = (value) => {
    element.textContent = `${value.toFixed(1)}${unit ? ` ${unit}` : ""}`;
  };
  if (reducedMotionPreference.matches) {
    renderValue(target);
    return;
  }

  const startedAt = performance.now();
  const duration = 900;
  const update = (timestamp) => {
    const progress = Math.min((timestamp - startedAt) / duration, 1);
    const easedProgress = 1 - (1 - progress) ** 3;
    renderValue(target * easedProgress);
    if (progress < 1) {
      metricAnimationFrames.set(
        elementId,
        requestAnimationFrame(update),
      );
    } else {
      metricAnimationFrames.delete(elementId);
    }
  };
  metricAnimationFrames.set(elementId, requestAnimationFrame(update));
}

function renderWellnessPlan(recommendations) {
  const planList = document.getElementById("wellness-plan");
  const counter = document.getElementById("plan-counter");
  const progress = document.getElementById("plan-progress");
  const progressFill = document.getElementById("plan-progress-fill");
  const total = recommendations.length;

  function updateProgress(index) {
    const current = index + 1;
    const focus = recommendations[index].focus.toLocaleUpperCase("es");
    counter.textContent =
      `SUGERENCIA ${String(current).padStart(2, "0")} DE ` +
      `${String(total).padStart(2, "0")} · ${focus}`;
    progress.setAttribute("aria-valuemax", String(total));
    progress.setAttribute("aria-valuenow", String(current));
    progress.setAttribute(
      "aria-valuetext",
      `Sugerencia ${current} de ${total}: ${recommendations[index].focus}`,
    );
    progressFill.style.transform = `scaleX(${current / total})`;
  }

  const cards = recommendations.map((entry, index) => {
    const card = document.createElement("details");
    card.className = "plan-card";
    card.dataset.planIndex = String(index);
    card.open = index === 0;

    const summary = document.createElement("summary");
    const focus = document.createElement("span");
    focus.className = "plan-focus";
    focus.textContent = entry.focus;
    const heading = document.createElement("strong");
    heading.textContent = entry.title;
    summary.append(focus, heading);

    const action = document.createElement("p");
    action.textContent = entry.action;
    const cadence = document.createElement("p");
    cadence.className = "plan-cadence";
    cadence.textContent = entry.cadence;

    card.addEventListener("toggle", () => {
      if (card.open) updateProgress(index);
    });
    card.append(summary, action, cadence);
    return card;
  });

  planList.replaceChildren(...cards);
  if (total > 0) {
    updateProgress(0);
  } else {
    counter.textContent = "No hay sugerencias disponibles.";
    progress.setAttribute("aria-valuemax", "1");
    progress.setAttribute("aria-valuenow", "0");
    progress.removeAttribute("aria-valuetext");
    progressFill.style.transform = "scaleX(0)";
  }
}

function makeWellnessPlan(answers, age) {
  const movement = {
    walking: "caminar",
    dancing: "bailar",
    cycling: "andar en bicicleta",
    sports: "practicar el deporte que te guste",
    stretching: "hacer estiramientos suaves",
    other: "elegir otro movimiento que disfrutes",
  }[answers.movementPreference];
  const movementPlan = {
    rarely: [
      "Empieza con algo pequeño",
      `Prueba ${movement} a un ritmo cómodo. Puedes parar o cambiar de actividad si no te sienta bien.`,
      "Elige dos momentos flexibles esta semana.",
    ],
    some_days: [
      "Conserva lo que ya te funciona",
      `Mantén ${movement} u otra actividad que disfrutes y alterna con pausas.`,
      "Aprovecha los días que ya tienes disponibles.",
    ],
    often: [
      "Varía y deja espacio para descansar",
      `Alterna ${movement} con otras actividades agradables; no hace falta aumentar la intensidad.`,
      "Sigue un ritmo cómodo y reserva tiempo para descansar.",
    ],
  }[answers.activityFrequency];

  const plans = [
    {
      focus: "Movimiento",
      title: movementPlan[0],
      action: movementPlan[1],
      cadence: movementPlan[2],
    },
    {
      focus: "Alimentación",
      title: {
        regular: "Mantén horarios que te resulten prácticos",
        sometimes_skip: "Prepara una alternativa sencilla",
        often_skip: "Busca apoyo para organizar tus comidas",
      }[answers.mealRhythm],
      action: {
        regular:
          "Continúa con una rutina flexible que encaje con tus clases y actividades.",
        sometimes_skip:
          "Si puedes, piensa en una opción fácil de llevar para los días con poco tiempo.",
        often_skip:
          "Si a menudo no logras comer a tus horas, conversa con una persona adulta de confianza para encontrar opciones que se ajusten a tu rutina.",
      }[answers.mealRhythm],
      cadence: {
        regular: "A lo largo de la semana.",
        sometimes_skip: "Tenla en cuenta para los días más ocupados.",
        often_skip: "Empieza por identificar los días en que más lo necesitas.",
      }[answers.mealRhythm],
    },
    {
      focus: "Variedad",
      title: {
        most_days: "Sigue buscando variedad",
        some_days: "Añade una opción que disfrutes",
        rarely: "Prueba un cambio pequeño",
      }[answers.fruitVegetableFrequency],
      action: {
        most_days:
          "Mantén frutas y verduras que te gusten dentro de las comidas que ya haces.",
        some_days:
          "Cuando puedas, incluye una fruta o verdura en una comida habitual.",
        rarely:
          "Si tienes acceso, escoge una fruta o verdura sencilla que te guste; no necesitas cambiar toda tu alimentación.",
      }[answers.fruitVegetableFrequency],
      cadence: {
        most_days: "Prueba opciones distintas cuando estén disponibles.",
        some_days: "Elige una comida de esta semana para probarlo.",
        rarely: "Empieza con una opción, según disponibilidad.",
      }[answers.fruitVegetableFrequency],
    },
    {
      focus: "Hidratación",
      title: {
        mostly_water: "Continúa con una hidratación flexible",
        mixed: "Incluye agua entre tus opciones",
        often_sugary: "Prueba una alternativa cuando te apetezca",
      }[answers.drinkHabit],
      action: {
        mostly_water:
          "Ten agua disponible y bebe según tu sed, actividad y clima; las necesidades varían.",
        mixed:
          "Puedes alternar agua con otras bebidas cuando te resulte cómodo.",
        often_sugary:
          "Si quieres, cambia alguna bebida azucarada por agua; no hace falta prohibirte alimentos o bebidas.",
      }[answers.drinkHabit],
      cadence: {
        mostly_water: "A lo largo del día, sin una meta fija.",
        mixed: "Prueba tener agua a mano en una actividad diaria.",
        often_sugary: "Empieza con una ocasión que te resulte sencilla.",
      }[answers.drinkHabit],
    },
    {
      focus: "Descanso",
      title: {
        rested: "Cuida la rutina que ya te ayuda",
        variable: "Busca una señal de cierre del día",
        difficult: "Pide apoyo si el descanso sigue costando",
      }[answers.sleepQuality],
      action: {
        rested:
          "Mantén las actividades tranquilas que suelen ayudarte a descansar.",
        variable:
          "Prueba una actividad calmada y una hora de descanso parecida cuando tu rutina lo permita.",
        difficult:
          "Puedes probar una rutina tranquila antes de dormir. Si la dificultad persiste o afecta tu día, coméntalo con una persona de confianza o un profesional.",
      }[answers.sleepQuality],
      cadence: {
        rested: "Repite lo que te funciona antes de dormir.",
        variable: "Elige una rutina breve para los días de clase.",
        difficult: "Prueba una rutina sencilla y observa cómo te sientes.",
      }[answers.sleepQuality],
    },
    {
      focus: "Pausas",
      title: {
        often: "Conserva tus pausas",
        sometimes: "Asocia una pausa a un cambio de actividad",
        rarely: "Agrega pausas pequeñas",
      }[answers.screenBreaks],
      action: {
        often:
          "Sigue alternando el tiempo de pantalla o estudio con momentos para moverte y mirar a lo lejos.",
        sometimes:
          "Al terminar una tarea, levántate un momento, estírate suavemente o descansa la vista.",
        rarely:
          "Pon un recordatorio amable para levantarte o descansar la vista entre tareas.",
      }[answers.screenBreaks],
      cadence: {
        often: "Mantén las pausas que ya haces.",
        sometimes: "Prueba hacerlo al cambiar de asignatura.",
        rarely: "Empieza con una pausa en una sesión de estudio.",
      }[answers.screenBreaks],
    },
    {
      focus: "Bienestar emocional",
      title: {
        often: "Mantén tus espacios de apoyo",
        sometimes: "Elige una pausa que te haga bien",
        rarely: "No tienes que resolver todo a solas",
      }[answers.stressSupport],
      action: {
        often:
          "Continúa con las actividades o personas que te ayudan a sentirte acompañado.",
        sometimes:
          "Prueba una actividad tranquila, un pasatiempo o hablar con alguien de confianza.",
        rarely:
          "Si te sientes abrumado, identifica una persona de confianza con quien puedas conversar.",
      }[answers.stressSupport],
      cadence: {
        often: "Reserva tiempo para algo que disfrutes.",
        sometimes: "Busca un momento breve en un día ocupado.",
        rarely: "Pedir apoyo es una opción cuando lo necesites.",
      }[answers.stressSupport],
    },
  ];

  if (answers.familyHistory === "yes") {
    plans.push({
      focus: "Contexto familiar",
      title: "Un antecedente no es un diagnóstico",
      action:
        "Si lo deseas, puedes comentar tus antecedentes familiares con un profesional durante un chequeo preventivo.",
      cadence: "Solo si te resulta útil o tienes preguntas.",
    });
  } else if (answers.familyHistory === "unsure") {
    plans.push({
      focus: "Contexto familiar",
      title: "No necesitas adivinar",
      action:
        "Si te interesa conocer tus antecedentes, puedes conversarlo con tu familia; no es necesario responder para recibir orientación.",
      cadence: "Opcional.",
    });
  }

  if (age < 18) {
    plans.push({
      focus: "Orientación para menores",
      title: "Consulta tus dudas con apoyo",
      action:
        "El IMC por sí solo no clasifica a menores. Si te preocupa tu crecimiento o alimentación, conversa con una persona adulta de confianza y un profesional de salud.",
      cadence: "Cuando tengas una inquietud; no es una urgencia ni un diagnóstico.",
    });
  }

  return plans;
}

document.querySelectorAll("[data-go]").forEach((button) => {
  button.addEventListener("click", () => showScreen(button.dataset.go));
});

document
  .getElementById("identification-form")
  .addEventListener("submit", (event) => {
    event.preventDefault();
    const today = new Date();
    const selectedDate = new Date(`${birthDateInput.value}T00:00:00`);
    const error = document.getElementById("identification-error");
    if (!birthDateInput.value || selectedDate >= new Date(today.toDateString())) {
      error.textContent = "Selecciona una fecha de nacimiento anterior a hoy.";
      birthDateInput.focus();
      return;
    }
    state.birthDate = selectedDate;
    state.sex = document.getElementById("student-sex").value;
    error.textContent = "";
    showScreen("mediciones");
  });

document.getElementById("measure-button").addEventListener("click", () => {
  state.weightKg = Number((52 + Math.random() * 36).toFixed(1));
  state.heightCm = Number((150 + Math.random() * 34).toFixed(1));
  const metricCards = document.querySelectorAll(
    ".measurement-metrics .metric",
  );
  metricCards.forEach((card) => {
    card.classList.remove("is-ready");
    requestAnimationFrame(() => card.classList.add("is-ready"));
  });
  document.getElementById("weight-value").textContent =
    `${state.weightKg.toFixed(1)} kg`;
  document.getElementById("height-value").textContent =
    `${state.heightCm.toFixed(1)} cm`;
  document.getElementById("measurement-status").textContent =
    "Lecturas simuladas para esta demostración. Puedes repetirlas cuando quieras.";
  document.getElementById("measure-button").textContent = "Volver a simular";
  document.getElementById("measure-continue").disabled = false;
});

document
  .getElementById("questionnaire-form")
  .addEventListener("submit", (event) => {
    event.preventDefault();
    const age = ageAt(state.birthDate);
    const bmi = state.weightKg / (state.heightCm / 100) ** 2;
    const roundedBmi = Number(bmi.toFixed(1));
    const interpretation = bmiInterpretation(roundedBmi, age);
    const interpretationSentence = interpretation.endsWith(".")
      ? interpretation
      : `${interpretation}.`;
    document.getElementById("result-summary").textContent =
      `Interpretación orientativa: ${interpretationSentence} ` +
      "Las sugerencias son generales y no constituyen un diagnóstico.";
    document.getElementById("bmi-explanation").textContent =
      "El IMC relaciona peso y estatura; no mide por sí solo tu salud ni " +
      "es un diagnóstico. Para menores de 18 años se utilizan tablas de " +
      "crecimiento por edad y sexo.";
    document.querySelectorAll(".result-metric").forEach((card) => {
      card.classList.remove("is-ready");
      requestAnimationFrame(() => card.classList.add("is-ready"));
    });
    animateMetric("result-weight", "Peso", state.weightKg, "kg");
    animateMetric("result-height", "Estatura", state.heightCm, "cm");
    animateMetric("result-bmi", "IMC informativo", roundedBmi, "");
    const answers = {
      activityFrequency: document.getElementById("activity-frequency").value,
      movementPreference: document.getElementById("movement-preference").value,
      mealRhythm: document.getElementById("meal-rhythm").value,
      fruitVegetableFrequency: document.getElementById(
        "fruit-vegetable-frequency",
      ).value,
      drinkHabit: document.getElementById("drink-habit").value,
      sleepQuality: document.getElementById("sleep-quality").value,
      screenBreaks: document.getElementById("screen-breaks").value,
      stressSupport: document.getElementById("stress-support").value,
      familyHistory: document.getElementById("family-history").value,
    };
    renderWellnessPlan(makeWellnessPlan(answers, age));
    showScreen("resultados");
  });

document.getElementById("print-plan").addEventListener("click", () => {
  window.print();
});

document.getElementById("restart-button").addEventListener("click", () => {
  for (const frame of metricAnimationFrames.values()) {
    cancelAnimationFrame(frame);
  }
  metricAnimationFrames.clear();
  document.getElementById("identification-form").reset();
  document.getElementById("questionnaire-form").reset();
  document.getElementById("student-code").value = "DEMO-ESTUDIANTE-01";
  document.getElementById("weight-value").textContent = "—";
  document.getElementById("height-value").textContent = "—";
  document.getElementById("measurement-status").textContent = "";
  document.getElementById("measure-continue").disabled = true;
  document.getElementById("result-summary").textContent = "";
  document.getElementById("result-weight").textContent = "";
  document.getElementById("result-height").textContent = "";
  document.getElementById("result-bmi").textContent = "";
  document.querySelectorAll(".result-metric").forEach((card) => {
    card.classList.remove("is-ready");
  });
  document.getElementById("plan-counter").textContent =
    "Abre una sugerencia para explorarla.";
  document.getElementById("plan-progress").setAttribute("aria-valuemax", "1");
  document.getElementById("plan-progress").setAttribute("aria-valuenow", "0");
  document.getElementById("plan-progress").removeAttribute("aria-valuetext");
  document.getElementById("plan-progress-fill").style.transform = "scaleX(0)";
  document.getElementById("wellness-plan").replaceChildren();
  state.weightKg = null;
  state.heightCm = null;
  state.birthDate = null;
  state.sex = "unspecified";
  showScreen("inicio");
});

birthDateInput.value = (() => {
  const date = new Date();
  date.setFullYear(date.getFullYear() - 16);
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
})();
