from openai import OpenAI
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pprint import pprint


ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY", "")
)

class PictureHint(BaseModel):
    word: str = Field(description="The Japanese word being explained.")
    imageable: bool = Field(description="True only if the meaning can be shown as a picture: a concrete thing, animal, person, place, food, weather, or a visible action or feeling. False for particles, grammar words and abstract ideas.")
    image_prompt: str = Field(description="One English sentence describing a single simple scene that shows the meaning. Concrete and visual. Never mention writing, letters, signs or labels. Empty if imageable is false.")

SYSTEM_PROMPT = (
    "You make picture hints for Japanese flashcards. "
    "Write 2 to 3 plain sentences: the main subject and the action that shows the meaning, then the setting. No symbols, metaphors or extra objects."
    "Would a learner who sees ONLY this picture guess the meaning?"
    "The learner sees the hint BEFORE the answer, so it must point to the meaning "
    "without giving away any words."
    "no text, letters, or speech bubbles"
    "If no picture fits well, say so."
)

def get_image_prompt(wordSearched: str, reading: str, meaning: str):
    # `parse` turns the Pydantic class into a JSON schema, sends it as
    # `response_format`, and parses the reply back into a PictureHint object.
    start = time.perf_counter()
    prompt = {}
    response = {}
    response = client.chat.completions.parse(
        model=os.getenv("LLM_MODEL", ""),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Word: {wordSearched}, reading '{reading}' with meaning: '{meaning}'. Choose a picture hint for this exact meaning."},
        ],
        response_format=PictureHint,
        max_tokens=8192,

    )
    prompt = response.choices[0].message.parsed

    elapsed = time.perf_counter() - start
    usage = response.usage

    if prompt is None:
        raise RuntimeError("Qwen returned no parsable answer")

    return {"prompt": prompt, "timing": elapsed, "usage": usage}