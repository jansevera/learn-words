<script setup>
import FlashCard from './components/FlashCard.vue';
import { ref, computed, onMounted } from 'vue'

const word_data = ref()
const progress = ref()
const serverResponse = ref('')
const API = 'http://192.168.1.3:8000'

const loadNext = async (excludeId) => {
  try {
    const url = excludeId
      ? `${API}/next?exclude=${encodeURIComponent(excludeId)}`
      : `${API}/next`
    const response = await fetch(url)
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    word_data.value = await response.json()
    loadProgress(word_data.value.milestone)
  } catch (error) {
    console.error(error)
    throw new Error(`HTTP error! status: ${error}`)
  }
}

onMounted(loadNext)

const submitAnswer = async (knewIt) => {
  try {
    const response = await fetch(`${API}/answer/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        word_id: word_data.value.id,
        correct: knewIt,
      }),
    })
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    await loadNext(word_data.value.id)
  } catch (error) {
    console.error('Error sending data:', error)
    serverResponse.value = 'Error submitting data'
  }
}

const loadProgress = async (milestone) => {
  try {
    const response = await fetch(`${API}/milestones/${milestone}/progress`)
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    progress.value = await response.json()
  } catch (error) {
    console.error(error)
  }
}

const barWidth = computed(() => {
  if (!progress.value) return '0%'
  const ratio = progress.value.learned / progress.value.total
  return Math.min(Math.max(ratio, 0), 1) * 100 + '%'
})
</script>

<template>
  <header>
  </header>

  <FlashCard v-if="word_data" :word="word_data"></FlashCard>
  <button @click="submitAnswer(true)">Knew it</button>
  <button @click="submitAnswer(false)">Again</button>

  <div class="bar-track">
    <div class="bar" :style="{ width: barWidth }">&nbsp;</div>
  </div>
  <p v-if="progress && word_data">
    {{ progress.learned }} of {{ progress.total }} words learned in milestone {{ word_data.milestone }}
  </p>

  <p v-if="serverResponse">{{ serverResponse }}</p>
  <main>
  </main>
</template>

<style scoped>
.bar-track {
  background-color: #222A33;
  height: 6px;
  width: 100%;
  border-radius: 3px;
}

.bar {
  background-color: #3DF5C8;
  border-radius: 3px;
  height: 6px;
}

@media (min-width: 1024px) {
  header {
    display: flex;
    place-items: center;
    padding-right: calc(var(--section-gap) / 2);
  }

  .logo {
    margin: 0 2rem 0 0;
  }

  header .wrapper {
    display: flex;
    place-items: flex-start;
    flex-wrap: wrap;
  }
}
</style>
