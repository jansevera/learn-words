from fastapi import FastAPI, HTTPException
import sqlite3
from pathlib import Path
from contextlib import closing

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "words.db"

app = FastAPI()

def get_conn():
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    return conn

@app.get("/")
async def root():
    return {"message": "hello"}

@app.get("/words/{word_id}")
def get_word(word_id: str):
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT * FROM words WHERE id=?", (word_id,))
    rows = cur.fetchone()
    if rows == None:
        raise HTTPException(status_code=404, detail="Word not found")
    else:
        return dict(rows)
        
@app.get("/milestones/{milestone}")
def get_milestone(milestone: int):
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT * FROM words WHERE milestone=? ORDER BY rank", (milestone,))
    rows = cur.fetchall()
    if rows == []:
        raise HTTPException(status_code=404, detail="Milestone not found")
    else:
        return [dict(row) for row in rows]
