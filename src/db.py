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


def authenticate(login, password):
    with connection() as con:
        row = con.execute("SELECT * FROM employee WHERE login=?", (login,)).fetchone()
        return row["id"] if row and secrets.compare_digest(
            row["password"], password_hash(password, row["salt"])) else None


def services():
    with connection() as con:
        return con.execute("SELECT * FROM service ORDER BY id").fetchall()


def create_request(name, phone, service, description):
    # клиент и заявка записываются одной транзакцией
    code = secrets.token_hex(8).upper()
    with connection() as con:
        client = con.execute("INSERT INTO client(name, phone) VALUES(?,?)",
                             (name, phone)).lastrowid
        con.execute("""INSERT INTO request(code,client_id,service_id,status_id,description)
                    VALUES(?,?,?,1,?)""", (code, client, service, description))
    return code


QUERY = """SELECT r.*, c.name, c.phone, s.title AS service, st.title AS status
           FROM request r JOIN client c ON c.id=r.client_id
           JOIN service s ON s.id=r.service_id JOIN status st ON st.id=r.status_id"""


def find(code):
    with connection() as con:
        return con.execute(QUERY + " WHERE r.code=?", (code,)).fetchone()


def listing(q="", status=""):
    q = q.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    with connection() as con:
        return con.execute(QUERY + """ WHERE (r.code LIKE ? ESCAPE '!' OR c.name LIKE ? ESCAPE '!')
                  AND (?='' OR r.status_id=?) ORDER BY r.id DESC""",
                           ("%"+q+"%", "%"+q+"%", status, status)).fetchall()


def change(code, status, employee):
    with connection() as con:
        row = con.execute("SELECT id,status_id FROM request WHERE code=?", (code,)).fetchone()
        if not row:
            return False
        if row["status_id"] != status:
            con.execute("UPDATE request SET status_id=? WHERE id=?", (status,row["id"]))
            con.execute("INSERT INTO history(request_id,status_id,employee_id) VALUES(?,?,?)",
                        (row["id"], status, employee))
        return True
