"""Which words get image hints, judged by their part of speech.

Grammar words (particles, auxiliaries, copula, conjunctions, interjections and
set expressions) can't be drawn, so they get no image prompt and no image.
Some set expressions are greetings or concrete actions that a picture does
help with; ALWAYS_INCLUDE keeps those, whatever their tags.
"""

# JMdict part-of-speech tags; a word is dropped if any of its tags is listed.
EXCLUDED_POS = ['prt', 'aux', 'aux-v', 'cop', 'conj', 'int', 'exp']

ALWAYS_INCLUDE = [
    'ありがとうございます', 'ごめんなさい', 'すみません', 'いただきます',
    'お願いします', '失礼します', 'よろしくお願いします',
    '女の子', '目の前', '一人で', '持ってくる', '手に入れる',
    '気をつける', 'いなくなる', '話をする', '気に入る',
]


def pos_filter_sql(alias: str = "w") -> tuple[str, list]:
    """Return a bracketed SQL condition and its params that keep only imageable words.

    `alias` is the name the query gives the words table. part_of_speech holds
    the tags joined with ", ", so each tag is matched between ", " and ",".
    """
    excluded = " AND ".join(
        f"(', ' || COALESCE({alias}.part_of_speech, '') || ',') NOT LIKE ?" for _ in EXCLUDED_POS
    )
    included = f"{alias}.word IN ({','.join('?' * len(ALWAYS_INCLUDE))})"
    params = [f"%, {p},%" for p in EXCLUDED_POS] + ALWAYS_INCLUDE
    return f"(({excluded}) OR {included})", params
