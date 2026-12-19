<script setup>
import { ref, watch } from 'vue'
import IconQuestion from './icons/IconQuestion.vue'

const API = 'http://192.168.1.3:8000'
const choices = ref()
const error = ref()
const exercise = ref()
const answered = ref(false)
const correctAnswer = ref(false)
const yourAnswer = ref()

const shuffle = (arr) => {
    for (let i = arr.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1))
            ;[arr[i], arr[j]] = [arr[j], arr[i]]
    }
    return arr
}

// The FastAPI route is /explain/{word_id}
// /explain/{word_id}/new skips the cached answer.
const fetchSentence = async (word_id) => {
    error.value = ''
    try {
        const response = await fetch(`${API}/fill/sentence/${encodeURIComponent(word_id)}`)
        if (!response.ok) {
            // FastAPI puts the HTTPException message in `detail`, e.g. "Qwen is offline"
            const body = await response.json().catch(() => ({}))
            error.value = body.detail || 'Qwen could not be reached.'
            return
        }
        //const data = await response.json()
        exercise.value = await response.json()
        choices.value = shuffle([...exercise.value.choices, { word: exercise.value.word_form },])
    } catch (e) {
        console.error(e)
        error.value = e
    } finally {
        //loading.value = false
    }
}

// Which examples show their romaji, by example index: hidden until the reading is clicked
const romajiOpen = ref({})
const toggleRomaji = (i) => {
    romajiOpen.value[i] = !romajiOpen.value[i]
}
// New examples (another word, or Ask Again) start hidden again
watch(exercise, () => {
    romajiOpen.value = {}
})

const splitHit = (text, target) => {
    const i = target ? text.indexOf(target) : -1
    if (i < 0) return [{ text, hit: false }]
    return [
        { text: text.slice(0, i), hit: false },
        { text: target, hit: true },
        { text: text.slice(i + target.length), hit: false },
    ]
}

const checkAnswer = (choice) => {
    answered.value = true
    yourAnswer.value = choice
    if (choice.word === exercise.value.word_form) {
        correctAnswer.value = true
    }
}

fetchSentence(2086960)

</script>
<template>


    <p v-if="error">{{ error }}</p>
    <div v-else-if="exercise">
        {{ exercise }}
        <br><br>

        <div class="card">
            <div class="card-body">
                <h4>Fill the missing word</h4>
                <div class="sentence">
                    <template v-for="(r, k) in splitHit(exercise.sentence, exercise.word_form)" :key="k">
                        <span v-if="r.hit" class="blank-space" :class="{ answered }">
                            <template v-if="answered">
                                {{ r.text }}
                            </template>
                            <template v-else>
                                &nbsp;
                            </template>
                        </span>
                        <template v-else>
                            {{ r.text }}
                        </template>
                    </template>
                </div>
                <div v-if="exercise.sentence != exercise.reading_hiragana" class="hiragana muted">
                    <template v-for="(p, j) in splitHit(exercise.reading_hiragana, exercise.word_form)" :key="j">
                        <span v-if="p.hit" class="blank-space" :class="{ answered }">
                            <template v-if="answered">
                                {{ p.text }}
                            </template>
                            <template v-else>
                                &nbsp;
                            </template>
                        </span>
                        <template v-else>
                            {{ p.text }}
                        </template>
                    </template>
                </div>
                <button type=" button" class="btn btn-romaji reading-toggle" lang="ja" :aria-expanded="!!romajiOpen[0]"
                    @click.stop="toggleRomaji(0)">Show rōmaji
                    <IconQuestion />
                </button>
                <div v-show="romajiOpen[0]" class="reading">{{ exercise.reading_romaji }}</div>

                <div class="card-footer">
                    <div class="translation" lang="en">{{ exercise.translation }}</div>
                </div>
            </div>
        </div>
        <div class="choose-answer">
            <template v-for="(c, i) in choices" :key="i">
                <button type="button" lang="ja" class="btn btn-answer"
                    :class="{ picked: yourAnswer === c, correct: yourAnswer === c && correctAnswer, wrong: yourAnswer === c && !correctAnswer }"
                    @click="checkAnswer(c)" :disabled="answered">
                    {{ c.word }}
                </button>
            </template>
        </div>
        <div class="card">
            <div class="card-body">
                <div v-if="correctAnswer && answered">that's correct</div>
                <div v-else-if="answered">Not correct!<br>
                    You picked <strong class="again">{{ yourAnswer.word }}</strong> ({{
                        yourAnswer.meanings?.split(';')[0].trim()
                    }}). The
                    correct answer is <strong class="mint">{{
                        exercise.word_form }}</strong> ({{ exercise.word_meaning }})
                </div>
            </div>
        </div>
    </div>
</template>
<style scoped>
h4 {
    text-transform: uppercase;
    color: var(--muted);
    font-size: 1em;
}

.sentence {
    margin: 6px 0 0;
    font-size: 28px;
    line-height: 1.5;
    font-weight: 600;

    .blank-space {
        border-bottom: 4px dashed var(--mint);
        line-height: 1.1em;
        min-width: 90px;
        text-align: center;
        display: inline-block;
        color: var(--mint);
    }
}

.hiragana {
    font-size: 15px;
    margin: 10px 0 18px;

    .blank-space {
        border-bottom: 2px dashed var(--muted);
        line-height: 1.1em;
        min-width: 60px;
        text-align: center;
        display: inline-block;
    }
}

.card-footer {
    border-top: 1px solid var(--border);
    padding: 10px 0 0;
    text-align: left;
    color: var(--text2);

    .translation {
        font-size: 17px;
    }
}

.choose-answer {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
    margin-top: 18px;
}

.btn-romaji {
    align-self: flex-start;
    min-height: 32px;
    background: #222A33;
    border: 0;
    border-radius: 999px;
    color: #C9D2DB;
    font: 500 12px Inter, sans-serif;
    padding: 0 12px;
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 18px;
}

.btn-answer {
    min-height: 64px;
    border-radius: 16px;
    font-family: 'Noto Sans JP', sans-serif;
    font-size: 26px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text);

    /* Keep the picked button fully visible even though answered buttons are disabled */
    &.picked {
        opacity: 1;
        border-width: 2px;
    }

    &.correct {
        border-color: var(--mint);
        background-color: var(--mint);
        color: var(--text-on-mint);
    }

    &.wrong {
        border-color: var(--again);
        color: var(--again);
        border-width: 2px;
    }
}
</style>