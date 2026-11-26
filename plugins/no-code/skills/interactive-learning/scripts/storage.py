"""Persist immutable material versions and session-scoped progress in SQLite."""

from contextlib import closing, contextmanager
import json
from pathlib import Path
import secrets
import sqlite3

from material import InputError

SCHEMA = """
BEGIN;
CREATE TABLE IF NOT EXISTS material_versions (
    id INTEGER PRIMARY KEY,
    document TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    material_version_id INTEGER NOT NULL REFERENCES material_versions (id)
);
CREATE TABLE IF NOT EXISTS answers (
    session_id TEXT NOT NULL REFERENCES sessions (id),
    question_id TEXT NOT NULL,
    choice_id TEXT NOT NULL,
    correct INTEGER NOT NULL CHECK (correct IN (0, 1)),
    PRIMARY KEY (session_id, question_id)
);
CREATE TABLE IF NOT EXISTS readings (
    session_id TEXT NOT NULL REFERENCES sessions (id),
    reading_id TEXT NOT NULL,
    PRIMARY KEY (session_id, reading_id)
);
COMMIT;
"""


class NotFound(LookupError):
    pass


class Store:
    def __init__(self, directory: Path):
        self.path = directory / "learning.sqlite3"

    @contextmanager
    def transaction(self, *, write=False):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        finally:
            db.close()

    def initialize(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.executescript(SCHEMA)

    def check_session(self, session_id):
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM sessions WHERE id = ?", (session_id,)).fetchone() is None:
                raise NotFound("Unknown session")

    def register(self, material):
        with self.transaction(write=True) as db:
            version = db.execute(
                "INSERT INTO material_versions (document) VALUES (?)",
                (json.dumps(material, ensure_ascii=False),),
            ).lastrowid
            return self.new_session(db, version)

    def retry(self, session_id):
        with self.transaction(write=True) as db:
            version, _ = self.load(db, session_id)
            return self.new_session(db, version)

    @staticmethod
    def new_session(db, version):
        session_id = secrets.token_urlsafe(32)
        db.execute("INSERT INTO sessions VALUES (?, ?)", (session_id, version))
        return session_id

    @staticmethod
    def load(db, session_id):
        row = db.execute(
            """SELECT material_versions.id, document FROM sessions
               JOIN material_versions ON material_versions.id = sessions.material_version_id
               WHERE sessions.id = ?""",
            (session_id,),
        ).fetchone()
        if row is None:
            raise NotFound("Unknown session")
        return row["id"], json.loads(row["document"])

    @staticmethod
    def block(material, block_id, kind):
        for block in material["blocks"]:
            if block["id"] == block_id and block["type"] == kind:
                return block
        raise NotFound(f"Unknown {kind} block")

    @staticmethod
    def answer_result(row):
        return {
            "question_id": row["question_id"],
            "choice_id": row["choice_id"],
            "correct": bool(row["correct"]),
        }

    def submit_answer(self, session_id, question_id, choice_id):
        with self.transaction(write=True) as db:
            _, material = self.load(db, session_id)
            question = self.block(material, question_id, "quiz")
            row = db.execute(
                "SELECT * FROM answers WHERE session_id = ? AND question_id = ?",
                (session_id, question_id),
            ).fetchone()
            if row is None:
                if not any(choice["id"] == choice_id for choice in question["choices"]):
                    raise InputError("$.choice_id", "Unknown choice ID")
                correct = choice_id == question["correct_choice_id"]
                db.execute(
                    "INSERT INTO answers VALUES (?, ?, ?, ?)",
                    (session_id, question_id, choice_id, correct),
                )
                row = {"question_id": question_id, "choice_id": choice_id, "correct": correct}
            return {**self.answer_result(row), "explanation": question["explanation"]}

    def finish_reading(self, session_id, reading_id):
        with self.transaction(write=True) as db:
            _, material = self.load(db, session_id)
            self.block(material, reading_id, "reading")
            db.execute(
                """INSERT INTO readings VALUES (?, ?)
                   ON CONFLICT (session_id, reading_id) DO NOTHING""",
                (session_id, reading_id),
            )
        return {"reading_id": reading_id, "completed": True}

    def result(self, session_id, question_id=None, *, for_browser=False):
        with self.transaction() as db:
            version, material = self.load(db, session_id)
            if question_id is not None:
                answer = db.execute(
                    "SELECT * FROM answers WHERE session_id = ? AND question_id = ?",
                    (session_id, question_id),
                ).fetchone()
                if answer is None:
                    raise NotFound("No submitted answer for this question")
                question = self.block(material, question_id, "quiz")
                return {
                    "session_id": session_id,
                    "material_version_id": version,
                    **self.answer_result(answer),
                    "question": question["question"],
                    "choices": question["choices"],
                    "correct_choice_id": question["correct_choice_id"],
                    "explanation": question["explanation"],
                }
            answers = {
                row["question_id"]: self.answer_result(row)
                for row in db.execute("SELECT * FROM answers WHERE session_id = ?", (session_id,))
            }
            readings = {
                row["reading_id"]
                for row in db.execute(
                    "SELECT reading_id FROM readings WHERE session_id = ?", (session_id,)
                )
            }
        return self.summary(session_id, version, material, answers, readings, for_browser)

    @staticmethod
    def summary(session_id, version, material, answers, readings, for_browser):
        result = {
            "session_id": session_id,
            "material_version_id": version,
            "status": "not_started",
            "answers": [],
            "completed_reading_ids": [],
        }
        if for_browser:
            result["material"] = {**material, "blocks": []}

        for block in material["blocks"]:
            block_id = block["id"]
            if block_id in readings:
                result["completed_reading_ids"].append(block_id)
            if block_id in answers:
                answer = answers[block_id]
                if for_browser:
                    answer = {**answer, "explanation": block["explanation"]}
                result["answers"].append(answer)
            if for_browser:
                public_block = {
                    key: value
                    for key, value in block.items()
                    if key not in ("correct_choice_id", "explanation")
                }
                result["material"]["blocks"].append(public_block)

        completed = len(answers) + len(readings)
        if completed == len(material["blocks"]):
            result["status"] = "completed"
        elif completed:
            result["status"] = "in_progress"
        return result
