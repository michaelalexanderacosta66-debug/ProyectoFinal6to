import sqlite3
from datetime import date
from pathlib import Path

from PySide6.QtCore import (
    QDate,
    QEasingCurve,
    QLocale,
    QModelIndex,
    Qt,
    QThreadPool,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QPainter,
    QPalette,
    QPen,
    QResizeEvent,
    QTextCharFormat,
)
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QAbstractItemView,
    QBoxLayout,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QSizePolicy,
    QScrollArea,
    QStackedWidget,
    QStyle,
    QStyleFactory,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from core.evaluation import create_evaluation
from core.health import validate_height, validate_weight
from core.models import Evaluation, Measurements, PlanItem, Student
from core.questionnaire import WELLNESS_QUESTIONS, WellnessAnswers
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
from app.ui.fonts import register_ui_font
from app.ui.measurement_task import MeasurementTask
from app.ui.report_pdf import export_evaluation_pdf


class _ReadablePopupDelegate(QStyledItemDelegate):
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        background = "#e5e5e5" if selected else "#f1f1f1" if hovered else "#ffffff"

        painter.save()
        painter.fillRect(option.rect, QColor(background))
        painter.setFont(option.font)
        painter.setPen(QColor("#000000"))
        painter.drawText(
            option.rect.adjusted(8, 0, -8, 0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            str(index.data(Qt.ItemDataRole.DisplayRole) or ""),
        )
        if option.state & QStyle.StateFlag.State_HasFocus:
            painter.setPen(QPen(QColor("#000000"), 1))
            painter.drawRect(option.rect.adjusted(1, 1, -1, -1))
        painter.restore()


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings: Settings | None = None,
        database: EvaluationDatabase | None = None,
    ) -> None:
        super().__init__()
        self.setStyle(QStyleFactory.create("Fusion"))
        self.font_family = register_ui_font()
        self.settings = settings or Settings.load()
        self.project_root = Path(__file__).resolve().parents[2]
        self.database = database or EvaluationDatabase(
            self.project_root / "data" / "kiosko.db"
        )
        self.logo_widgets: list[QSvgWidget] = []
        self.page_layouts: list[QVBoxLayout] = []
        self.page_headings: list[QLabel] = []
        self.page_scroll_areas: list[QScrollArea] = []
        self.form_layouts: list[QFormLayout] = []
        self.action_layouts: list[QBoxLayout] = []
        self.step_progress_bars: list[QProgressBar] = []
        self.measurements: Measurements | None = None
        self.student: Student | None = None
        self.measurement_task: MeasurementTask | None = None
        self.current_evaluation: Evaluation | None = None
        self.metric_animations: list[QVariantAnimation] = []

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
        self._style_popup_controls()
        self._apply_responsive_layout()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._apply_responsive_layout()

    def _apply_theme(self) -> None:
        theme = Path(__file__).with_name("theme.qss")
        stylesheet = theme.read_text(encoding="utf-8")
        self.setStyleSheet(
            stylesheet.replace('"Segoe UI"', f'"{self.font_family}"')
        )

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
        self.form_layouts.append(form)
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
        self.identification_back = self._button(
            "Volver",
            lambda: self.pages.setCurrentIndex(0),
            "textButton",
        )
        layout.addLayout(
            self._action_row(self.identification_back, self.identification_continue)
        )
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
        self.measurement_back = self._button(
            "Volver",
            lambda: self.pages.setCurrentIndex(1),
            "textButton",
        )
        layout.addLayout(
            self._action_row(
                self.measurement_back,
                self.measure_button,
                self.measure_continue,
            )
        )
        return page

    def _build_questionnaire_page(self) -> QWidget:
        page, layout = self._new_page("Hábitos")
        self.answer_inputs: dict[str, QComboBox] = {}
        self.questionnaire_form = QFormLayout()
        self.questionnaire_form.setSpacing(12)
        self.form_layouts.append(self.questionnaire_form)

        for field_name, prompt, options in WELLNESS_QUESTIONS:
            answer = QComboBox()
            if field_name == "family_history":
                answer.addItem("Prefiero no responder", "prefer_not_to_say")
            else:
                answer.addItem("Selecciona una respuesta…", None)
            for value, label in options:
                if field_name == "family_history" and value == "prefer_not_to_say":
                    continue
                answer.addItem(label, value)
            self.answer_inputs[field_name] = answer
            self.questionnaire_form.addRow(prompt, answer)
        layout.addLayout(self.questionnaire_form)

        notice = QLabel(
            "Tus respuestas solo ayudan a preparar sugerencias generales. "
            "No se calcula una puntuación clínica ni un riesgo de enfermedad. "
            "La pregunta sobre antecedentes familiares es opcional."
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
        self.questionnaire_back = self._button(
            "Volver",
            lambda: self.pages.setCurrentIndex(2),
            "textButton",
        )
        layout.addLayout(
            self._action_row(self.questionnaire_back, self.show_results_button)
        )
        return page

    def _build_results_page(self) -> QWidget:
        page, layout = self._new_page("Tu orientación")
        layout.addWidget(QLabel("Tus mediciones"))
        self.result_metrics_layout = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.result_metrics_layout.setSpacing(12)
        self.result_metric_cards: list[QWidget] = []
        self.result_metric_values: dict[str, QLabel] = {}
        for key, title in (
            ("weight", "Peso"),
            ("height", "Estatura"),
            ("bmi", "IMC informativo"),
        ):
            card, value = self._result_metric_card(title)
            self.result_metric_cards.append(card)
            self.result_metric_values[key] = value
            self.result_metrics_layout.addWidget(card, 1)
        layout.addLayout(self.result_metrics_layout)

        self.result_summary = QLabel()
        self.result_summary.setWordWrap(True)
        self.result_summary.setObjectName("muted")
        layout.addWidget(self.result_summary)
        self.bmi_details_button = self._button(
            "¿Qué significa este dato?",
            self._toggle_bmi_details,
            "textButton",
        )
        self.bmi_details_button.setCheckable(True)
        layout.addWidget(self.bmi_details_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.bmi_details = QLabel()
        self.bmi_details.setObjectName("muted")
        self.bmi_details.setWordWrap(True)
        self.bmi_details.hide()
        layout.addWidget(self.bmi_details)

        layout.addWidget(QLabel("Explora tus sugerencias"))
        self.recommendation_counter = QLabel()
        self.recommendation_counter.setObjectName("eyebrow")
        layout.addWidget(self.recommendation_counter)
        self.recommendation_progress = QProgressBar()
        self.recommendation_progress.setObjectName("planProgress")
        self.recommendation_progress.setTextVisible(False)
        self.recommendation_progress.setFixedHeight(4)
        layout.addWidget(self.recommendation_progress)
        self.recommendation_explorer = QWidget()
        self.recommendation_explorer.setObjectName("recommendationExplorer")
        explorer_layout = QVBoxLayout(self.recommendation_explorer)
        explorer_layout.setContentsMargins(0, 0, 0, 0)
        explorer_layout.setSpacing(8)
        self.recommendation_tabs = QWidget()
        self.recommendation_tabs.setObjectName("recommendationTabs")
        self.recommendation_tabs_layout = QVBoxLayout(self.recommendation_tabs)
        self.recommendation_tabs_layout.setContentsMargins(0, 0, 0, 0)
        self.recommendation_tabs_layout.setSpacing(8)
        explorer_layout.addWidget(self.recommendation_tabs)
        self.result_recommendations = QStackedWidget()
        self.result_recommendations.setObjectName("recommendationExplorer")
        self.result_recommendations.currentChanged.connect(
            self._on_recommendation_changed
        )
        self.recommendation_buttons: list[QPushButton] = []
        explorer_layout.addWidget(self.result_recommendations)
        layout.addWidget(self.recommendation_explorer)
        notice = QLabel(
            "Esta orientación no es un diagnóstico y no sustituye "
            "una consulta con un profesional de salud."
        )
        notice.setObjectName("muted")
        notice.setWordWrap(True)
        layout.addWidget(notice)

        layout.addStretch()
        self.export_pdf_button = self._button(
            "Descargar plan en PDF",
            self._export_pdf,
        )
        self.export_pdf_button.setEnabled(False)
        self.results_back = self._button(
            "Revisar hábitos",
            lambda: self.pages.setCurrentIndex(3),
            "textButton",
        )
        self.restart_button = self._button(
            "Hacer otra evaluación",
            self._reset_flow,
            "textButton",
        )
        layout.addLayout(
            self._action_row(
                self.results_back,
                self.export_pdf_button,
                self.restart_button,
            )
        )
        return page

    @staticmethod
    def _result_metric_card(title: str) -> tuple[QWidget, QLabel]:
        card = QWidget()
        card.setObjectName("resultMetric")
        card.setMinimumHeight(112)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(8)

        caption = QLabel(title.upper())
        caption.setObjectName("metricCaption")
        value = QLabel("—")
        value.setObjectName("metricValue")
        card_layout.addWidget(caption)
        card_layout.addWidget(value)
        card_layout.addStretch()
        return card, value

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
        step_number = len(self.page_layouts)
        eyebrow = QLabel(f"PASO {step_number:02d} DE 04 · {title.upper()}")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)
        progress = QProgressBar()
        progress.setObjectName("stepProgress")
        progress.setRange(0, 4)
        progress.setValue(step_number)
        progress.setTextVisible(False)
        progress.setAccessibleName(f"Progreso: paso {step_number} de 4")
        progress.setFixedHeight(4)
        self.step_progress_bars.append(progress)
        layout.addWidget(progress)
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        heading.setWordWrap(True)
        self.page_headings.append(heading)
        layout.addWidget(heading)
        scroll.setWidget(container)
        self.page_scroll_areas.append(scroll)
        return scroll, layout

    def _style_popup_controls(self) -> None:
        for combo in self.findChildren(QComboBox):
            view = combo.view()
            view.setStyleSheet(
                "QListView { background-color: #ffffff; color: #000000; "
                "border: 1px solid #000000; outline: 0; } "
                "QListView::item { background-color: #ffffff; "
                "color: #000000; padding: 6px 8px; } "
                "QListView::item:selected { background-color: #e5e5e5; "
                "color: #000000; } "
                "QListView::item:hover { background-color: #f1f1f1; "
                "color: #000000; } "
                "QListView { selection-background-color: #e5e5e5; "
                "selection-color: #000000; }"
            )
            self._apply_light_popup_palette(
                view,
                highlight="#e5e5e5",
                highlighted_text="#000000",
            )
            self._apply_light_popup_palette(
                view.viewport(),
                highlight="#e5e5e5",
                highlighted_text="#000000",
            )
            view.setItemDelegate(_ReadablePopupDelegate(view))

        calendar = self.birth_date_input.calendarWidget()
        calendar.setLocale(QLocale("es_ES"))
        calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        weekend_format = QTextCharFormat()
        weekend_format.setForeground(QBrush(QColor("#000000")))
        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend_format)
        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend_format)
        calendar.setStyleSheet(
            "QCalendarWidget, QCalendarWidget QWidget { "
            "background-color: #ffffff; color: #000000; } "
            "QCalendarWidget QToolButton { "
            "background-color: #ffffff; color: #000000; border: 0; } "
            "QCalendarWidget QMenu { "
            "background-color: #ffffff; color: #000000; } "
            "QCalendarWidget QAbstractItemView { "
            "background-color: #ffffff; color: #000000; "
            "selection-background-color: #181818; "
            "selection-color: #ffffff; }"
        )
        self._apply_light_popup_palette(calendar)
        for child in calendar.findChildren(QWidget):
            if isinstance(
                child,
                (QAbstractItemView, QMenu, QToolButton, QSpinBox),
            ):
                self._apply_light_popup_palette(child)
                if isinstance(child, QAbstractItemView):
                    self._apply_light_popup_palette(child.viewport())

    @staticmethod
    def _apply_light_popup_palette(
        widget: QWidget,
        highlight: str = "#181818",
        highlighted_text: str = "#ffffff",
    ) -> None:
        palette = widget.palette()
        colors = {
            QPalette.ColorRole.Window: "#ffffff",
            QPalette.ColorRole.Base: "#ffffff",
            QPalette.ColorRole.AlternateBase: "#ffffff",
            QPalette.ColorRole.Button: "#ffffff",
            QPalette.ColorRole.WindowText: "#000000",
            QPalette.ColorRole.Text: "#000000",
            QPalette.ColorRole.ButtonText: "#000000",
            QPalette.ColorRole.Highlight: highlight,
            QPalette.ColorRole.HighlightedText: highlighted_text,
            QPalette.ColorRole.Link: "#000000",
            QPalette.ColorRole.LinkVisited: "#000000",
        }
        for role, color in colors.items():
            palette.setColor(role, QColor(color))
        widget.setPalette(palette)
        widget.setAutoFillBackground(True)

    def _action_row(self, *buttons: QPushButton) -> QBoxLayout:
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(12)
        for button in buttons:
            row.addWidget(button)
        self.action_layouts.append(row)
        return row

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

        row_policy = (
            QFormLayout.RowWrapPolicy.WrapAllRows
            if compact
            else QFormLayout.RowWrapPolicy.DontWrapRows
        )
        for form in self.form_layouts:
            form.setRowWrapPolicy(row_policy)
        for action_layout in self.action_layouts:
            action_layout.setDirection(
                QBoxLayout.Direction.TopToBottom
                if compact
                else QBoxLayout.Direction.LeftToRight
            )
        self.metrics_layout.setDirection(
            QBoxLayout.Direction.TopToBottom
            if width < 560
            else QBoxLayout.Direction.LeftToRight
        )
        self.result_metrics_layout.setDirection(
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
        self.measure_button.setText("Midiendo…")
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
        self.measure_button.setText("Volver a medir")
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
            self.measurement_status.setText(
                "Valores simulados para demostración. "
                "Puedes volver a medir cuando quieras."
            )
        else:
            self.measurement_status.setText("Mediciones recibidas del controlador.")
        self.measure_continue.setEnabled(True)

    def _measurement_failed(self, message: str) -> None:
        self.measurement_task = None
        self.measure_button.setEnabled(True)
        self.measure_button.setText("Intentar de nuevo")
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

        if any(
            answer.currentData() is None
            for field_name, answer in self.answer_inputs.items()
            if field_name != "family_history"
        ):
            self.questionnaire_error.setText(
                "Responde cada pregunta; los antecedentes familiares son opcionales."
            )
            return

        answers = WellnessAnswers(
            activity_frequency=self.answer_inputs[
                "activity_frequency"
            ].currentData(),
            movement_preference=self.answer_inputs[
                "movement_preference"
            ].currentData(),
            meal_rhythm=self.answer_inputs["meal_rhythm"].currentData(),
            fruit_vegetable_frequency=self.answer_inputs[
                "fruit_vegetable_frequency"
            ].currentData(),
            drink_habit=self.answer_inputs["drink_habit"].currentData(),
            sleep_quality=self.answer_inputs["sleep_quality"].currentData(),
            screen_breaks=self.answer_inputs["screen_breaks"].currentData(),
            stress_support=self.answer_inputs["stress_support"].currentData(),
            family_history=self.answer_inputs["family_history"].currentData(),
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
            f"Interpretación orientativa: {evaluation.bmi_interpretation}\n"
            f"Evaluaciones anteriores: {previous_count}"
        )
        self.bmi_details.setText(
            "El IMC relaciona el peso con la estatura. Es un dato informativo, "
            "no un diagnóstico ni una evaluación completa de la salud. "
            "En menores de 18 años se interpreta con tablas de crecimiento "
            "por edad y sexo."
        )
        self.bmi_details_button.setChecked(False)
        self._toggle_bmi_details(False)
        for animation in self.metric_animations:
            animation.stop()
        self.metric_animations.clear()
        for key, value, unit in (
            ("weight", evaluation.measurements.weight_kg, "kg"),
            ("height", evaluation.measurements.height_cm, "cm"),
            ("bmi", evaluation.bmi, ""),
        ):
            self._animate_result_metric(key, value, unit)
        self._populate_recommendation_explorer(evaluation.wellness_plan)
        self.current_evaluation = evaluation
        self.export_pdf_button.setEnabled(True)
        self.questionnaire_error.clear()
        self.pages.setCurrentIndex(4)

    def _animate_result_metric(self, key: str, target: float, unit: str) -> None:
        label = self.result_metric_values[key]
        metric_title = {
            "weight": "Peso",
            "height": "Estatura",
            "bmi": "IMC informativo",
        }[key]
        label.setAccessibleName(
            f"{metric_title}: {target:.1f} {unit}".strip()
        )
        animation = QVariantAnimation(self)
        animation.setDuration(900)
        animation.setStartValue(0.0)
        animation.setEndValue(target)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        def update_value(value: float) -> None:
            text = f"{value:.1f}"
            if unit:
                text += f" {unit}"
            label.setText(text)

        animation.valueChanged.connect(update_value)
        self.metric_animations.append(animation)
        animation.start()

    def _populate_recommendation_explorer(
        self,
        recommendations: tuple[PlanItem, ...],
    ) -> None:
        self._clear_recommendation_explorer()

        for index, item in enumerate(recommendations, start=1):
            tab = QPushButton()
            tab.setObjectName("recommendationTab")
            tab.setText(f"{index:02d} · {item.focus}")
            tab.setCheckable(True)
            tab.setCursor(Qt.CursorShape.PointingHandCursor)
            tab.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )
            text_height = tab.fontMetrics().height()
            tab.setMinimumHeight(max(48, text_height + 28))
            tab.setAccessibleName(f"Sugerencia {index}: {item.focus}")
            tab.setAccessibleDescription(
                f"{item.title}. {item.action} {item.cadence}"
            )
            tab.clicked.connect(
                lambda _checked=False, selected=index - 1: (
                    self.result_recommendations.setCurrentIndex(selected)
                )
            )
            self.recommendation_buttons.append(tab)
            self.recommendation_tabs_layout.addWidget(tab)

            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(16, 16, 16, 16)
            page_layout.setSpacing(10)

            focus = QLabel(item.focus.upper())
            focus.setObjectName("eyebrow")
            title = QLabel(item.title)
            title.setObjectName("planTitle")
            title.setWordWrap(True)
            action = QLabel(item.action)
            action.setWordWrap(True)
            cadence = QLabel(item.cadence)
            cadence.setObjectName("muted")
            cadence.setWordWrap(True)
            page_layout.addWidget(focus)
            page_layout.addWidget(title)
            page_layout.addWidget(action)
            page_layout.addWidget(cadence)
            page_layout.addStretch()
            self.result_recommendations.addWidget(page)

        self.result_recommendations.setCurrentIndex(0)

    def _clear_recommendation_explorer(self) -> None:
        while self.result_recommendations.count():
            page = self.result_recommendations.widget(0)
            self.result_recommendations.removeWidget(page)
            if page is not None:
                page.deleteLater()
        while self.recommendation_tabs_layout.count():
            item = self.recommendation_tabs_layout.takeAt(0)
            tab = item.widget()
            if tab is not None:
                tab.deleteLater()
        self.recommendation_buttons.clear()

    def _on_recommendation_changed(self, index: int) -> None:
        for button_index, button in enumerate(self.recommendation_buttons):
            button.setChecked(button_index == index)
        self._update_recommendation_progress(index)

    def _update_recommendation_progress(self, index: int) -> None:
        total = self.result_recommendations.count()
        self.recommendation_progress.setRange(0, max(total, 1))
        if total == 0 or index < 0:
            self.recommendation_counter.setText("No hay sugerencias disponibles.")
            self.recommendation_progress.setValue(0)
            return

        label = self.recommendation_buttons[index].text().split(" · ", 1)[-1]
        self.recommendation_counter.setText(
            f"SUGERENCIA {index + 1:02d} DE {total:02d} · {label.upper()}"
        )
        self.recommendation_progress.setAccessibleName(
            f"Sugerencia {index + 1} de {total}"
        )
        self.recommendation_progress.setValue(index + 1)

    def _toggle_bmi_details(self, expanded: bool) -> None:
        self.bmi_details.setVisible(expanded)
        self.bmi_details_button.setText(
            "Ocultar explicación" if expanded else "¿Qué significa este dato?"
        )

    def _export_pdf(self) -> None:
        if self.current_evaluation is None:
            self.questionnaire_error.setText(
                "Primero completa la evaluación para generar el plan."
            )
            return

        file_name, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar plan de bienestar",
            "plan-de-bienestar.pdf",
            "Documento PDF (*.pdf)",
        )
        if not file_name:
            return

        destination = Path(file_name)
        if destination.suffix.lower() != ".pdf":
            destination = destination.with_suffix(".pdf")
        try:
            export_evaluation_pdf(self.current_evaluation, destination)
        except (OSError, RuntimeError) as error:
            QMessageBox.critical(
                self,
                "No se pudo generar el PDF",
                f"Revisa la ubicación y vuelve a intentarlo.\n\n{error}",
            )
            return
        QMessageBox.information(
            self,
            "Plan guardado",
            f"Se guardó el PDF en:\n{destination}",
        )

    def _reset_flow(self) -> None:
        for animation in self.metric_animations:
            animation.stop()
        self.metric_animations.clear()
        self.student = None
        self.measurements = None
        self.current_evaluation = None
        self.identifier_input.clear()
        self.birth_date_input.setDate(QDate.currentDate())
        self.measure_button.setText("Tomar mediciones")
        self.measure_continue.setEnabled(False)
        self.export_pdf_button.setEnabled(False)
        self.measurement_status.clear()
        self.questionnaire_error.clear()
        for field_name, answer in self.answer_inputs.items():
            if field_name == "family_history":
                answer.setCurrentIndex(
                    answer.findData("prefer_not_to_say")
                )
            else:
                answer.setCurrentIndex(0)
        if self.identifier_reader is not None:
            self.identifier_input.setText(self.identifier_reader.read_identifier())
        self.result_summary.clear()
        for value in self.result_metric_values.values():
            value.setText("—")
            value.setAccessibleName("")
        self.bmi_details_button.setChecked(False)
        self._toggle_bmi_details(False)
        self.bmi_details.clear()
        self._clear_recommendation_explorer()
        self._update_recommendation_progress(-1)
        self.pages.setCurrentIndex(0)
