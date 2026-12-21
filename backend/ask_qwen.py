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
    reading_romaji: str = Field(description="The sentence in romaji.")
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
    "In `sentence` write only kanji and kana, never romaji; romaji goes only in `reading_romaji`."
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

SYSTEM_PROMPT_S = (
    "You are a helpful Japanese teacher for an English-speaking beginner. "
    "Write one short, natural Japanese sentence that uses the target word. "
    "In `sentence` write only kanji and kana, never romaji; romaji goes only in `reading_romaji`. "
    "`pieces` must split `sentence` into consecutive chunks (one word or word-plus-particle each) "
    "that joined together give back `sentence` exactly, including punctuation such as 。 and 、. "
    "`word_form` is the target word exactly as it appears in `sentence`, conjugated if the sentence conjugates it "
    "(e.g. 見ます for 見る), copied character for character; never empty, never romaji, never English. "
    "`translation` must be in English only."
)

def _sentence_ok(s: SentenceFormat) -> bool:
    return (
        bool(s.word_form)
        and s.word_form in s.sentence
        and "".join(s.pieces) == s.sentence
    )

class SentenceFormat(BaseModel):
    sentence: str = Field(description="Japanese sentence in kanji and kana only. No romaji or Latin letters.")
    reading_hiragana: str = Field(description="The sentence written fully in hiragana.")
    reading_romaji: str = Field(description="The sentence in romaji.")
    word_form: str = Field(description="The target word `word` exactly as it appears in `sentence`, in its conjugated form (e.g. なります, 食べた). Copy it character for character from `sentence`.")
    pieces: list[str] = Field(description="List of pieces that make together the `sentence`. One piece per word or word-plus-particle")
    translation: str = Field(description="English translation of the `sentence`. Written in English only.")


def get_sentence(wordSearched: str, reading: str, listOfKnownWords: list[str]):
    # Empty for the very first word.
    known = f" For the other words, prefer these known words: {', '.join(listOfKnownWords)}." if listOfKnownWords else ""
    for _ in range(MAX_ATTEMPTS):
        response = client.chat.completions.parse(
            model=os.getenv("LLM_MODEL", ""),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_S},
                {"role": "user", "content": f"Write one Japanese sentence for a beginner using the word '{wordSearched}' (reading '{reading}').{known} Add an English translation."},
            ],
            response_format=SentenceFormat,
            max_tokens=8192,
        )
        sentence = response.choices[0].message.parsed
        if sentence is None:
            continue
        # Qwen sometimes gets only `word_form` wrong: a note added ("だ (copula)") or the word before
        # it included (犬だ for だ). Use the word itself when it appears exactly once; more often
        # (e.g. し in おもしろいし) we can't tell which one is meant, so try again.
        form = sentence.word_form
        if form not in sentence.sentence or (form != wordSearched and form.endswith(wordSearched)) or not form:
            if sentence.sentence.count(wordSearched) != 1:
                continue
            sentence.word_form = wordSearched
        if _sentence_ok(sentence):
            return {"sentence": sentence}

    raise RuntimeError("Qwen returned no usable sentence")