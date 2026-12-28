import sqlite3
from pathlib import Path
DB = Path(__file__).parent / "data" / "poliklinika.db"

def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS role_cases(
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, member_id INTEGER,
            actor_id INTEGER, case_type TEXT, removed_roles TEXT, restored INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS applications(
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, member_id INTEGER,
            sanitizer_id INTEGER, evidence_url TEXT, status TEXT DEFAULT 'pending')""")

def add_case(guild, member, actor, kind, roles):
    with connect() as c:
        cur = c.execute("INSERT INTO role_cases(guild_id,member_id,actor_id,case_type,removed_roles) VALUES(?,?,?,?,?)",
                        (guild, member, actor, kind, ",".join(map(str, roles))))
        return cur.lastrowid

def case(case_id):
    with connect() as c:
        return c.execute("SELECT * FROM role_cases WHERE id=?", (case_id,)).fetchone()

def restored(case_id):
    with connect() as c:
        c.execute("UPDATE role_cases SET restored=1 WHERE id=?", (case_id,))

def add_application(guild, member, sanitizer, url):
    with connect() as c:
        cur = c.execute("INSERT INTO applications(guild_id,member_id,sanitizer_id,evidence_url) VALUES(?,?,?,?)",
                        (guild, member, sanitizer, url))
        return cur.lastrowid

def application(app_id):
    with connect() as c:
        return c.execute("SELECT * FROM applications WHERE id=?", (app_id,)).fetchone()

def application_status(app_id, status):
    with connect() as c:
        c.execute("UPDATE applications SET status=? WHERE id=?", (status, app_id))
