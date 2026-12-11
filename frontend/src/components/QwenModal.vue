<script setup>
import IconQuestion from './icons/IconQuestion.vue';
import IconSpin from './icons/IconSpin.vue';
import IconStar from './icons/IconStar.vue';
import { ref, watch, onBeforeUnmount } from 'vue'

const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
const API = 'http://192.168.1.3:8000'
const open = ref(false)
// Close on Escape
function onKey(e) {
    if (e.key === 'Escape') open.value = false
}

watch(open, (isOpen) => {
    if (isOpen) document.addEventListener('keydown', onKey)
    else document.removeEventListener('keydown', onKey)
})
onBeforeUnmount(() => document.removeEventListener('keydown', onKey))

// The parsed WordText from ask_qwen.py: { word, category, short_meaning, example_sentences, memory_trick }
const explanation = ref(null)
const loading = ref(false)
const error = ref('')
const timing = ref(null) // seconds the model took, measured in ask_qwen.py
const tokens = ref(null) // completion tokens, from the model's usage report

// The FastAPI route is /explain/{word_id} (get_explain is only the Python function name);
// /explain/{word_id}/new skips the cached answer.
const fetchExplain = async (url) => {
    loading.value = true
    error.value = ''
    try {
        const response = await fetch(url)
        if (!response.ok) {
            // FastAPI puts the HTTPException message in `detail`, e.g. "Qwen is offline"
            const body = await response.json().catch(() => ({}))
            error.value = body.detail || 'Qwen could not be reached.'
            return
        }
        const data = await response.json()
        explanation.value = data.word
        timing.value = data.timing
        tokens.value = data.usage?.completion_tokens ?? null
    } catch (e) {
        console.error(e)
        error.value = 'Qwen could not be reached.'
    } finally {
        loading.value = false
    }
}

const getExplain = (word_id) => fetchExplain(`${API}/explain/${encodeURIComponent(word_id)}`)
const getNewExplain = (word_id) => fetchExplain(`${API}/explain/${encodeURIComponent(word_id)}/new`)

// Ask the model only when the modal is opened, and only once per word
watch(open, (isOpen) => {
    if (isOpen && !explanation.value && !loading.value) getExplain(props.word.id)
})

// A different card means a different word: drop the old answer
watch(() => props.word.word, () => {
    explanation.value = null
    error.value = ''
    timing.value = null
    tokens.value = null
})

// Which examples show their romanji, by example index: hidden until the reading is clicked
const romanjiOpen = ref({})
const toggleRomanji = (i) => {
    romanjiOpen.value[i] = !romanjiOpen.value[i]
}
// New examples (another word, or Ask Again) start hidden again
watch(explanation, () => {
    romanjiOpen.value = {}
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
</script>
<template>
    <div class="qwen-modal">
        <button class="btn" @click.stop="open = true">
            <IconStar /> Explain with Qwen
        </button>
        <Teleport to="body">
            <Transition name="modal">
                <div v-if="open" class="modal-overlay" @click.self="open = false">
                    <div class="qwen-sheet" role="dialog" aria-modal="true">
                        <h3>Qwen explains {{ props.word.word }}</h3>
                        <div v-if="loading" class="muted thinking">Qwen is thinking…
                            <IconSpin class="spin" />
                        </div>
                        <div v-else-if="error" class="muted">{{ error }}</div>
                        <template v-else-if="explanation">
                            <h4>In short</h4>
                            <div class="short-description">
                                <span v-if="explanation.category" class="muted">{{ explanation.category }} · </span>
                                {{ explanation.short_meaning }}
                            </div>

                            <h4>Examples</h4>
                            <div v-for="(ex, i) in explanation.example_sentences" :key="i" class="example">
                                <div class="kan" lang="ja">
                                    <template v-for="(p, j) in splitHit(ex.sentence, ex.word_form)" :key="j">
                                        <span v-if="p.hit">{{ p.text }}</span><template v-else>{{ p.text }}</template>
                                    </template>
                                </div>
                                <button type="button" class="reading reading-toggle" lang="ja"
                                    :aria-expanded="!!romanjiOpen[i]" @click.stop="toggleRomanji(i)">
                                    <template v-for="(r, k) in splitHit(ex.reading_hiragana, ex.word_form_hiragana)"
                                        :key="k">
                                        <span v-if="r.hit">{{ r.text }}</span><template v-else>{{ r.text }}</template>
                                    </template>
                                    <IconQuestion />
                                </button>
                                <div v-show="romanjiOpen[i]" class="reading">{{ ex.reading_romanji }}</div>
                                <div class="translation">{{ ex.meaning }}</div>
                            </div>

                            <h4>Memory trick</h4>
                            <div>{{ explanation.memory_trick }}</div>
                        </template>

                        <div class="muted model">
                            Local model · home network only
                            <template v-if="timing != null && !loading">
                                · {{ timing.toFixed(1) }} s
                                <template v-if="tokens"> · {{ tokens }} tokens</template>
                            </template>
                        </div>

                        <div class="answers">
                            <button @click="getNewExplain(props.word.id)" :disabled="loading"
                                class="btn again btn-again">
                                Ask Again
                            </button>
                            <button @click="open = false" class="btn btn-primary">
                                Back to card
                            </button>
                        </div>
                    </div>
                </div>
            </Transition>
        </Teleport>
    </div>
</template>
<style lang="scss" scoped>
.modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: flex-end;
    justify-content: center;
    z-index: 1000;
}

.qwen-sheet {
    background: var(--surface);
    border-radius: 12px;
    padding: 1.5rem;
    width: min(90vw, 520px);
    max-height: 68vh;
    overflow-y: auto;
}

.modal-enter-active,
.modal-leave-active {
    transition: opacity 0.2s;
}

.modal-enter-from,
.modal-leave-to {
    opacity: 0;
}

.qwen-modal>button {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 8px;
    justify-content: center;
}

.thinking {
    display: flex;
    align-items: center;
    gap: 8px;
}

.spin {
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to {
        transform: rotate(360deg);
    }
}

@media (prefers-reduced-motion: reduce) {
    .spin {
        animation-duration: 3s;
    }
}

h4 {
    text-transform: uppercase;
    font-size: 1rem;
    color: var(--muted);
    margin-top: 1.5em;
}

.example {
    background-color: var(--bg);
    padding: 10px;
    border-radius: 10px;
    margin-bottom: 18px;

    .kan {
        font-size: 1.4em;

        span {
            color: var(--mint);
            font-weight: 500;
        }
    }

    .reading {
        font-size: 1.1em;
        color: var(--muted);

        span {
            color: var(--mint);
            font-weight: 500;
        }
    }

    // The hiragana line is a button that shows the romanji below it
    .reading-toggle {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 0;
        border: none;
        background: none;
        font: inherit;
        font-size: 1.1em;
        text-align: left;
        cursor: pointer;
    }
}

.answers {
    flex-direction: row;
    display: flex;
    gap: 12px;
    margin-top: 18px;

    button {
        flex: 1;
    }
}

.model {
    padding-top: 18px;
}
</style>