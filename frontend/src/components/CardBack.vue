<script setup>
import { computed, ref } from 'vue'
import { posLabels } from '../partOfSpeech'

const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})

const hasImage = ref(true)

const meanings = computed(() =>
    (props.word.meanings ?? '')
        .split(';')
        .map((m) => m.trim())
        .filter(Boolean)
)

const partOfSpeech = computed(() => posLabels(props.word.part_of_speech).join(', '))
</script>
<template>
    <div class="back">
        <div class="card-header">
            <div :title="'Word ID: ' + word.id" class="wordid">#{{ word.rank }}</div>
            <div>Tap to flip back</div>
        </div>
        <div class="card-body ">
            <h1 lang="ja" class="word text-center">
                {{ word["word"] }}
            </h1>
            <h2 v-if="word.word != word.reading" lang="ja" class="reading">{{ word.reading }}</h2>

            <h3>means</h3>
            <div class="meaning">
                <div v-if="meanings.length" class="meaning-main">{{ meanings[0] }}</div>
                <div v-if="meanings.length > 1" class="meaning-rest">{{ meanings.slice(1).join('; ') }}</div>
            </div>
            <div class="bublles">
                <div class="rank muted">rank {{ word.rank }}</div>
                <div v-if="partOfSpeech" class="rank muted">{{ partOfSpeech }}</div>
            </div>
            <div class="hint-image">
                <img v-if="hasImage" :src="'/hint-images/' + props.word.word_id + '.webp'" width="300" height="300"
                    :alt="word['word'] + ' : ' + meanings[0]" @error="hasImage = false">
            </div>
        </div>

    </div>
</template>
<style scoped></style>