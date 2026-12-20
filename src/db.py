import os
import sqlite3
import hashlib
import secrets
from contextlib import contextmanager
from pathlib import Path

DB = Path(os.environ.get("REPAIR_DB", "repair.sqlite"))
SERVICES = [(1, "Диагностика", 500), (2, "Ремонт ноутбука", 1500),
            (3, "Ремонт смартфона", 1200)]
STATUSES = [(1, "Новая"), (2, "В работе"), (3, "Готова"), (4, "Закрыта")]


@contextmanager
def connection():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)


def init():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connection() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS service(id INTEGER PRIMARY KEY, title TEXT, price INTEGER);
        CREATE TABLE IF NOT EXISTS client(id INTEGER PRIMARY KEY, name TEXT, phone TEXT);
        CREATE TABLE IF NOT EXISTS status(id INTEGER PRIMARY KEY, title TEXT);
        CREATE TABLE IF NOT EXISTS employee(id INTEGER PRIMARY KEY, login TEXT UNIQUE,
            salt BLOB, password BLOB);
        CREATE TABLE IF NOT EXISTS request(id INTEGER PRIMARY KEY, code TEXT UNIQUE,
            client_id INTEGER REFERENCES client(id), service_id INTEGER REFERENCES service(id),
            status_id INTEGER REFERENCES status(id), description TEXT,
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,
            request_id INTEGER REFERENCES request(id), status_id INTEGER REFERENCES status(id),
            employee_id INTEGER REFERENCES employee(id), changed TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
        con.executemany("INSERT OR IGNORE INTO service VALUES(?,?,?)", SERVICES)
        con.executemany("INSERT OR IGNORE INTO status VALUES(?,?)", STATUSES)
        if not con.execute("SELECT id FROM employee").fetchone():
            password = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(12)
            salt = secrets.token_bytes(16)
            con.execute("INSERT INTO employee VALUES(1,?,?,?)",
                        ("demo", salt, password_hash(password, salt)))
            print("Логин: demo; пароль:", password, flush=True)
