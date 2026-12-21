<script setup>
import { ref, watch } from 'vue'
import IconQuestion from './icons/IconQuestion.vue'
import IconCheck from './icons/IconCheck.vue'
import IconX from './icons/IconX.vue'
import IconXCircle from './icons/IconXCircle.vue'
import IconCheckCircle from './icons/IconCheckCircle.vue'

const API = 'http://192.168.1.3:8000'
const choices = ref()
const error = ref()
const exercise = ref()
const answered = ref(false)
const correctAnswer = ref(false)
const yourAnswer = ref()
const batch = ref()
const counter = ref(0)

const shuffle = (arr) => {
    for (let i = arr.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1))
            ;[arr[i], arr[j]] = [arr[j], arr[i]]
    }
    return arr
}

const showExercise = () => {
    exercise.value = batch.value[counter.value]
    choices.value = shuffle([...exercise.value.choices, { word: exercise.value.word_form }])
    answered.value = false
    correctAnswer.value = false
    yourAnswer.value = undefined
}

const fetchBatch = async () => {
    error.value = ''
    try {
        const response = await fetch(`${API}/fill/batch`)
        if (!response.ok) {
            const body = await response.json().catch(() => ({}))
            error.value = body.detail || 'Could not load exercises.'
            return
        }
        batch.value = await response.json()
        counter.value = 0
        showExercise()
    } catch (e) {
        console.error(e)
        error.value = 'Could not reach the server.'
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

// fetchSentence(2086960)
fetchBatch()

const nextSentence = () => {
    if (counter.value + 1 < batch.value.length) {
        counter.value++
        showExercise()
    } else {
        fetchBatch()   // batch finished, load a new one
    }
}

</script>
<template>
    <div v-if="error">{{ error }}</div>

    <div class="card exercise" v-if="exercise">
        <div class="card-header">
            <h2>Fill the missing word</h2>
            <div v-if="batch">{{ counter + 1 }} / {{ batch.length }}</div>

        </div>
        <div class="card-body">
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
                :class="{ picked: yourAnswer === c, correct: yourAnswer === c && correctAnswer, wrong: yourAnswer === c && !correctAnswer, thiscorrect: c.word === exercise.word_form && answered }"
                @click="checkAnswer(c)" :disabled="answered">
                {{ c.word }}
                <template v-if="answered">
                    <template :class="{ show: yourAnswer === c && !correctAnswer }">
                        <IconX />
                    </template>
                    <template :class="{ show: c.word === exercise.word_form && answered }">
                        <IconCheck />
                    </template>
                </template>
            </button>
        </template>
    </div>
    <div v-if="!answered">
        <button type="button" class="btn">Skip this exercise for now?</button>
    </div>
    <template v-else-if="correctAnswer && answered">
        <div class="card correct">
            <div class="card-body">
                <h3>
                    <IconCheckCircle /> That's correct!
                </h3>
                <button type="button" class="btn btn-primary" @click="nextSentence()">Next sentence</button>
            </div>
        </div>
    </template>
    <template v-else-if="answered">
        <div class="card wrong">
            <div class="card-body">
                <h3>
                    <IconXCircle /> Not correct!
                </h3>
                <p>You picked <strong class="again">{{ yourAnswer.word }}</strong> ({{
                    yourAnswer.meanings?.split(';')[0].trim()
                    }}). The
                    correct answer is <strong class="mint">{{
                        exercise.word_form }}</strong> ({{ exercise.word_meaning }}).</p>
                <button type="button" class="btn btn-primary" @click="nextSentence">Next sentence</button>
            </div>
        </div>
    </template>

</template>
<style scoped>
.card-header {
    padding: 18px;
}

.card-body {
    flex: 0;
}

.exercise {
    justify-content: flex-start;
}

h2 {
    text-transform: uppercase;
    color: var(--muted);
    font-size: 1em;
}

h3 {
    margin-bottom: 18px;

    svg {
        width: 32px;
        height: 32px;
    }
}

.correct {
    border-color: var(--mint);
    flex: 0;

    h3 svg {
        color: var(--mint);
    }
}

.wrong {
    border-color: var(--again);
    flex: 0;

    h3 svg {
        color: var(--again);
    }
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
    margin: 18px 0;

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
        color: var(--text-on-mint) !important;
    }

    &.wrong {
        border-color: var(--again);
        color: var(--again);
        border-width: 2px;

        svg {
            width: 18px;
            height: 18px;
        }
    }

    .show {
        display: block;
        align-self: center;
    }

    svg {
        width: 25px;
        height: 25px;
    }

    &.thiscorrect {
        border-color: var(--mint);
        color: var(--mint);
        border-width: 2px;
        opacity: 1;
    }
}
</style>