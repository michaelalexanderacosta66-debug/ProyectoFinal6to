import sqlite3
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QThreadPool
from PySide6.QtGui import QResizeEvent
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QBoxLayout,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from core.evaluation import create_evaluation
from core.health import validate_height, validate_weight
from core.models import Measurements, Student
from core.questionnaire import RiskAnswers
from db.database import EvaluationDatabase
from hardware.serial_sensors import (
    SerialHeightSensor,
    SerialSensor,
    SerialWeightSensor,
)
from hardware.simulation import (
    SimulatedHeightSensor,
    SimulatedIdentifierReader,
    SimulatedWeightSensor,
)
from app.ui.measurement_task import MeasurementTask


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings: Settings | None = None,
        database: EvaluationDatabase | None = None,
    ) -> None:
        super().__init__()
        self.settings = settings or Settings.load()
        self.project_root = Path(__file__).resolve().parents[2]
        self.database = database or EvaluationDatabase(
            self.project_root / "data" / "kiosko.db"
        )
        self.logo_widgets: list[QSvgWidget] = []
        self.page_layouts: list[QVBoxLayout] = []
        self.page_headings: list[QLabel] = []
        self.page_scroll_areas: list[QScrollArea] = []
        self.measurements: Measurements | None = None
        self.student: Student | None = None
        self.measurement_task: MeasurementTask | None = None

        if self.settings.mode == "hardware":
            controller = SerialSensor(
                self.settings.serial_port,
                self.settings.serial_baud,
            )
            self.weight_sensor = SerialWeightSensor(controller)
            self.height_sensor = SerialHeightSensor(
                controller,
                self.settings.sensor_mount_height_cm,
            )
            self.identifier_reader = None
        else:
            self.weight_sensor = SimulatedWeightSensor()
            self.height_sensor = SimulatedHeightSensor()
            self.identifier_reader = SimulatedIdentifierReader()

        self.setWindowTitle("Kiosco de Bienestar")
        self.setMinimumSize(320, 480)
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)
        self._apply_theme()
        self._build_pages()
        self._apply_responsive_layout()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._apply_responsive_layout()

    def _apply_theme(self) -> None:
        theme = Path(__file__).with_name("theme.qss")
        self.setStyleSheet(theme.read_text(encoding="utf-8"))

    def _build_pages(self) -> None:
        self.pages.addWidget(self._build_welcome_page())
        self.pages.addWidget(self._build_identification_page())
        self.pages.addWidget(self._build_measurement_page())
        self.pages.addWidget(self._build_questionnaire_page())
        self.pages.addWidget(self._build_results_page())

    def _build_welcome_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("heroPage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(72, 56, 72, 56)
        layout.setSpacing(22)
        self.hero_layout = layout
        layout.addWidget(self._logo_widget())

        mode_label = (
            "MODO SIMULACIÓN"
            if self.settings.mode == "simulation"
            else "MODO HARDWARE"
        )
        eyebrow = QLabel(f"ORIENTACIÓN PREVENTIVA · {mode_label}")
        eyebrow.setStyleSheet("color: white;")
        layout.addWidget(eyebrow)
        layout.addStretch()

        title = QLabel("Bienestar")
        title.setObjectName("heroTitle")
        title.setWordWrap(True)
        self.hero_title = title
        layout.addWidget(title)
        intro = QLabel(
            "Conoce tus mediciones y hábitos. Recibe orientación general, "
            "clara y pensada para estudiantes."
        )
        intro.setWordWrap(True)
        intro.setMaximumWidth(640)
        intro.setStyleSheet("color: white; font-size: 18px;")
        layout.addWidget(intro)
        layout.addStretch()

        self.start_button = self._button(
            "Iniciar evaluación",
            lambda: self.pages.setCurrentIndex(1),
            "pillDark",
        )
        layout.addWidget(self.start_button)
        return page

    def _build_identification_page(self) -> QWidget:
        page, layout = self._new_page("Identificación")
        helper_text = (
            "Usaremos un código de prueba en simulación. No necesitas un QR."
            if self.identifier_reader is not None
            else "Ingresa el código manualmente; el lector QR físico aún no está integrado."
        )
        layout.addWidget(QLabel(helper_text))

        form = QFormLayout()
        form.setSpacing(16)
        self.identification_form = form
        self.identifier_input = QLineEdit()
        self.identifier_input.setPlaceholderText("Código o carnet")
        if self.identifier_reader is not None:
            self.identifier_input.setText(self.identifier_reader.read_identifier())
        form.addRow("Código de estudiante", self.identifier_input)

        self.birth_date_input = QDateEdit()
        self.birth_date_input.setCalendarPopup(True)
        self.birth_date_input.setDisplayFormat("dd/MM/yyyy")
        self.birth_date_input.setDate(QDate.currentDate())
        form.addRow("Fecha de nacimiento", self.birth_date_input)

        self.sex_input = QComboBox()
        self.sex_input.addItem("Mujer", "female")
        self.sex_input.addItem("Hombre", "male")
        self.sex_input.addItem("Prefiero no responder", "unspecified")
        form.addRow("Sexo para referencia de crecimiento", self.sex_input)
        layout.addLayout(form)

        self.identification_error = self._status_label()
        layout.addWidget(self.identification_error)
        layout.addStretch()
        self.identification_continue = self._button(
            "Continuar",
            self._continue_to_measurements,
        )
        layout.addWidget(self.identification_continue)
        return page

    def _build_measurement_page(self) -> QWidget:
        page, layout = self._new_page("Mediciones")
        measurement_help = (
            "En simulación se generan valores de demostración. "
            "No son mediciones reales."
            if self.settings.mode == "simulation"
            else "Las lecturas se solicitarán al controlador serial conectado."
        )
        layout.addWidget(QLabel(measurement_help))

        metrics = QHBoxLayout()
        self.metrics_layout = metrics
        self.weight_label = self._metric_label("Peso", "-- kg")
        self.height_label = self._metric_label("Estatura", "-- cm")
        metrics.addWidget(self.weight_label)
        metrics.addWidget(self.height_label)
        layout.addLayout(metrics)

        self.measurement_status = self._status_label()
        layout.addWidget(self.measurement_status)
        layout.addStretch()

        self.measure_button = self._button("Tomar mediciones", self._start_measurement)
        self.measure_continue = self._button(
            "Continuar",
            lambda: self.pages.setCurrentIndex(3),
        )
        self.measure_continue.setEnabled(False)
        layout.addWidget(self.measure_button)
        layout.addWidget(self.measure_continue)
        return page

    def _build_questionnaire_page(self) -> QWidget:
        page, layout = self._new_page("Hábitos")
        self.question_boxes: list[QCheckBox] = []

        self.family_history = QCheckBox(
            "Tengo antecedentes familiares de diabetes"
        )
        self.physical_activity = QCheckBox(
            "Realizo actividad física con regularidad"
        )
        self.physical_activity.setChecked(True)
        self.balanced_diet = QCheckBox(
            "Mi alimentación suele ser variada"
        )
        self.balanced_diet.setChecked(True)
        self.sugary_drinks = QCheckBox(
            "Consumo bebidas azucaradas con frecuencia"
        )
        self.adequate_sleep = QCheckBox(
            "Duermo y descanso de forma adecuada"
        )
        self.adequate_sleep.setChecked(True)

        for question in (
            self.family_history,
            self.physical_activity,
            self.balanced_diet,
            self.sugary_drinks,
            self.adequate_sleep,
        ):
            self.question_boxes.append(question)
            layout.addWidget(question)

        notice = QLabel(
            "Cuestionario educativo y orientativo. No es un instrumento "
            "clínicamente validado ni produce un diagnóstico."
        )
        notice.setWordWrap(True)
        notice.setObjectName("muted")
        layout.addWidget(notice)

        self.questionnaire_error = self._status_label()
        layout.addWidget(self.questionnaire_error)
        layout.addStretch()
        self.show_results_button = self._button(
            "Ver resultados",
            self._show_results,
        )
        layout.addWidget(self.show_results_button)
        return page

    def _build_results_page(self) -> QWidget:
        page, layout = self._new_page("Tu orientación")
        self.result_summary = QLabel()
        self.result_summary.setWordWrap(True)
        layout.addWidget(self.result_summary)
        layout.addWidget(QLabel("Sugerencias para tu día a día"))
        self.result_recommendations = QLabel()
        self.result_recommendations.setWordWrap(True)
        layout.addWidget(self.result_recommendations)
        notice = QLabel(
            "Esta orientación no es un diagnóstico y no sustituye "
            "una consulta con un profesional de salud."
        )
        notice.setObjectName("muted")
        notice.setWordWrap(True)
        layout.addWidget(notice)

        layout.addStretch()
        layout.addWidget(self._button("Hacer otra evaluación", self._reset_flow))
        return page

    def _new_page(self, title: str) -> tuple[QWidget, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        container = QWidget()
        container.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )
        outer_layout = QHBoxLayout(container)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addStretch()

        page = QWidget()
        page.setMaximumWidth(1078)
        page.setMinimumWidth(0)
        page.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )
        outer_layout.addWidget(page, 1)
        outer_layout.addStretch()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(64, 48, 64, 48)
        layout.setSpacing(20)
        self.page_layouts.append(layout)

        layout.addWidget(self._logo_widget())
        eyebrow = QLabel("KIOSCO DE BIENESTAR")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        heading.setWordWrap(True)
        self.page_headings.append(heading)
        layout.addWidget(heading)
        scroll.setWidget(container)
        self.page_scroll_areas.append(scroll)
        return scroll, layout

    def _logo_widget(self) -> QSvgWidget:
        logo = QSvgWidget(str(Path(__file__).with_name("logo.svg")))
        logo.setFixedSize(240, 35)
        logo.setAccessibleName("Kiosco de Bienestar")
        logo.setAccessibleDescription("Identidad provisional del prototipo")
        self.logo_widgets.append(logo)
        return logo

    def _apply_responsive_layout(self) -> None:
        if not hasattr(self, "hero_layout"):
            return

        width = self.width()
        height = self.height()
        compact = width < 720
        horizontal_margin = min(64, max(16, int(width * 0.05)))
        vertical_margin = 20 if height < 560 else (28 if compact else 48)

        for layout in self.page_layouts:
            layout.setContentsMargins(
                horizontal_margin,
                vertical_margin,
                horizontal_margin,
                vertical_margin,
            )
        self.hero_layout.setContentsMargins(
            min(72, max(20, int(width * 0.05))),
            min(56, max(24, int(height * 0.07))),
            min(72, max(20, int(width * 0.05))),
            min(56, max(24, int(height * 0.07))),
        )
        hero_size = max(56, min(225, int(width * 0.12)))
        self.hero_title.setStyleSheet(
            f"color: #ffffff; font-size: {hero_size}px; font-weight: 400;"
        )
        heading_size = max(32, min(54, int(width * 0.055)))
        for heading in self.page_headings:
            heading.setStyleSheet(
                f"font-size: {heading_size}px; font-weight: 300;"
            )
        logo_width = min(240, max(160, width - 2 * horizontal_margin - 16))
        for logo in self.logo_widgets:
            logo.setFixedSize(logo_width, max(23, round(logo_width * 48 / 328)))

        self.identification_form.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapAllRows
            if compact
            else QFormLayout.RowWrapPolicy.DontWrapRows
        )
        self.metrics_layout.setDirection(
            QBoxLayout.Direction.TopToBottom
            if width < 560
            else QBoxLayout.Direction.LeftToRight
        )
        metric_font_size = 14 if width < 520 else 20
        metric_padding = 12 if width < 520 else 18
        metric_height = 88 if width < 520 else 110
        for metric in (self.weight_label, self.height_label):
            metric.setMinimumHeight(metric_height)
            metric.setStyleSheet(
                "border: 1px solid #000000; "
                f"padding: {metric_padding}px; "
                f"font-size: {metric_font_size}px;"
            )
        question_font_size = 13 if width < 520 else 16
        for question in self.question_boxes:
            question.setStyleSheet(f"font-size: {question_font_size}px;")

    def _button(self, text: str, action, style: str = "pillLight") -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(style)
        button.setMinimumHeight(52)
        button.clicked.connect(action)
        return button

    @staticmethod
    def _status_label() -> QLabel:
        label = QLabel()
        label.setObjectName("statusError")
        label.setWordWrap(True)
        return label

    @staticmethod
    def _metric_label(title: str, value: str) -> QLabel:
        label = QLabel(f"{title}\n{value}")
        label.setObjectName("metric")
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        label.setMinimumHeight(110)
        return label

    def _continue_to_measurements(self) -> None:
        identifier = self.identifier_input.text().strip()
        selected = self.birth_date_input.date()
        birth_date = date(selected.year(), selected.month(), selected.day())
        if not identifier:
            self.identification_error.setText("Ingresa un código de estudiante.")
            return
        if birth_date >= date.today():
            self.identification_error.setText(
                "Selecciona una fecha de nacimiento anterior a hoy."
            )
            return

        self.student = Student(
            identifier=identifier,
            birth_date=birth_date,
            sex=self.sex_input.currentData(),
        )
        self.identification_error.clear()
        self.pages.setCurrentIndex(2)

    def _start_measurement(self) -> None:
        self.measure_button.setEnabled(False)
        self.measure_continue.setEnabled(False)
        self.measurement_status.setText("Tomando mediciones…")

        task = MeasurementTask(self.weight_sensor, self.height_sensor)
        task.signals.succeeded.connect(self._measurement_succeeded)
        task.signals.failed.connect(self._measurement_failed)
        self.measurement_task = task
        QThreadPool.globalInstance().start(task)

    def _measurement_succeeded(self, weight: float, height: float) -> None:
        self.measurement_task = None
        self.measure_button.setEnabled(True)
        try:
            weight = validate_weight(weight)
            height = validate_height(height)
        except ValueError as error:
            self.measurements = None
            self.measurement_status.setText(str(error))
            return

        self.measurements = Measurements(weight, height)
        self.weight_label.setText(f"Peso\n{weight:.2f} kg")
        self.height_label.setText(f"Estatura\n{height:.1f} cm")
        if self.settings.mode == "simulation":
            self.measurement_status.setText("Valores simulados para demostración.")
        else:
            self.measurement_status.setText("Mediciones recibidas del controlador.")
        self.measure_continue.setEnabled(True)

    def _measurement_failed(self, message: str) -> None:
        self.measurement_task = None
        self.measure_button.setEnabled(True)
        self.measurements = None
        self.measurement_status.setText(
            f"No se pudo completar la medición: {message}"
        )

    def _show_results(self) -> None:
        if self.student is None or self.measurements is None:
            self.questionnaire_error.setText(
                "Completa primero la identificación y las mediciones."
            )
            return

        answers = RiskAnswers(
            family_history=self.family_history.isChecked(),
            physically_active=self.physical_activity.isChecked(),
            balanced_diet=self.balanced_diet.isChecked(),
            sugary_drinks_often=self.sugary_drinks.isChecked(),
            adequate_sleep=self.adequate_sleep.isChecked(),
        )
        evaluation = create_evaluation(
            self.student,
            self.measurements,
            answers,
        )
        previous_count = self.database.count_for(self.student.identifier)
        try:
            self.database.save(evaluation)
        except sqlite3.Error as error:
            self.questionnaire_error.setText(
                f"No se pudieron guardar los resultados localmente: {error}"
            )
            return

        self.result_summary.setText(
            f"Peso: {evaluation.measurements.weight_kg:.2f} kg\n"
            f"Estatura: {evaluation.measurements.height_cm:.1f} cm\n"
            f"IMC: {evaluation.bmi:.1f}\n"
            f"{evaluation.bmi_interpretation}\n\n"
            f"Cuestionario: {evaluation.questionnaire_score} puntos — "
            f"{evaluation.questionnaire_level}\n"
            f"Evaluaciones anteriores: {previous_count}"
        )
        self.result_recommendations.setText(
            "\n".join(f"•  {item}" for item in evaluation.recommendations)
        )
        self.questionnaire_error.clear()
        self.pages.setCurrentIndex(4)

    def _reset_flow(self) -> None:
        self.student = None
        self.measurements = None
        self.identifier_input.clear()
        self.birth_date_input.setDate(QDate.currentDate())
        self.measure_continue.setEnabled(False)
        self.measurement_status.clear()
        self.questionnaire_error.clear()
        self.family_history.setChecked(False)
        self.physical_activity.setChecked(True)
        self.balanced_diet.setChecked(True)
        self.sugary_drinks.setChecked(False)
        self.adequate_sleep.setChecked(True)
        if self.identifier_reader is not None:
            self.identifier_input.setText(self.identifier_reader.read_identifier())
        self.result_summary.clear()
        self.result_recommendations.clear()
        self.pages.setCurrentIndex(0)
