from contextlib import closing
from datetime import date
import json
import sqlite3

from core.models import Evaluation, Measurements, PlanItem, Student
from db.database import EvaluationDatabase


def test_save_and_count(tmp_path):
    database = EvaluationDatabase(tmp_path / "test.db")
    student = Student("TEST-001", date(2010, 1, 1), "unspecified")
    evaluation = Evaluation(
        student=student,
        measurements=Measurements(60, 160),
        bmi=23.4,
        bmi_interpretation="Orientación informativa",
        wellness_plan=(
            PlanItem(
                "Movimiento",
                "Empieza con algo pequeño",
                "Prueba caminar a un ritmo cómodo.",
                "Dos momentos flexibles esta semana.",
            ),
        ),
        created_at=date.today(),
    )
    row_id = database.save(evaluation)
    assert database.count_for("TEST-001") == 1
    with closing(sqlite3.connect(database.path)) as connection:
        row = connection.execute(
            "SELECT wellness_plan FROM evaluations WHERE id = ?",
            (row_id,),
        ).fetchone()
    assert json.loads(row[0])[0]["focus"] == "Movimiento"
    database.path.unlink()
    assert not database.path.exists()


def test_migrates_legacy_evaluations_without_losing_history(tmp_path):
    path = tmp_path / "legacy.db"
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    identifier TEXT NOT NULL,
                    birth_date TEXT NOT NULL,
                    sex TEXT NOT NULL,
                    weight_kg REAL NOT NULL,
                    height_cm REAL NOT NULL,
                    bmi REAL NOT NULL,
                    bmi_interpretation TEXT NOT NULL,
                    questionnaire_score INTEGER NOT NULL,
                    questionnaire_level TEXT NOT NULL,
                    recommendations TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO evaluations VALUES (
                    7, 'DEMO-OLD', '2010-01-01', 'unspecified',
                    60, 160, 23.4, 'Orientación anterior',
                    2, 'Moderado', 'Recomendación anterior', '2026-01-01'
                )
                """
            )

    database = EvaluationDatabase(path)
    assert database.count_for("DEMO-OLD") == 1
    with closing(sqlite3.connect(path)) as connection:
        row = connection.execute(
            """
            SELECT wellness_plan, previous_questionnaire_score,
                   previous_questionnaire_level, previous_recommendations
            FROM evaluations WHERE id = 7
            """
        ).fetchone()

    assert row == ("[]", 2, "Moderado", "Recomendación anterior")
