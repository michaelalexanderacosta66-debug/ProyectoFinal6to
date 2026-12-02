from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from typing import Iterator

from core.models import Evaluation


class EvaluationDatabase:
    def __init__(self, path: str | Path = "data/kiosco.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as connection:
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' "
                "AND name = 'evaluations'"
            ).fetchone()
            if table is None:
                self._create_table(connection)
                return

            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(evaluations)"
                )
            }
            if "wellness_plan" in columns:
                return

            legacy_columns = {
                "questionnaire_score",
                "questionnaire_level",
                "recommendations",
            }
            if not legacy_columns.issubset(columns):
                raise sqlite3.DatabaseError(
                    "La estructura de evaluaciones no es compatible."
                )

            connection.execute(
                "ALTER TABLE evaluations RENAME TO evaluations_previous"
            )
            self._create_table(connection)
            connection.execute(
                """
                INSERT INTO evaluations (
                    id, identifier, birth_date, sex, weight_kg, height_cm,
                    bmi, bmi_interpretation, wellness_plan, created_at,
                    previous_questionnaire_score, previous_questionnaire_level,
                    previous_recommendations
                )
                SELECT
                    id, identifier, birth_date, sex, weight_kg, height_cm,
                    bmi, bmi_interpretation, '[]', created_at,
                    questionnaire_score, questionnaire_level, recommendations
                FROM evaluations_previous
                """
            )
            connection.execute("DROP TABLE evaluations_previous")

    @staticmethod
    def _create_table(connection: sqlite3.Connection) -> None:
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
                wellness_plan TEXT NOT NULL,
                created_at TEXT NOT NULL,
                previous_questionnaire_score INTEGER,
                previous_questionnaire_level TEXT,
                previous_recommendations TEXT
            )
            """
        )

    def save(self, evaluation: Evaluation) -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO evaluations (
                    identifier, birth_date, sex, weight_kg, height_cm, bmi,
                    bmi_interpretation, wellness_plan, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluation.student.identifier,
                    evaluation.student.birth_date.isoformat(),
                    evaluation.student.sex,
                    evaluation.measurements.weight_kg,
                    evaluation.measurements.height_cm,
                    evaluation.bmi,
                    evaluation.bmi_interpretation,
                    json.dumps(
                        [
                            {
                                "focus": item.focus,
                                "title": item.title,
                                "action": item.action,
                                "cadence": item.cadence,
                            }
                            for item in evaluation.wellness_plan
                        ],
                        ensure_ascii=False,
                    ),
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
