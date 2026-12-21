from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import date, timedelta
from pydantic import BaseModel
import ask_qwen
import json
import openai
import write_image_prompts as qwen
from pos_filter import pos_filter_sql

ROOT = Path(__file__).resolve().parent.parent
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

CREATE_EXPLANATION = """
CREATE TABLE IF NOT EXISTS explanations (
    word_id TEXT PRIMARY KEY NOT NULL,
    json TEXT,
    created TEXT
    )    
"""

CREATE_HINTS = """
CREATE TABLE IF NOT EXISTS hints (
    word_id TEXT PRIMARY KEY NOT NULL,
    imageable INTEGER,
    prompt TEXT
    )    
"""

CREATE_EXERCISES = """
CREATE TABLE IF NOT EXISTS exercises (
    id INTEGER PRIMARY KEY,
    word_id TEXT,
    json TEXT, 
    type TEXT,
    created TEXT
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
    conn.execute(CREATE_EXPLANATION)
    conn.execute(CREATE_HINTS)
    conn.execute(CREATE_EXERCISES)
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


def _get_word_row(word_id: str):
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Word not found")
    return dict(row)

@app.get("/explain/{word_id}")
def get_explain(word_id: str):
    _get_word_row(word_id)
    with closing(get_conn()) as conn:
        cached = conn.execute("SELECT json FROM explanations WHERE word_id = ? LIMIT 1", (word_id,)).fetchone()
        if cached is not None:
            return json.loads(cached["json"])
        return get_explain_new(word_id)


@app.get("/explain/{word_id}/new")
def get_explain_new(word_id: str):
    row = _get_word_row(word_id)
    try:
        result = ask_qwen.explain(row["word"], row["reading"], row["meanings"])
        payload={
            "word": result["word"].model_dump(),
            "timing": result["timing"],
            "usage": result["usage"].model_dump() if result["usage"] else None,
        }
    except openai.APIConnectionError:
        # Unsloth Studio isn't running (or the request timed out)
        raise HTTPException(503, "Qwen is offline")
    except RuntimeError:
        raise HTTPException(502, "Qwen gave no usable answer")

    today = date.today().isoformat()
        
    with closing(write_conn()) as conn2:
        conn2.execute("INSERT INTO explanations (word_id, json, created) VALUES (?, ?, ?) ON CONFLICT(word_id) DO UPDATE SET json=excluded.json, created=excluded.created", (word_id, json.dumps(payload, ensure_ascii=False), today))
        conn2.commit()
    
    return payload

@app.get("/hint/{word_id}/create")
def _create_hint_prompt(word_id: str):
    row = _get_word_row(word_id)
    try:
        result = qwen.get_image_prompt(row["word"], row["reading"], row["meanings"])
        payload={
            "word_id": word_id,
            "word": row["word"],
            "prompt": result["prompt"].model_dump(),
        }
    except openai.APIConnectionError:
            # Unsloth Studio isn't running (or the request timed out)
            raise HTTPException(503, "Qwen is offline")
    except RuntimeError:
        raise HTTPException(502, "Qwen gave no usable answer")

    with closing(write_conn()) as conn:
        conn.execute("INSERT INTO hints (word_id, imageable, prompt) VALUES (?, ?, ?) ON CONFLICT (word_id) DO UPDATE SET imageable=excluded.imageable, prompt=excluded.prompt", (word_id, payload["prompt"]["imageable"], payload["prompt"]["image_prompt"]))
        #conn.execute("INSERT INTO hints (word_id, imageable, prompt) VALUES (?, ?, ?) ON CONFLICT (word_id) DO NOTHING", (word_id, payload["prompt"]["imageable"], payload["prompt"]["image_prompt"]))
        conn.commit()

    return payload

@app.get("/milestones/{milestone}/image-prompts")
def create_milestone_prompts(milestone: int):
    pos_sql, pos_params = pos_filter_sql("w")
    with closing(get_conn()) as conn:
        rows = conn.execute(
            f"""SELECT w.id, w.rank FROM words w
                WHERE w.milestone = ? AND w.id NOT IN (SELECT word_id FROM hints) AND {pos_sql}
                ORDER BY w.rank""",
            (milestone, *pos_params),
        ).fetchall()
        #rows = conn.execute("SELECT id, rank FROM words WHERE milestone=? ORDER BY rank", (milestone,)).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="Nothing to do\n")

    return _stream_hint_prompts(rows)


# Not under /milestones/...: "/milestones/{milestone}/image-prompts" is registered first
# and would catch e.g. "/milestones/all/image-prompts" and fail int validation (422).
@app.get("/image-prompts")
def create_all_prompts():
    pos_sql, pos_params = pos_filter_sql("w")
    with closing(get_conn()) as conn:
        rows = conn.execute(
            f"""SELECT w.id, w.rank, w.milestone FROM words w
                WHERE w.id NOT IN (SELECT word_id FROM hints) AND {pos_sql}
                ORDER BY w.milestone, w.rank""",
            pos_params,
        ).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="Nothing to do\n")

    return _stream_hint_prompts(rows)


def _hint_prompt_line(row):
    payload = _create_hint_prompt(row["id"])
    p = payload["prompt"]
    return f"{payload['word']} imageable={p['imageable']} | {p['image_prompt']}"


def _stream_hint_prompts(rows):
    return _stream_rows(rows, _hint_prompt_line)


@app.get("/milestones/{milestone}/exercises")
def create_milestone_exercises(milestone: int):
    with closing(get_conn()) as conn:
        rows = conn.execute(
            """SELECT w.id, w.rank, w.word FROM words w
                WHERE w.milestone = ?
                  AND w.id NOT IN (SELECT word_id FROM exercises WHERE type = 'fill_sentence')
                ORDER BY w.rank""",
            (milestone,),
        ).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="Nothing to do\n")

    return _stream_rows(rows, _exercise_line)


def _exercise_line(row):
    p = create_sentence(row["id"])
    return f"{row['word']} | {p['sentence']} | {p['translation']}"


def _stream_rows(rows, make_line):
    # make_line(row) does the work for one word and returns its log text.
    def run():
        for i, row in enumerate(rows, 1):
            prefix = f"[{i}/{len(rows)}]"
            if "milestone" in row.keys():
                prefix += f" m{row['milestone']}"
            try:
                line = f"{prefix} {make_line(row)}"
            except HTTPException as e:
                line = f"{prefix} {row['id']} FAILED: {e.detail}"

            print(line)
            yield line + "\n"
        yield "done\n"

    return StreamingResponse(
            run(),
            media_type="text/plain; charset=utf-8",
            headers={"X-Content-Type-Options": "nosniff"},  # stops Chrome holding back the first few lines
        )

@app.get("/leitner-boxes")
def get_leitner_boxes():
    with closing(get_conn()) as conn:
        rows = conn.execute("SELECT box, COUNT(box) AS learned FROM progress GROUP BY box ORDER BY box").fetchall()
        box = [r["box"] for r in rows]
        learned = [r["learned"] for r in rows]
        return {"box": box, "learned": learned}

@app.get("/fill/sentence/{word_id}")
def get_sentence(word_id: str):
    word_type = ""
    with closing(get_conn()) as conn:
        sentence = conn.execute("SELECT * FROM exercises WHERE word_id = ?", (word_id,)).fetchone()
        if sentence is None:
            raise HTTPException(status_code=404, detail="No exercise for this word yet")
        
        #get random words
        word = conn.execute("SELECT * FROM words WHERE id = ?", (word_id,)).fetchone()
        if word is None:
            raise HTTPException(status_code=404, detail="Word ID not found.")
        word_type = word["part_of_speech"]

        other_words = conn.execute(
            """ SELECT words.word, words.meanings FROM progress 
                INNER JOIN words ON progress.word_id = words.id
                WHERE progress.box > 1 AND words.id != ?
                ORDER BY (words.part_of_speech = ?) DESC, RANDOM()
                LIMIT 3""", 
            (word_id, word_type,)
        ).fetchall()
        #ORDER BY (substr(words.part_of_speech || ',', 1, instr(words.part_of_speech || ',', ',') - 1) = substr(? || ',', 1, instr(? || ',', ',') - 1)) DESC, RANDOM()

    payload = json.loads(sentence["json"])
    payload["choices"] = [dict(r) for r in other_words]

    return payload



@app.get("/fill/sentence/{word_id}/create")
def create_sentence(word_id: str):
    word = _get_word_row(word_id)
    result = {}
    with closing(get_conn()) as conn:
        # New words are introduced by rank, so everything ranked lower is known by the time this word comes up.
        rows = conn.execute("SELECT word FROM words WHERE rank < ? ORDER BY rank", (word["rank"],)).fetchall()
        knowList = [k["word"] for k in rows]
        
    try:    
        result = ask_qwen.get_sentence(wordSearched=word["word"], reading=word["reading"], listOfKnownWords=knowList)
    except openai.APIConnectionError:
        raise HTTPException(503, "Qwen is offline")
    except RuntimeError:
        raise HTTPException(502, "Qwen gave no usable answer")

    payload = {"word_id": word_id, "word_meaning": word["meanings"].split(";")[0].strip(), **result["sentence"].model_dump()}

    with closing(write_conn()) as conn:
        today = date.today().isoformat()
        conn.execute("INSERT INTO exercises (word_id, json, type, created) VALUES (?, ?, ?, ?) ", (word_id, json.dumps(payload, ensure_ascii=False), "fill_sentence", today))
        conn.commit()        
    
    return payload

@app.get("/fill/batch")
def create_batch():
    with closing(get_conn()) as conn:
        rows = conn.execute("""
            SELECT * FROM exercises JOIN progress ON exercises.word_id = progress.word_id        WHERE exercises.type = 'fill_sentence'
            ORDER BY RANDOM() LIMIT 10
        """).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="Nothing to do\n")

    sentence_ids = [get_sentence(r["word_id"]) for r in rows]

    return sentence_ids