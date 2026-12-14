import sqlite3, json, pathlib
DB = pathlib.Path(__file__).parent / "factcheck.db"
def _c():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP, text TEXT, language TEXT, verdict TEXT, confidence REAL, latency REAL, result TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS quiz(id INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP, phase TEXT, level INT, correct INT)")
    return c
def save_check(r):
    with _c() as c: c.execute("INSERT INTO checks(text,language,verdict,confidence,latency,result) VALUES(?,?,?,?,?,?)",
        (r["text"], r["language"], r["verdict"], r["confidence"], r["latency"], json.dumps(r, default=str)))
def save_quiz(phase, level, correct):
    with _c() as c: c.execute("INSERT INTO quiz(phase,level,correct) VALUES(?,?,?)", (phase, level, int(correct)))
def history(): 
    with _c() as c: return c.execute("SELECT ts,text,language,verdict,confidence FROM checks ORDER BY id DESC LIMIT 50").fetchall()
def quiz_rows():
    with _c() as c: return c.execute("SELECT phase,level,correct FROM quiz ORDER BY id").fetchall()
