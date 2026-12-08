<script setup>
import FlashCard from './components/FlashCard.vue';
import { ref, onMounted } from 'vue'

const word_data = ref()
const serverResponse = ref('')

const loadNext = async (excludeId) => {
  try {
    const url = excludeId
      ? `http://localhost:8000/next?exclude=${encodeURIComponent(excludeId)}`
      : 'http://localhost:8000/next'
    const response = await fetch(url)
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    word_data.value = await response.json()
  } catch (error) {
    console.error(error)
    throw new Error(`HTTP error! status: ${error}`)
  }
}

onMounted(loadNext)

const submitAnswer = async (knewIt) => {
  try {
    const response = await fetch('http://localhost:8000/answer/', {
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
</script>

<template>
  <header>
  </header>

  <FlashCard v-if="word_data" :word="word_data"></FlashCard>
  <button @click="submitAnswer(true)">Knew it</button>
  <button @click="submitAnswer(false)">Again</button>

  <p v-if="serverResponse">{{ serverResponse }}</p>
  <main>
  </main>
</template>

<style scoped>
header {
  line-height: 1.5;
}

.logo {
  display: block;
  margin: 0 auto 2rem;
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
