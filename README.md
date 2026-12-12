# steps I did
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install "fastapi[standard]"
```

pip freeze | Out-File -Encoding utf8 backend/requirements.txt
pip install -r backend/requirements.txt

cd backend
uv run fastapi dev



npm create vue@latest frontend 
cd frontend
npm install
npm run dev
npm install bootstrap
npm install -D vite-plugin-pwa
pip install openai


cd backend; uv run fastapi dev main.py --host 0.0.0.0
cd frontend; npm run dev -- --host 

# Credits:
https://jiten.moe/frequency-dictionaries
https://github.com/scriptin/jmdict-simplified


INSERT_VALUE = """
INSERT OR IGNORE INTO progress (word_id, box, due, last_answered)
    VALUES (?, ?, ?, ?)
"""
with closing(write_conn()) as conn:
    with conn:
        #conn.execute(INSERT_VALUE, ('1469800', 1, '2027-01-01', '1990-01-01'))
        #conn.execute(INSERT_VALUE, ('2028920', 1, '2027-01-01', '1990-01-01'))
        #conn.execute(INSERT_VALUE, ('2028990', 1, '2027-01-01', '1990-01-01'))
        #conn.execute("DELETE FROM progress WHERE word_id = '1469800';")
        #conn.execute("DELETE FROM progress WHERE word_id = '2028920';")
        #conn.execute("DELETE FROM progress WHERE word_id = '2028990';")
