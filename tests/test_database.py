from datetime import date

from core.models import Evaluation, Measurements, Student
from db.database import EvaluationDatabase


def test_save_and_count(tmp_path):
    database = EvaluationDatabase(tmp_path / "test.db")
    student = Student("TEST-001", date(2010, 1, 1), "unspecified")
    evaluation = Evaluation(
        student,
        Measurements(60, 160),
        23.4,
        "Rango orientativo",
        1,
        "Bajo dentro de esta escala orientativa",
        ("Mantén hábitos saludables.",),
        date.today(),
    )
    database.save(evaluation)
    assert database.count_for("TEST-001") == 1
    database.path.unlink()
    assert not database.path.exists()
