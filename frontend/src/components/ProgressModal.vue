<script setup>
import IconQuestion from './icons/IconQuestion.vue';
import { ref, watch, computed, onBeforeUnmount } from 'vue'
import IconChart from './icons/IconChart.vue';

const props = defineProps({
    progress: {
        type: Object,
        required: true,
    },
    word_data: {
        type: Object,
        required: true,
    },
})
const API = 'http://192.168.1.3:8000'
const open = ref(false)
const milestones = ref({})
const current_progress = ref(props.progress)
const learned = current_progress.value.learned
const leitner_boxes = ref()

// Close on Escape
function onKey(e) {
    if (e.key === 'Escape') open.value = false
}

// The parsed WordText from ask_qwen.py: { word, category, short_meaning, example_sentences, memory_trick }
const explanation = ref(null)
const loading = ref(false)
const error = ref('')
const boxWaitingTime = [0, 1, 3, 7, 14, 30]

const loadProgress = async (milestone) => {
    error.value = ''
    try {
        const response = await fetch(`${API}/milestones/${milestone}/progress`)
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
        milestones.value[milestone] = await response.json()
    } catch (e) {
        console.error(e)
    }
}

const loadLeitner = async () => {
    error.value = ''
    try {
        const response = await fetch(`${API}/leitner-boxes`)
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
        leitner_boxes.value = await response.json()
    } catch (e) {
        console.error(e)
    }
}

watch(open, (isOpen) => {
    if (isOpen) {
        document.addEventListener('keydown', onKey)
        for (let m = 1; m <= 10; m++) loadProgress(m)
        loadLeitner()
    }
    else document.removeEventListener('keydown', onKey)
})
onBeforeUnmount(() => document.removeEventListener('keydown', onKey))

function percentLearned(learned, total) {
    if (!current_progress.value) return '0%'
    const ratio = learned / total
    return Math.min(Math.max(ratio, 0), 1) * 100 + '%'
}

function milestoneStyle(m) {
    if (!m) return {}
    const pct = percentLearned(m.learned, m.total)
    return {
        background: `linear-gradient(0deg, var(--mint) ${pct}, var(--bg) ${pct})`,
    }
}

function pieStyle(m) {
    const pct = percentLearned(m, 100)
    return {
        background: `conic-gradient(var(--mint) 0% ${pct}, var(--surface) ${pct} 100%)`,
    }


}

// Word count per box 0..5. The API omits empty boxes, so map by box number, not index.
const boxCounts = computed(() => {
    const counts = Array(6).fill(0)
    const data = leitner_boxes.value
    if (!data) return counts
    data.box.forEach((b, i) => {
        if (b >= 0 && b < counts.length) counts[b] = data.learned[i]
    })
    return counts
})
const maxBoxCount = computed(() => Math.max(...boxCounts.value))

function leitnerStyle(count) {
    if (!count) return {}
    const pct = percentLearned(count, maxBoxCount.value)
    return {
        height: `${pct}`,
    }
}

function wordsToGo(learned, total) {
    if (!current_progress.value) return 'N/A'
    const words = total - learned
    return words
}


</script>
<template>
    <div class="progress-modal">
        <button class="btn" @click.stop="open = true">
            <div v-if="word_data" :title="'Milestone ' + word_data.milestone" class="milestone">Milestone {{
                word_data.milestone }}
                <span class="mint">
                    <IconChart />
                </span>
            </div>
        </button>
        <Teleport to="body">
            <Transition name="modal">
                <div v-if="open" class="modal-overlay" @click.self="open = false">
                    <div class="progress-sheet" role="dialog" aria-modal="true">
                        <h1>Your Progress</h1>
                        <div class="card">
                            <div class="card-body">
                                <div class="d-flex">
                                    <div class="pie me-2" :style="pieStyle(current_progress['learned'])">
                                        <div class="inner-circle">
                                            <div>
                                                <h4>{{ current_progress["learned"] }}</h4>
                                                of {{ current_progress["total"] }}
                                            </div>
                                        </div>
                                    </div>
                                    <div class="ms-2">
                                        <h3>
                                            Milestone {{ current_progress["milestone"] }}
                                        </h3>
                                        <div class="word-to-go"><strong>{{ wordsToGo(current_progress["learned"],
                                            current_progress["total"]) }} words to go</strong></div>
                                        <p>A word counts as learned at box 3 or higher.</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <h3>Leitner boxes in this milestone</h3>
                        <div class="leitner-boxes">
                            <div v-for="box in 6" :key="box" class="lt-box">
                                <div class="lt-bar">
                                    <div class="lt-graph" :style="leitnerStyle(boxCounts[box - 1])">{{ boxCounts[box -
                                        1] }}
                                    </div>
                                </div>
                                <div class="lt-text">
                                    {{ box - 1 }}
                                    <br>
                                    <template v-if="boxWaitingTime[box - 1] > 1">
                                        {{ boxWaitingTime[box - 1] }} days
                                    </template>
                                    <template v-else-if="boxWaitingTime[box - 1] == 1">
                                        {{ boxWaitingTime[box - 1] }} day
                                    </template>
                                    <template v-else>
                                        today
                                    </template>
                                </div>
                            </div>
                        </div>

                        <h3>All milestones · {{ learned }} / 1000</h3>
                        <div class="all-milestones">
                            <div v-for="milestone in 10" :key="milestone" class="milestone"
                                :style="milestoneStyle(milestones[milestone])">
                                <div
                                    v-if="milestones[milestone] && milestones[milestone].learned === milestones[milestone].total">
                                    <div class="ml-head">
                                        {{ milestone }}
                                    </div>
                                    <div>
                                        done
                                    </div>
                                </div>
                                <div v-else>
                                    <div class="ml-head">
                                        {{ milestone }}
                                    </div>
                                    <div v-if="milestones[milestone]">
                                        <template v-if="milestones[milestone].learned != 0">
                                            <div>
                                                {{ percentLearned(milestones[milestone].learned,
                                                    milestones[milestone].total) }}
                                            </div>
                                        </template>

                                    </div>
                                </div>
                            </div>
                        </div>


                    </div>
                </div>
            </Transition>
        </Teleport>
    </div>
</template>
<style lang="scss" scoped>
.pie {
    background: conic-gradient(var(--mint) 0% 60%, var(--surface) 60% 100%);
    border-radius: 50%;
    width: 30%;
    aspect-ratio: 1/1;
    padding: 12px;
    text-align: center;
    display: flex;
    justify-content: center;

    .inner-circle {
        background: var(--bg);
        border-radius: 50%;
        aspect-ratio: 1/1;
        display: flex;
        align-content: center;
        align-items: center;
        justify-content: center;
        flex-wrap: nowrap;

        h4 {
            font-size: 26px;
            margin: 0;
            color: var(--text);
        }

        div {
            color: var(--muted);
        }
    }
}

.leitner-boxes {
    display: flex;
    flex-direction: row;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 5px;
    margin: 18px 0;

    .lt-box {
        width: calc(100% / 6 - 5px);
        display: flex;
        flex-direction: column;
        height: 170px;
        align-items: center;
        justify-content: flex-end;
        flex-wrap: nowrap;
        border-radius: 14px;
        text-align: center;

        // Takes the space left above .lt-text, so the bar's % height is relative to it
        .lt-bar {
            flex: 1;
            min-height: 0;
            width: 100%;
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
        }

        .lt-graph {
            flex-shrink: 0;
            background-color: aquamarine;
            width: 100%;
            height: 0;
            border-radius: 6px 6px 2px 2px;
            color: var(--text-on-mint);
        }

        &:nth-of-type(1) .lt-graph {
            background-color: var(--again);
        }

        &:nth-of-type(2) .lt-graph,
        &:nth-of-type(3) .lt-graph {
            background-color: #6B7682;
        }

        .lt-text {
            width: 100%;
            height: auto;
            color: var(--muted);
            font-size: 0.9em;
            line-height: 1.1;
            padding-top: 8px;
        }

        .lt-words {
            flex: 1;
        }
    }
}


.all-milestones {
    display: flex;
    flex-direction: row;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 5px;

    .milestone {
        background-color: var(--bg);
        width: calc(100% / 5 - 5px);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-wrap: wrap;
        aspect-ratio: 1/1;
        border-radius: 14px;
        text-align: center;

        div {
            width: 100%;
        }

        .ml-head {
            font-size: 22px;
            font-weight: 600;
            color: var(--muted);
            line-height: 1.1em;
        }
    }
}

.modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: flex-end;
    justify-content: center;
    z-index: 1000;
}

.progress-sheet {
    background: var(--surface);
    border-radius: 12px;
    padding: 1.5rem;
    width: min(90vw, 520px);
    max-height: 85vh;
    overflow-y: auto;

    h3 {
        text-transform: uppercase;
        font-size: 1em;
        color: var(--muted);
    }

    .word-to-go {
        font-size: 1.7em;


    }

    .card-body {
        background-color: var(--bg);
        border: 1px solid var(--border);
        border-radius: 24px;
        font-size: 1rem;
        margin-bottom: 18px;

        p {
            margin-bottom: 0;
        }
    }
}

.modal-enter-active,
.modal-leave-active {
    transition: opacity 0.2s;
}

.modal-enter-from,
.modal-leave-to {
    opacity: 0;
}

.progress-modal>button {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 30px !important;
    height: 30px;

    svg {
        width: 15px;
        height: 15px;
    }
}

h4 {
    text-transform: uppercase;
    font-size: 1rem;
    color: var(--muted);
    margin-top: 1.5em;
}

h1 {
    margin-bottom: 18px;
}

.model {
    padding-top: 18px;
}
</style>