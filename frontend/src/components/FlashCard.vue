<script setup>
import CardFront from './CardFront.vue';
import CardBack from './CardBack.vue';
import HintBody from './HintBody.vue';
import QwenModal from './QwenModal.vue';
import { ref, watch, computed } from 'vue'
const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
// props are read-only: tell the parent to load the next word instead
const emit = defineEmits(['answered'])
const serverResponse = ref('')
const API = 'http://192.168.1.3:8000'
const revealed = ref(false)
const boxWaitingTime = [0, 1, 3, 7, 14, 30]

// show the front again whenever a new word comes in
watch(() => props.word, () => { revealed.value = false })

const submitAnswer = async (knewIt) => {
    try {
        const response = await fetch(`${API}/answer/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                word_id: props.word.id,
                correct: knewIt,
            }),
        })
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
        serverResponse.value = ''
        emit('answered', props.word.id)
    } catch (error) {
        console.error('Error sending data:', error)
        serverResponse.value = 'Error submitting data'
    }
}

const nextTime = computed(() => {
    // new words have no progress row yet -> treat as box 0 (same as the backend)
    const box = props.word?.box ?? 0
    // "Knew it" moves the word up one box, so show that box's waiting time
    const nextBox = Math.min(box + 1, boxWaitingTime.length - 1)
    const days = boxWaitingTime[nextBox]
    return days === 1 ? '1 day' : `${days} days`
})
</script>
<template>
    <div class="card" @click="revealed = !revealed">
        <Transition name="flip" mode="out-in">
            <CardBack v-if="revealed" :word="word" />
            <CardFront v-else :word="word" @reveal="revealed = true" />
        </Transition>
    </div>
    <div class="card hint">
        <div class="card-body">
            <Transition name="" mode="out-in">
                <QwenModal v-if="revealed" />
                <HintBody v-else />
            </Transition>
        </div>
    </div>
    <div class="answers" @click="revealed = !revealed">
        <Transition name="flip" mode="out-in">
            <div v-if="revealed">
                <button @click.stop="submitAnswer(true)" class="btn btn-primary">
                    Knew it<br><span>next time in {{ nextTime }}
                    </span></button>
                <button @click.stop="submitAnswer(false)" class="btn again btn-again">
                    Again <br>
                    <span class="muted">back to box&nbsp;0</span>
                </button>
            </div>
            <div v-else>
                <button class="btn btn-primary show-meaning">
                    Show meaning
                </button>
            </div>

        </Transition>
    </div>
    <p v-if="serverResponse">{{ serverResponse }}</p>
</template>

<style scoped></style>