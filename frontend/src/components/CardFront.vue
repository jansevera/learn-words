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


function showMeaning() {
    emit('reveal')
}

</script>
<template>
    <div class="front">
        <div class="card-header">

            <div :title="'Word ID ' + word.id" class="wordid">#{{ word.rank }}</div>
            <div class="box-seen">
                Box {{ word.box ?? 0 }} | seen {{ word.seen ?? 0 }}
            </div>
        </div>
        <div class="card-body text-center">
            <h1 lang="ja" class="word">
                {{ word["word"] }}
            </h1>
            <h2 v-if="word.word != word.reading" lang="ja" class="reading">{{ word.reading }}</h2>

        </div>
        <div class="card-footer">
            <div class="meaning-headline">Do you know the meaning?</div>
            <div>
                Tap the card to flip
            </div>
        </div>
    </div>
</template>
<style scoped></style>