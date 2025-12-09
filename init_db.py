import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "books.db")

def init_db():
    with sqlite3.connect(DB_PATH) as conn, open("schema.sql", "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    print("Database initialized")

if __name__ == "__main__":
    init_db()
