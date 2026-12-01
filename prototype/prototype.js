const screenIds = [
  "inicio",
  "identificacion",
  "mediciones",
  "cuestionario",
  "resultados",
];

const state = {
  weightKg: null,
  heightCm: null,
  birthDate: null,
  sex: "unspecified",
};

const screens = screenIds.map((id) => document.getElementById(id));
const stepAnnouncement = document.getElementById("step-announcement");
const birthDateInput = document.getElementById("birth-date");

function showScreen(screenId) {
  screens.forEach((screen) => {
    screen.hidden = screen.id !== screenId;
  });
  const index = screenIds.indexOf(screenId);
  stepAnnouncement.textContent =
    `${screens[index].querySelector("h1, h2").textContent}, paso ${index + 1} de 5`;
  window.scrollTo({ top: 0, behavior: "smooth" });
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

function riskScore() {
  return (
    (document.getElementById("family-history").checked ? 2 : 0) +
    (document.getElementById("physical-activity").checked ? 0 : 2) +
    (document.getElementById("balanced-diet").checked ? 0 : 1) +
    (document.getElementById("sugary-drinks").checked ? 2 : 0) +
    (document.getElementById("adequate-sleep").checked ? 0 : 1)
  );
}

function riskLevel(score) {
  if (score <= 2) return "Bajo dentro de esta escala orientativa";
  if (score <= 5) return "Moderado dentro de esta escala orientativa";
  return "Elevado dentro de esta escala orientativa";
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

function makeRecommendations(interpretation, level, age) {
  const items = [
    "Mantén una alimentación variada con verduras, frutas, proteínas y granos.",
    "Consume agua con regularidad y limita bebidas azucaradas.",
    "Realiza actividad física apropiada a tu edad de forma progresiva.",
    "Mantén horarios regulares de sueño y descansos adecuados.",
  ];
  if (age < 18) {
    items.push(
      "Si tienes inquietudes sobre crecimiento o alimentación, consulta con " +
        "un profesional de salud que acompañe a menores.",
    );
  }
  if (level.startsWith("Elevado")) {
    items.push(
      "Considera conversar con un profesional de salud sobre tus factores de " +
        "riesgo; este resultado no es un diagnóstico.",
    );
  }
  if (interpretation === "Sobrepeso" || interpretation === "Obesidad") {
    items.push(
      "Evita dietas restrictivas por iniciativa propia y busca orientación " +
        "profesional para hábitos sostenibles.",
    );
  }
  return items;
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
  document.getElementById("weight-value").textContent =
    `${state.weightKg.toFixed(1)} kg`;
  document.getElementById("height-value").textContent =
    `${state.heightCm.toFixed(1)} cm`;
  document.getElementById("measurement-status").textContent =
    "Lecturas simuladas para esta demostración.";
  document.getElementById("measure-continue").disabled = false;
});

document
  .getElementById("questionnaire-form")
  .addEventListener("submit", (event) => {
    event.preventDefault();
    const score = riskScore();
    const level = riskLevel(score);
    const age = ageAt(state.birthDate);
    const bmi = state.weightKg / (state.heightCm / 100) ** 2;
    const roundedBmi = Number(bmi.toFixed(1));
    const interpretation = bmiInterpretation(roundedBmi, age);
    const summary = [
      `Peso: ${state.weightKg.toFixed(1)} kg`,
      `Estatura: ${state.heightCm.toFixed(1)} cm`,
      `IMC: ${roundedBmi.toFixed(1)}`,
      interpretation,
      `Cuestionario: ${score} puntos — ${level}`,
    ];
    document.getElementById("result-summary").textContent =
      summary.join("\n");
    const recommendations = document.getElementById("recommendations");
    recommendations.replaceChildren(
      ...makeRecommendations(interpretation, level, age).map((text) => {
        const item = document.createElement("li");
        item.textContent = text;
        return item;
      }),
    );
    showScreen("resultados");
  });

document.getElementById("restart-button").addEventListener("click", () => {
  document.getElementById("identification-form").reset();
  document.getElementById("questionnaire-form").reset();
  document.getElementById("student-code").value = "DEMO-ESTUDIANTE-01";
  document.getElementById("weight-value").textContent = "—";
  document.getElementById("height-value").textContent = "—";
  document.getElementById("measurement-status").textContent = "";
  document.getElementById("measure-continue").disabled = true;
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
