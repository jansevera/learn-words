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

class Example(BaseModel):
    sentence: str = Field(description="Japanese sentence in kanji and kana only. No romaji or Latin letters.")
    reading_hiragana: str = Field(description="The sentence written fully in hiragana.")
    reading_romanji: str = Field(description="The sentence in romaji.")
    word_form: str = Field(description="The target word `word` exactly as it appears in `sentence`, in its conjugated form (e.g. なります, 食べた). Copy it character for character from `sentence`.")
    word_form_hiragana: str = Field(description="The same word exactly as it appears in `reading_hiragana`.")
    meaning: str = Field(description="English translation of the `sentence`. Written in English only.")

class WordText(BaseModel):
    word: str = Field(description="The Japanese word being explained.")
    category: str = Field(description="Part of speech in English, e.g. noun, verb, i-adjective. Written in English only.")
    short_meaning: str = Field(description="One or two sentences in English explaining the meaning and usage. Written in English only; Japanese characters only when quoting the word itself.")
    example_sentences: list[Example] = Field(min_length=3, max_length=3)
    memory_trick: str = Field(description="A mnemonic in English for remembering the kanji. Written in English only; Japanese characters only when quoting the kanji or its parts.")

SYSTEM_PROMPT = (
    "You are a helpful Japanese teacher for an English-speaking beginner. "
    "Write all explanations in English: `category`, `short_meaning`, `memory_trick` and every `meaning` "
    "must be English sentences, never Japanese sentences. You may quote the Japanese word or kanji inside them. "
    "Japanese script appears only in `word`, `sentence`, `reading_hiragana`, `word_form` and `word_form_hiragana`. "
    "In `sentence` write only kanji and kana, never romaji; romaji goes only in `reading_romanji`."
)

# Hiragana, katakana and CJK ideographs.
_JAPANESE = re.compile(r"[぀-ヿ㐀-䶿一-鿿]")
_LATIN = re.compile(r"[A-Za-z]")
MAX_ATTEMPTS = 3


def _mostly_japanese(text: str) -> bool:
    # Quoting the word or kanji is fine; the text is wrong when Japanese outweighs English.
    return len(_JAPANESE.findall(text)) > len(_LATIN.findall(text))


def _english_fields_ok(word: WordText) -> bool:
    texts = [word.category, word.short_meaning, word.memory_trick]
    texts += [ex.meaning for ex in word.example_sentences]
    return not any(_mostly_japanese(t) for t in texts)


def explain(wordSearched: str, reading: str, meaning: str):
    # `parse` turns the Pydantic class into a JSON schema, sends it as
    # `response_format`, and parses the reply back into a WordText object.
    start = time.perf_counter()
    word = {}
    response = {}
    for _ in range(MAX_ATTEMPTS):
        response = client.chat.completions.parse(
            model=os.getenv("LLM_MODEL", ""),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Explain the Japanese word {wordSearched}, reading '{reading}' with meaning '{meaning}' for a beginner, in English: part of speech, short meaning, 3 example sentences with English translations, and a memory trick in English to learn its kanji."},
            ],
            response_format=WordText,
            max_tokens=8192,
        )
        word = response.choices[0].message.parsed
        if word is not None and _english_fields_ok(word):
            break
    elapsed = time.perf_counter() - start
    usage = response.usage

    if word is None:
        raise RuntimeError("Qwen returned no parsable answer")
    for ex in word.example_sentences:
        if ex.word_form not in ex.sentence:
            ex.word_form = ""
        if ex.word_form_hiragana not in ex.reading_hiragana:
            ex.word_form_hiragana = ""


    return {"word": word, "timing": elapsed, "usage": usage}