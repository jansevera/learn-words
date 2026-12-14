import pandas as pd
from sqlite3 import connect
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# NOT NULL is needed: SQLite allows NULL in a TEXT PRIMARY KEY otherwise
CREATE_WORDS = """
CREATE TABLE IF NOT EXISTS words (
    id TEXT PRIMARY KEY NOT NULL,
    rank INTEGER,
    word TEXT,
    reading TEXT,
    kanji TEXT,
    meanings TEXT,
    milestone INTEGER,
    part_of_speech TEXT
)
"""

def load_db():
    conn = connect(ROOT / "data" / "words.db")
    try:
        source_file = Path(ROOT / "data" / 'words.csv')

        if not source_file.exists():
            print("CSV file with word not found.")
            return

        df = pd.read_csv(source_file, dtype={"ID": str})
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

        #print(df.columns)
        print(df.info())
        #print(df.iloc[117])
        conn.execute("DROP TABLE IF EXISTS words")
        conn.execute(CREATE_WORDS)
        df.to_sql("words", conn, if_exists="append", index=False)

        df = pd.read_sql("SELECT milestone, COUNT(*) FROM words GROUP BY milestone", conn)
        #print(df)
    finally:
      conn.close()

if __name__ == "__main__":
    load_db()