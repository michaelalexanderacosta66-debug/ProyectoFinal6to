from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from core.health import calculate_bmi, interpret_bmi_for_age
from core.models import Evaluation, Measurements, Student
from core.questionnaire import RiskAnswers, score_diabetes_risk
from core.recommendations import build_recommendations
from db.database import EvaluationDatabase
from hardware.simulation import (
    SimulatedHeightSensor,
    SimulatedIdentifierReader,
    SimulatedWeightSensor,
)
from hardware.serial_sensors import SerialHeightSensor, SerialSensor, SerialWeightSensor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = Settings.load()
        self.database = EvaluationDatabase()
        self.identifier_reader = SimulatedIdentifierReader()
        if self.settings.mode.lower() == "hardware":
            serial_sensor = SerialSensor(
                self.settings.serial_port,
                self.settings.serial_baud,
            )
            try:
                serial_sensor.open()
            except RuntimeError:
                serial_sensor = None
            if serial_sensor is not None:
                self.weight_sensor = SerialWeightSensor(serial_sensor)
                self.height_sensor = SerialHeightSensor(serial_sensor)
            else:
                self.weight_sensor = SimulatedWeightSensor()
                self.height_sensor = SimulatedHeightSensor()
                self.hardware_fallback = True
        else:
            self.weight_sensor = SimulatedWeightSensor()
            self.height_sensor = SimulatedHeightSensor()
            self.hardware_fallback = False
        self.student: Student | None = None
        self.measurements: Measurements | None = None
        self.answers: RiskAnswers | None = None

        self.setWindowTitle("Kiosco de Bienestar")
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)
        self._apply_theme()

        self.pages.addWidget(self._welcome_page())
        self.pages.addWidget(self._identification_page())
        self.pages.addWidget(self._measurements_page())
        self.pages.addWidget(self._questionnaire_page())
        self.pages.addWidget(self._results_page())

    def _apply_theme(self) -> None:
        theme_path = Path(__file__).with_name("theme.qss")
        if theme_path.exists():
            self.setStyleSheet(theme_path.read_text(encoding="utf-8"))

    def _pill(self, text: str, handler, style: str = "pillLight") -> QPushButton:
        button = QPushButton(text)
        button.setProperty("class", style)
        button.clicked.connect(handler)
        return button

    def _center_column(self) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(64, 48, 64, 48)
        layout.setSpacing(20)
        return page, layout

    def _welcome_page(self) -> QWidget:
        page = QWidget()
        page.setProperty("class", "hero")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(64, 48, 64, 48)
        title = QLabel("Bienestar")
        title.setObjectName("heroTitle")
        title.setWordWrap(True)
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self._pill("Iniciar evaluación", lambda: self.pages.setCurrentIndex(1), "pillDark"))
        return page

    def _identification_page(self) -> QWidget:
        page, layout = self._center_column()
        layout.addWidget(self._title("Identificación"))

        self.identifier_input = QLineEdit()
        self.identifier_input.setPlaceholderText("Código o carnet")
        self.identifier_input.setText(self.identifier_reader.read_identifier())
        layout.addWidget(QLabel("Identificador"))
        layout.addWidget(self.identifier_input)

        self.birth_date = QDateEdit()
        self.birth_date.setCalendarPopup(True)
        self.birth_date.setDisplayFormat("dd/MM/yyyy")
        self.birth_date.setDate(QDate.currentDate().addYears(-16))
        layout.addWidget(QLabel("Fecha de nacimiento"))
        layout.addWidget(self.birth_date)

        self.sex_input = QComboBox()
        self.sex_input.addItems(["female", "male", "unspecified"])
        layout.addWidget(QLabel("Sexo requerido para futuras tablas de referencia"))
        layout.addWidget(self.sex_input)

        self.identification_error = QLabel()
        self.identification_error.setObjectName("muted")
        layout.addWidget(self.identification_error)
        layout.addStretch()
        layout.addWidget(self._pill("Continuar", self._continue_to_measurements))
        return page

    def _measurements_page(self) -> QWidget:
        page, layout = self._center_column()
        layout.addWidget(self._title("Mediciones"))
        self.weight_label = QLabel("Peso: -- kg")
        self.height_label = QLabel("Estatura: -- cm")
        layout.addWidget(self.weight_label)
        layout.addWidget(self.height_label)
        self.measurement_error = QLabel()
        self.measurement_error.setObjectName("muted")
        layout.addWidget(self.measurement_error)
        layout.addStretch()
        layout.addWidget(self._pill("Medir", self._run_measurements))
        self.measure_continue = self._pill("Continuar", lambda: self.pages.setCurrentIndex(3))
        self.measure_continue.setEnabled(False)
        layout.addWidget(self.measure_continue)
        return page

    def _questionnaire_page(self) -> QWidget:
        page, layout = self._center_column()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(14)
        content_layout.addWidget(self._title("Cuestionario orientativo"))

        self.family_history = QCheckBox("Tengo antecedentes familiares de diabetes")
        self.physical_activity = QCheckBox("Realizo actividad física regularmente")
        self.physical_activity.setChecked(True)
        self.balanced_diet = QCheckBox("Mi alimentación suele ser variada y equilibrada")
        self.balanced_diet.setChecked(True)
        self.sugary_drinks = QCheckBox("Consumo bebidas azucaradas con frecuencia")
        self.adequate_sleep = QCheckBox("Duermo y descanso de forma adecuada")
        self.adequate_sleep.setChecked(True)
        for control in (
            self.family_history,
            self.physical_activity,
            self.balanced_diet,
            self.sugary_drinks,
            self.adequate_sleep,
        ):
            content_layout.addWidget(control)
        content_layout.addWidget(
            QLabel(
                "Esta escala es educativa y orientativa. "
                "No constituye una evaluación diagnóstica."
            )
        )
        content_layout.addWidget(self._pill("Ver resultados", self._show_results))
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return page

    def _results_page(self) -> QWidget:
        page, layout = self._center_column()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(14)
        content_layout.addWidget(self._title("Resultados"))

        self.result_summary = QLabel()
        self.result_summary.setWordWrap(True)
        self.result_recommendations = QLabel()
        self.result_recommendations.setWordWrap(True)
        content_layout.addWidget(self.result_summary)
        content_layout.addWidget(QLabel("Orientaciones"))
        content_layout.addWidget(self.result_recommendations)
        content_layout.addWidget(
            QLabel(
                "Los resultados son orientativos y no sustituyen "
                "una evaluación médica."
            )
        )
        content_layout.addWidget(self._pill("Nueva evaluación", self._reset_flow))
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return page

    def _title(self, text: str) -> QLabel:
        title = QLabel(text)
        title.setObjectName("pageTitle")
        title.setWordWrap(True)
        return title

    def _continue_to_measurements(self) -> None:
        identifier = self.identifier_input.text().strip()
        qdate = self.birth_date.date()
        birth_date = date(qdate.year(), qdate.month(), qdate.day())
        if not identifier:
            self.identification_error.setText("Ingresa un código o carnet válido.")
            return
        if birth_date >= date.today():
            self.identification_error.setText("La fecha de nacimiento no es válida.")
            return
        sex = self.sex_input.currentText()
        self.student = Student(identifier, birth_date, sex)
        self.identification_error.clear()
        self.pages.setCurrentIndex(2)

    def _run_measurements(self) -> None:
        try:
            if getattr(self, "hardware_fallback", False):
                self.measurement_error.setText(
                    "Hardware no disponible: usando mediciones simuladas."
                )
            weight = self.weight_sensor.measure()
            height = self.height_sensor.measure()
            if hasattr(self.weight_sensor, "validate"):
                weight = self.weight_sensor.validate(weight)
            if hasattr(self.height_sensor, "validate"):
                height = self.height_sensor.validate(height)
            from core.health import validate_height, validate_weight
            weight = validate_weight(weight)
            height = validate_height(height)
            self.measurements = Measurements(weight, height)
            self.weight_label.setText(f"Peso: {weight:.2f} kg")
            self.height_label.setText(f"Estatura: {height:.1f} cm")
            self.measurement_error.clear()
            self.measure_continue.setEnabled(True)
        except (RuntimeError, ValueError) as exc:
            self.measurement_error.setText(str(exc))
            self.measure_continue.setEnabled(False)

    def _show_results(self) -> None:
        if self.student is None or self.measurements is None:
            self.pages.setCurrentIndex(1)
            return

        self.answers = RiskAnswers(
            family_history=self.family_history.isChecked(),
            physically_active=self.physical_activity.isChecked(),
            balanced_diet=self.balanced_diet.isChecked(),
            sugary_drinks_often=self.sugary_drinks.isChecked(),
            adequate_sleep=self.adequate_sleep.isChecked(),
        )
        score, level = score_diabetes_risk(self.answers)
        bmi = calculate_bmi(
            self.measurements.weight_kg,
            self.measurements.height_cm,
        )
        interpretation = interpret_bmi_for_age(
            bmi,
            self.student.birth_date,
            self.student.sex,
        )
        recommendations = build_recommendations(
            interpretation,
            level,
            self.student,
        )
        evaluation = Evaluation(
            student=self.student,
            measurements=self.measurements,
            bmi=bmi,
            bmi_interpretation=interpretation,
            questionnaire_score=score,
            questionnaire_level=level,
            recommendations=recommendations,
            created_at=date.today(),
        )
        self.database.save(evaluation)
        previous = self.database.count_for(self.student.identifier)

        self.result_summary.setText(
            f"Peso: {evaluation.measurements.weight_kg:.2f} kg\n"
            f"Estatura: {evaluation.measurements.height_cm:.1f} cm\n"
            f"IMC: {evaluation.bmi:.1f}\n"
            f"{evaluation.bmi_interpretation}\n"
            f"Cuestionario: {evaluation.questionnaire_score} - "
            f"{evaluation.questionnaire_level}\n"
            f"Evaluaciones anteriores registradas: {max(previous - 1, 0)}"
        )
        self.result_recommendations.setText(
            "\n".join(f"• {item}" for item in evaluation.recommendations)
        )
        self.pages.setCurrentIndex(4)

    def _reset_flow(self) -> None:
        self.student = None
        self.measurements = None
        self.answers = None
        self.identifier_input.clear()
        self.measure_continue.setEnabled(False)
        self.pages.setCurrentIndex(0)
