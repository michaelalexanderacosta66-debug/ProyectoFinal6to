import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from db.database import EvaluationDatabase
from app.ui.main_window import MainWindow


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

    assert window.pages.currentIndex() == 4
    assert "IMC:" in window.result_summary.text()
    assert database.count_for("DEMO-ESTUDIANTE-01") == 1

    window.close()
