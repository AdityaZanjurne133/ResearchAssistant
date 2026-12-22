
import sqlite3
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_PROJECT_PATH = os.getenv("BASE_PROJECT_PATH")

DB_PATH = os.path.join(BASE_PROJECT_PATH, "generated_articles", "research_history_v2.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_history_db():
    os.makedirs(os.path.join(BASE_PROJECT_PATH, "generated_articles"), exist_ok=True)

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS research_history_v2 (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                introduction TEXT NOT NULL,
                body TEXT NOT NULL,
                conclusion TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def save_research(topic: str, introduction: str, body: str, conclusion: str) -> int:
    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO research_history_v2 (topic, introduction, body, conclusion, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (topic, introduction, body, conclusion, created_at))

        conn.commit()
        return cursor.lastrowid


def get_research_history():
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT id, topic, created_at
            FROM research_history_v2
            ORDER BY created_at DESC, id DESC
        """)

        return cursor.fetchall()


def get_research_by_id(research_id: int):
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT id, topic, introduction, body, conclusion, created_at
            FROM research_history_v2
            WHERE id = ?
        """, (research_id,))

        return cursor.fetchone()
