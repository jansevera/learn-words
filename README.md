# 1000 words

A flashcard app for learning the 1000 most frequent Japanese words. Words are
grouped into 10 milestones of 100 and scheduled with a Leitner box system
(boxes 0–5, reviewed after 0, 1, 3, 7, 14 and 30 days).

- **Backend:** FastAPI + SQLite (`backend/`)
- **Frontend:** Vue 3 + Vite + Bootstrap, installable as a PWA (`frontend/`)
- **Optional local AI:** an LLM (Qwen through an OpenAI-compatible server such as
  Unsloth Studio) writes word explanations and image prompts. An image model
  (FLUX.2-klein) draws picture hints for the cards.

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/card-front.png" width="260" alt="Front of a flashcard showing the word ある"></td>
    <td align="center"><img src="docs/screenshots/card-back.png" width="260" alt="Back of the flashcard with the meaning, part of speech and a picture hint"></td>
    <td align="center"><img src="docs/screenshots/progress.png" width="260" alt="Progress window with the milestone ring, Leitner box chart and all milestones"></td>
  </tr>
  <tr>
    <td align="center">Card front</td>
    <td align="center">Card back with picture hint</td>
    <td align="center">Progress</td>
  </tr>
</table>

## Features

- **Cards:** flashcards that show the word first, then the reading, meanings and
  an image hint when one exists. Answers move the word between Leitner boxes.
- **Explain:** ask the LLM for a beginner explanation of a word: part of speech,
  meaning, 3 example sentences and a memory trick for the kanji. Answers are
  cached in the database and can be regenerated.
- **Progress:** progress for the current milestone and how many words sit in
  each Leitner box.
- **Fill** and **Order:** placeholders in the menu, not built yet.

## Project layout

```
backend/
  main.py                  FastAPI app (API routes, Leitner scheduling)
  make_words.py            builds data/words.csv from the frequency list + JMdict
  load_db.py               loads data/words.csv into data/words.db
  ask_qwen.py              LLM word explanations
  write_image_prompts.py   LLM image prompts for picture hints
  make_images.py           draws hint images from those prompts
  pos_filter.py            which parts of speech get picture hints
frontend/                  Vue app
data/                      source data and the SQLite database (not in git)
.env.example               settings for the LLM server
```

## Setup

You need Python 3 and Node.js (`^22.18.0` or `>=24.12.0`). The commands below
are for PowerShell on Windows.

### 1. Python environment

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
```

### 2. Word data

Download these into `data/`:

| File | Source |
| --- | --- |
| `data/frequency_list_global.csv` | [jiten.moe frequency dictionaries](https://jiten.moe/frequency-dictionaries) |
| `data/jmdict-eng-3.6.2.json` | [jmdict-simplified](https://github.com/scriptin/jmdict-simplified) |

Then build the word list and the database:

```powershell
cd backend
python make_words.py   # writes data/words.csv and data/review.csv
python load_db.py      # loads data/words.csv into data/words.db
```

`data/review.csv` lists words that had several possible JMdict entries or no
entry at all. To fix a wrong pick, add the word to `overrides` in
`make_words.py`. For a word with no entry, add a meaning to `manual`. Then run
both scripts again.

Running `load_db.py` again replaces the `words` table. Your learning progress,
explanations and hint prompts are kept in their own tables.

### 3. LLM settings (optional)

You only need this for explanations and picture hints. Copy `.env.example` to
`.env` in the repo root and fill it in:

```ini
OPENAI_API_KEY=anything        # a local server still needs some value
LLM_BASE_URL=http://localhost:8888/v1
LLM_MODEL=<model name your server serves>
```

The rest of the app works without an LLM. The explain window shows
"Qwen is offline" when it cannot reach the server.

### 4. Frontend

```powershell
cd frontend
npm install
```

## Running

Start the backend and the frontend together with one command:

```powershell
cd frontend; npm run dev:all
```

This uses [concurrently](https://github.com/open-cli-tools/concurrently): the
output of both servers appears in one terminal, labelled `[api]` and `[web]`.
Ctrl+C stops both, and if one server crashes the other stops too. It runs
`fastapi` from `.venv`, so you don't need to activate the venv first.

To run them in two separate terminals instead, from the repo root:

```powershell
# backend, on http://<your-ip>:8000
cd backend; fastapi dev main.py --host 0.0.0.0

# frontend, on http://<your-ip>:5173
cd frontend; npm run dev -- --host
```

(`uv run fastapi dev main.py --host 0.0.0.0` works too.)

`--host` makes both servers reachable from other devices on your network, such
as a phone.

**The backend address is hard-coded** as `http://192.168.1.3:8000` in
`frontend/src/App.vue`, `FlashCard.vue`, `QwenModal.vue` and
`ProgressModal.vue`. The allowed CORS origins in `backend/main.py` list the same
IP. If your machine has a different address, change both.

For a production build of the frontend: `npm run build`, then `npm run preview -- --host`.

## Picture hints

Picture hints are made in two steps, and both need the local AI server.

**1. Image prompts.** With the backend running, open one of these URLs. The
backend streams its progress as it goes:

- `http://localhost:8000/milestones/1/image-prompts`: words of milestone 1
- `http://localhost:8000/image-prompts`: all words

Only words without a prompt yet are processed. Grammar words (particles,
auxiliaries, conjunctions and so on, see `backend/pos_filter.py`) are skipped.

**2. Images.** Run this from `backend/`:

```powershell
python make_images.py --milestone 1      # draw hints for milestone 1
python make_images.py --list-styles      # show the built-in styles
python make_images.py --compare          # compare styles side by side
python make_images.py --help             # all options
```

Images are saved as `frontend/public/hint-images/<word_id>.webp`. Their
background is shifted to match the card colour.

## Fill exercises

Fill-in-the-blank sentences are written by the LLM too. With the backend
running, open `http://localhost:8000/milestones/1/exercises` to create them for
milestone 1. The backend streams its progress as it goes. Only words without a
fill exercise yet are processed. The other words in each sentence are taken from
words with a lower rank where possible: new words are introduced by rank, so you
will have seen those first. This way exercises can be created ahead of time.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/next?exclude=<id>` | next word to study: due words first, then new ones |
| POST | `/answer/` | record an answer: `{"word_id": "...", "correct": true}` |
| GET | `/words/{id}` | one word |
| GET | `/milestones/{n}` | all words of a milestone |
| GET | `/milestones/{n}/progress` | words learned (box ≥ 3) in a milestone |
| GET | `/leitner-boxes` | word count per Leitner box |
| GET | `/explain/{id}` | LLM explanation, cached |
| GET | `/explain/{id}/new` | regenerate the explanation |
| GET | `/hint/{id}/create` | create the image prompt for one word |
| GET | `/milestones/{n}/image-prompts` | create image prompts for a milestone (streamed) |
| GET | `/image-prompts` | create image prompts for all words (streamed) |
| GET | `/fill/sentence/{id}` | fill-in-the-blank exercise for one word, with 3 wrong choices |
| GET | `/fill/sentence/{id}/create` | create the fill exercise for one word |
| GET | `/milestones/{n}/exercises` | create fill exercises for a milestone (streamed) |

FastAPI's interactive docs are at `http://localhost:8000/docs`.

## Credits

- Word frequencies: [jiten.moe](https://jiten.moe/frequency-dictionaries)
- Dictionary: [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) through
  [jmdict-simplified](https://github.com/scriptin/jmdict-simplified)
