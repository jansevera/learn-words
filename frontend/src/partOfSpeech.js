// JMdict part-of-speech tags -> labels for learners.
// words.part_of_speech holds the tags joined with ", " (e.g. "v5r, vt").
const POS_LABELS = {
    // nouns and pronouns
    'n': 'noun',
    'n-adv': 'adverbial noun',
    'n-t': 'temporal noun',
    'n-pr': 'proper noun',
    'n-pref': 'noun prefix',
    'n-suf': 'noun suffix',
    'pn': 'pronoun',
    'num': 'number',
    'ctr': 'counter',

    // adjectives
    'adj-i': 'i-adjective',
    'adj-ix': 'i-adjective (yoi/ii)',
    'adj-na': 'na-adjective',
    'adj-no': 'no-adjective',
    'adj-pn': 'pre-noun adjective',
    'adj-f': 'pre-noun modifier',
    'adj-t': 'taru-adjective',
    'adj-ku': 'ku-adjective (archaic)',
    'adj-shiku': 'shiku-adjective (archaic)',
    'adj-nari': 'nari-adjective (archaic)',
    'aux-adj': 'auxiliary adjective',

    // verbs
    'v1': 'ichidan verb',
    'v1-s': 'ichidan verb (kureru)',
    'v5aru': 'godan verb (-aru)',
    'v5b': 'godan verb',
    'v5g': 'godan verb',
    'v5k': 'godan verb',
    'v5k-s': 'godan verb (iku/yuku)',
    'v5m': 'godan verb',
    'v5n': 'godan verb',
    'v5r': 'godan verb',
    'v5r-i': 'godan verb (irregular)',
    'v5s': 'godan verb',
    'v5t': 'godan verb',
    'v5u': 'godan verb',
    'v5u-s': 'godan verb (special)',
    'vk': 'kuru verb',
    'vs': 'suru verb',
    'vs-i': 'suru verb',
    'vs-s': 'suru verb (special)',
    'vz': 'zuru verb',
    'vt': 'transitive',
    'vi': 'intransitive',
    'aux-v': 'auxiliary verb',

    // grammar words
    'adv': 'adverb',
    'adv-to': 'adverb (takes to)',
    'prt': 'particle',
    'conj': 'conjunction',
    'cop': 'copula',
    'aux': 'auxiliary',
    'int': 'interjection',
    'exp': 'expression',
    'pref': 'prefix',
    'suf': 'suffix',
    'unc': 'unclassified',
}

/** Turn a ", "-joined tag string into a list of readable labels, without repeats. */
export function posLabels(tags) {
    const labels = (tags ?? '')
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean)
        .map((t) => POS_LABELS[t] ?? t)
    return [...new Set(labels)]
}
