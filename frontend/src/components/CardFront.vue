<script setup>
import { ref } from 'vue'
import IconLeftRight from './icons/IconLeftRight.vue';
const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
const emit = defineEmits(['reveal'])
const hintToggle = ref(false)

function showMeaning() {
    emit('reveal')
}

</script>
<template>
    <div class="card-header">
        <div :title="'Milestone ' + word.milestone" class="milestone">{{ word.milestone }}</div>
        <div :title="'Word ID ' + word.id" class="wordid" hidden>{{ word.id }}</div>
        <div>
            <IconLeftRight />
        </div>
    </div>
    <div class="card-body text-center">
        <h1>
            <span v-if="word.kanji">{{ word["kanji"] }}</span>
            <span v-else>{{ word["word"] }}</span>
        </h1>
        <h2 v-if="word.kanji">{{ word.reading }}</h2>

        <h3>Do you know the meaning?</h3>
        <div class="hint">
            <label for="hintToggle" @click.stop>
                <input v-model="hintToggle" type="checkbox" id="hintToggle">Show hint?
            </label>
            <div class="hint-body" v-if="hintToggle">This is hint</div>
        </div>
    </div>
    <div class="card-footer">
        <div>
            Click on card to show meaning
        </div>
    </div>
</template>
<style scoped></style>