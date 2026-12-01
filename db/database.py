import sqlite3
from pathlib import Path

from core.models import Evaluation, Measurements, Student


class EvaluationDatabase:
    def __init__(self, path: str | Path = "data/kiosco.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS evaluations (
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

    def save(self, evaluation: Evaluation) -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO evaluations (
                    identifier, birth_date, sex, weight_kg, height_cm, bmi,
                    bmi_interpretation, questionnaire_score, questionnaire_level,
                    recommendations, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluation.student.identifier,
                    evaluation.student.birth_date.isoformat(),
                    evaluation.student.sex,
                    evaluation.measurements.weight_kg,
                    evaluation.measurements.height_cm,
                    evaluation.bmi,
                    evaluation.bmi_interpretation,
                    evaluation.questionnaire_score,
                    evaluation.questionnaire_level,
                    "\n".join(evaluation.recommendations),
                    evaluation.created_at.isoformat(),
                ),
            )
            return int(cursor.lastrowid)

    def count_for(self, identifier: str) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM evaluations WHERE identifier = ?",
                (identifier,),
            ).fetchone()
            return int(row[0])
