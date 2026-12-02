import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QBoxLayout, QFormLayout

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

    window.birth_date_input.setDate(QDate.currentDate().addYears(-16))
    QTest.mouseClick(window.identification_continue, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 2

    QTest.mouseClick(window.measure_button, Qt.MouseButton.LeftButton)
    deadline = time.monotonic() + 5
    while window.measurement_task is not None and time.monotonic() < deadline:
        QTest.qWait(20)
    assert window.measurements is not None
    assert window.measure_continue.isEnabled()

    QTest.mouseClick(window.measure_continue, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 3
    QTest.mouseClick(window.show_results_button, Qt.MouseButton.LeftButton)
    assert window.pages.currentIndex() == 3
    assert "Responde cada pregunta" in window.questionnaire_error.text()

    for field_name, answer in window.answer_inputs.items():
        if field_name != "family_history":
            answer.setCurrentIndex(1)
    QTest.mouseClick(window.show_results_button, Qt.MouseButton.LeftButton)

    assert window.pages.currentIndex() == 4
    assert "IMC:" in window.result_summary.text()
    assert database.count_for("DEMO-ESTUDIANTE-01") == 1
    assert window.export_pdf_button.isEnabled()

    pdf_path = tmp_path / "plan.pdf"
    export_evaluation_pdf(window.current_evaluation, pdf_path)
    pdf = pdf_path.read_bytes()
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000
    assert b"DEMO-ESTUDIANTE-01" not in pdf

    window.close()


def test_window_layout_adapts_to_small_and_large_sizes(qt_app, tmp_path):
    database = EvaluationDatabase(tmp_path / "evaluations.db")
    window = MainWindow(Settings(), database)
    window.resize(360, 480)
    window.show()
    qt_app.processEvents()

    assert window.metrics_layout.direction() == QBoxLayout.Direction.TopToBottom
    assert (
        window.identification_form.rowWrapPolicy()
        == QFormLayout.RowWrapPolicy.WrapAllRows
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
        window.identification_form.rowWrapPolicy()
        == QFormLayout.RowWrapPolicy.DontWrapRows
    )
    assert "font-size: 153px" in window.hero_title.styleSheet()
    window.close()
