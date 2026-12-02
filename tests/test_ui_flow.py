import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QBoxLayout,
    QFormLayout,
)

from config.settings import Settings
from db.database import EvaluationDatabase
from app.ui.main_window import MainWindow
from app.ui.report_pdf import export_evaluation_pdf


@pytest.fixture(scope="session")
def qt_app():
    return QApplication.instance() or QApplication([])


def test_user_can_click_through_simulated_evaluation(qt_app, tmp_path):
    database = EvaluationDatabase(tmp_path / "evaluations.db")
    window = MainWindow(Settings(), database)
    window.resize(1280, 800)
    window.show()
    qt_app.processEvents()

    QTest.mouseClick(window.start_button, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 1
    assert window.step_progress_bars[0].value() == 1

    QTest.mouseClick(window.identification_back, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 0
    QTest.mouseClick(window.start_button, Qt.MouseButton.LeftButton)

    window.birth_date_input.setDate(QDate.currentDate().addYears(-16))
    QTest.mouseClick(window.identification_continue, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 2

    QTest.mouseClick(window.measurement_back, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 1
    QTest.mouseClick(window.identification_continue, Qt.MouseButton.LeftButton)

    QTest.mouseClick(window.measure_button, Qt.MouseButton.LeftButton)
    deadline = time.monotonic() + 5
    while window.measurement_task is not None and time.monotonic() < deadline:
        QTest.qWait(20)
    assert window.measurements is not None
    assert window.measure_continue.isEnabled()

    QTest.mouseClick(window.measure_continue, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 3
    QTest.mouseClick(window.questionnaire_back, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 2
    QTest.mouseClick(window.measure_continue, Qt.MouseButton.LeftButton)
    QTest.mouseClick(window.show_results_button, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 3
    assert "Responde cada pregunta" in window.questionnaire_error.text()

    for field_name, answer in window.answer_inputs.items():
        if field_name != "family_history":
            answer.setCurrentIndex(1)
    QTest.mouseClick(window.show_results_button, Qt.MouseButton.LeftButton)

    assert window.pages.currentIndex() == 4
    assert "Interpretación orientativa:" in window.result_summary.text()
    assert window.result_metric_values["bmi"].accessibleName().startswith(
        "IMC informativo:"
    )
    QTest.qWait(950)
    assert (
        window.result_metric_values["weight"].text()
        == f"{window.current_evaluation.measurements.weight_kg:.1f} kg"
    )
    assert (
        window.result_metric_values["height"].text()
        == f"{window.current_evaluation.measurements.height_cm:.1f} cm"
    )
    assert (
        window.result_metric_values["bmi"].text()
        == f"{window.current_evaluation.bmi:.1f}"
    )
    assert window.result_recommendations.count() == len(
        window.current_evaluation.wellness_plan
    )
    assert window.recommendation_counter.text().startswith("SUGERENCIA 01 DE")
    assert len(window.recommendation_buttons) == (
        window.result_recommendations.count()
    )
    for button in window.recommendation_buttons:
        assert button.height() >= button.fontMetrics().height() + 24
        assert button.accessibleName().startswith("Sugerencia ")
        assert button.text()
    window.recommendation_buttons[1].click()
    assert window.result_recommendations.currentIndex() == 1
    assert window.recommendation_buttons[1].isChecked()
    assert not window.recommendation_buttons[0].isChecked()
    assert window.recommendation_counter.text().startswith("SUGERENCIA 02 DE")
    QTest.mouseClick(window.bmi_details_button, Qt.MouseButton.LeftButton)
    assert window.bmi_details.isVisible()
    QTest.mouseClick(window.bmi_details_button, Qt.MouseButton.LeftButton)
    assert not window.bmi_details.isVisible()
    assert database.count_for("DEMO-ESTUDIANTE-01") == 1
    assert window.export_pdf_button.isEnabled()

    pdf_path = tmp_path / "plan.pdf"
    export_evaluation_pdf(window.current_evaluation, pdf_path)
    pdf = pdf_path.read_bytes()
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000
    assert b"DEMO-ESTUDIANTE-01" not in pdf

    QTest.mouseClick(window.results_back, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 3
    window.pages.setCurrentIndex(4)
    window.restart_button.click()
    assert window.pages.currentIndex() == 0
    assert window.result_recommendations.count() == 0
    assert all(
        value.text() == "—"
        for value in window.result_metric_values.values()
    )
    window.close()


def test_popup_controls_keep_light_high_contrast_palettes(qt_app, tmp_path):
    database = EvaluationDatabase(tmp_path / "evaluations.db")
    window = MainWindow(Settings(), database)
    combo_view = window.sex_input.view()
    calendar = window.birth_date_input.calendarWidget()
    calendar_view = calendar.findChild(QAbstractItemView)

    assert combo_view.palette().color(QPalette.ColorRole.Base) == QColor("#ffffff")
    assert combo_view.palette().color(QPalette.ColorRole.Text) == QColor("#000000")
    assert combo_view.palette().color(QPalette.ColorRole.Highlight) == QColor(
        "#e5e5e5"
    )
    assert combo_view.palette().color(QPalette.ColorRole.HighlightedText) == QColor(
        "#000000"
    )
    assert calendar.palette().color(QPalette.ColorRole.Window) == QColor("#ffffff")
    assert calendar_view is not None
    assert calendar_view.palette().color(QPalette.ColorRole.Base) == QColor("#ffffff")
    assert calendar_view.palette().color(QPalette.ColorRole.Text) == QColor("#000000")
    assert calendar.locale().name() == "es_ES"
    assert calendar.firstDayOfWeek() == Qt.DayOfWeek.Monday
    for day in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday):
        assert calendar.weekdayTextFormat(day).foreground().color() == QColor(
            "#000000"
        )
    assert [bar.value() for bar in window.step_progress_bars] == [1, 2, 3, 4]
    window.close()


def test_window_layout_adapts_to_small_and_large_sizes(qt_app, tmp_path):
    database = EvaluationDatabase(tmp_path / "evaluations.db")
    window = MainWindow(Settings(), database)
    window.resize(360, 480)
    window.show()
    qt_app.processEvents()

    assert window.metrics_layout.direction() == QBoxLayout.Direction.TopToBottom
    assert (
        window.result_metrics_layout.direction()
        == QBoxLayout.Direction.TopToBottom
    )
    assert (
        window.identification_form.rowWrapPolicy()
        == QFormLayout.RowWrapPolicy.WrapAllRows
    )
    assert all(
        layout.direction() == QBoxLayout.Direction.TopToBottom
        for layout in window.action_layouts
    )
    assert all(
        area.horizontalScrollBarPolicy()
        == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        for area in window.page_scroll_areas
    )
    assert all(logo.renderer().isValid() for logo in window.logo_widgets)
    assert window.width() == 360
    assert "font-size: 56px" in window.hero_title.styleSheet()
    for index, area in enumerate(window.page_scroll_areas, start=1):
        window.pages.setCurrentIndex(index)
        qt_app.processEvents()
        page = area.widget().layout().itemAt(1).widget()
        assert page.width() <= area.viewport().width()

    window.resize(1280, 800)
    qt_app.processEvents()

    assert window.metrics_layout.direction() == QBoxLayout.Direction.LeftToRight
    assert (
        window.result_metrics_layout.direction()
        == QBoxLayout.Direction.LeftToRight
    )
    assert (
        window.identification_form.rowWrapPolicy()
        == QFormLayout.RowWrapPolicy.DontWrapRows
    )
    assert all(
        layout.direction() == QBoxLayout.Direction.LeftToRight
        for layout in window.action_layouts
    )
    assert "font-size: 153px" in window.hero_title.styleSheet()
    window.close()
