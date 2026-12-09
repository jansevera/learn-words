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

const milestoneWords = computed(() => {
  const milestone = word_data.value.milestone
  const resultBottom = milestone * 100 - 99
  const resultTop = milestone * 100
  const result = resultBottom + '-' + resultTop
  return result
})
</script>

<template>
  <div class="app-container">
    <header>
      <div><img src="/icons/icon.svg" width="30" height="30" alt="1000 words icon">
        <span class="headline">1000 words</span>
      </div>
      <div v-if="word_data" :title="'Milestone ' + word_data.milestone" class="milestone">Milestone {{
        word_data.milestone
        }}</div>

      <div class="milestone-data">
        <div class="bar-track">
          <div class="bar" :style="{ width: barWidth }">&nbsp;</div>
        </div>
        <div v-if="progress && word_data" class="words-learned">
          <p>{{ progress.learned }} of {{ progress.total }} words learned in milestone {{ word_data.milestone }}</p>
          <p>words {{ milestoneWords }}</p>
        </div>
      </div>
    </header>

    <FlashCard v-if="word_data" :word="word_data"></FlashCard>
    <div class="answers">
      <button @click="submitAnswer(true)" class="btn btn-primary">Knew it</button>
      <button @click="submitAnswer(false)" class="btn again btn-again">Again</button>
    </div>


    <p v-if="serverResponse">{{ serverResponse }}</p>
  </div>
</template>

<style lang="scss" scoped>
@media (min-width: 1024px) {
  .logo {
    margin: 0 2rem 0 0;
  }
}
</style>
