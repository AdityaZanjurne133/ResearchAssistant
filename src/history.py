
import sqlite3
from pathlib import Path
from datetime import datetime
import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_PROJECT_PATH = os.getenv("BASE_PROJECT_PATH")

DB_NAME = "research_history_v2"
DB_PATH = os.path.join(BASE_PROJECT_PATH, "generated_articles", f"{DB_NAME}.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_history_db():
    os.makedirs(os.path.join(BASE_PROJECT_PATH, "generated_articles"), exist_ok=True)

    with get_connection() as conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS {DB_NAME} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                introduction TEXT NOT NULL,
                body TEXT NOT NULL,
                conclusion TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Check existing columns
        cursor = conn.execute(f"""
            PRAGMA table_info({DB_NAME})
        """)

        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        # Add missing columns
        new_columns = {
            "trace_file_dir": "TEXT",
            "article_evaluation_json": "TEXT",
            "citation_evaluation_json": "TEXT"
        }

        for column, data_type in new_columns.items():

            if column not in existing_columns:
                conn.execute(f"""
                    ALTER TABLE {DB_NAME}
                    ADD COLUMN {column} {data_type}
                """)

        conn.commit()


def save_research(
    topic: str,
    introduction: str,
    body: str,
    conclusion: str,
    trace_file_dir: str = None
) -> int:
    
    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with get_connection() as conn:
        cursor = conn.execute(f"""
            INSERT INTO {DB_NAME} (
                topic,
                introduction,
                body,
                conclusion,
                created_at,
                trace_file_dir
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            topic,
            introduction,
            body,
            conclusion,
            created_at,
            trace_file_dir
        ))

        conn.commit()
        return cursor.lastrowid


def update_research_evaluations(
    research_id: int,
    article_evaluation: dict = None,
    citation_evaluation: dict = None
):

    updates = []
    values = []

    if article_evaluation is not None:
        updates.append("article_evaluation_json = ?")
        values.append(json.dumps(article_evaluation))

    if citation_evaluation is not None:
        updates.append("citation_evaluation_json = ?")
        values.append(json.dumps(citation_evaluation))

    if not updates:
        return

    values.append(research_id)

    with get_connection() as conn:
        conn.execute(
            f"""
            UPDATE {DB_NAME}
            SET {", ".join(updates)}
            WHERE id = ?
            """,
            values
        )

        conn.commit()

def update_trace_file_dirs(
    research_id: int,
    trace_file_dir: str = None
):

    updates = []
    values = []

    if trace_file_dir is not None:
        updates.append("trace_file_dir = ?")
        values.append(trace_file_dir)

    if not updates:
        return

    values.append(research_id)

    with get_connection() as conn:
        conn.execute(
            f"""
            UPDATE {DB_NAME}
            SET {", ".join(updates)}
            WHERE id = ?
            """,
            values
        )

        conn.commit()


def get_research_history():
    with get_connection() as conn:
        cursor = conn.execute(f"""
            SELECT id, topic, created_at
            FROM {DB_NAME}
            ORDER BY created_at DESC, id DESC
        """)

        return cursor.fetchall()


def get_research_by_id(research_id: int):
    with get_connection() as conn:
        cursor = conn.execute(f"""
            SELECT id,
                topic,
                introduction,
                body,
                conclusion,
                created_at,
                trace_file_dir,
                article_evaluation_json,
                citation_evaluation_json
            FROM {DB_NAME}
            WHERE id = ?
        """, (research_id,))

        return cursor.fetchone()
