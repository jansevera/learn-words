<script setup>
defineProps({
    word: {
        type: Object,
        required: true,
    },
})</script>
<template>
    <div class="back">
        <div class="card-header">
            <div :title="'Word ID ' + word.id" class="wordid">#{{ word.rank }}</div>
            <div>Tap to flip back</div>
        </div>
        <div class="card-body text-center">
            <h1 lang="ja" class="word">
                {{ word["word"] }}
            </h1>
            <h2 v-if="word.word != word.reading" lang="ja" class="reading">{{ word.reading }}</h2>

            <h3>means</h3>
            <div class="meaning">
                {{ word.meanings }}
            </div>
        </div>
        <div class="card-footer">
            <div>
                Click on card to hide meaning
            </div>
        </div>
    </div>
</template>
<style scoped></style>