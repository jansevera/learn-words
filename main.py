from fastapi import FastAPI, HTTPException
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import date, timedelta
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "words.db"
CREATE_PROGRESS = """
CREATE TABLE IF NOT EXISTS progress (
    word_id TEXT PRIMARY KEY NOT NULL,
    box INTEGER,
    due TEXT,
    last_answered TEXT,
    seen INTEGER NOT NULL DEFAULT 0
)
"""

BOX_WAITING_TIME = [0, 1, 3, 7, 14, 30]

class Answer(BaseModel):
    word_id: str
    correct: bool

app = FastAPI()

origins = [
    "http://localhost",
    "http://localhost:8080",
    "http://localhost:5173",
    "http://192.168.1.3:5173",
    "http://192.168.1.3:4173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_conn():
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

def write_conn():
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

with closing(write_conn()) as conn:
    conn.execute(CREATE_PROGRESS)
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(progress)")]
    if "seen" not in cols:
        conn.execute("ALTER TABLE progress ADD COLUMN seen INTEGER NOT NULL DEFAULT 0")
        conn.execute("UPDATE progress SET seen = 1")
        conn.commit()

        
@app.get("/")
async def root():
    return {"message": "hello"}

@app.get("/words/{word_id}")
def get_word(word_id: str):
    with closing(get_conn()) as conn:
        cur = conn.execute("SELECT * FROM words WHERE id=?", (word_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Word not found")
        else:
            return dict(row)
        
@app.get("/milestones/{milestone}")
def get_milestone(milestone: int):
    with closing(get_conn()) as conn:
        cur = conn.execute("SELECT * FROM words WHERE milestone=? ORDER BY rank", (milestone,))
        rows = cur.fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail="Milestone not found")
        else:
            return [dict(row) for row in rows]

@app.get("/milestones/{milestone}/progress")
def get_milestone_progress(milestone: int):
    with closing(get_conn()) as conn:
        cur = conn.execute("SELECT COUNT(*) AS learned FROM progress INNER JOIN words on words.id == progress.word_id WHERE milestone=? AND box >=3 ORDER BY rank", (milestone,))
        rows = cur.fetchall()
        learned = [r["learned"] for r in rows][0]
        return {"milestone": milestone, "learned": learned, "total": 100}
        
@app.post("/answer/")
def post_answer(body:Answer):
    today = date.today().isoformat()
    with closing(write_conn()) as conn:
        with conn:
            #"correct": True
            row = conn.execute("SELECT box FROM progress WHERE word_id = ?", (body.word_id,)).fetchone()
            box_num = 0 if row is None else row["box"]
            new_box = box_num
            due = today

            if body.correct:
                new_box = min(box_num + 1, 5)
                due = (date.today() + timedelta(BOX_WAITING_TIME[new_box])).isoformat()
            else:
                new_box = 0
                due = today
                    
            conn.execute("INSERT INTO progress (word_id, box, due, last_answered, seen) VALUES (?, ?, ?, ?, 1) ON CONFLICT(word_id) DO UPDATE SET box=excluded.box, due=excluded.due, last_answered=excluded.last_answered, seen = progress.seen + 1",  (body.word_id, new_box, due, today))

@app.get("/next")
def get_next(exclude: str = ""):
    # returns first, any word whose due is today or earlier
    today = date.today().isoformat()
    with closing(get_conn()) as conn:
        due = conn.execute("SELECT * FROM progress INNER JOIN words ON progress.word_id = words.id WHERE due <= ? AND words.id != ? ORDER BY due LIMIT 1", (today, exclude))
        row = due.fetchone()

        if not row:
            new_word = conn.execute("SELECT words.* FROM words LEFT JOIN progress ON words.id = progress.word_id WHERE progress.word_id IS NULL ORDER BY rank LIMIT 1")
            row = new_word.fetchone()
        
        if not row and exclude:
            row = conn.execute("SELECT * FROM words WHERE id = ?", (exclude,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="nothing to study")
        else:
            return dict(row)
        