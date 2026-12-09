<script setup>
defineProps({
    word: {
        type: Object,
        required: true,
    },
})</script>
<template>
    <div class="card-header">
        <div :title="'Milestone ' + word.milestone" class="milestone">{{ word.milestone }}</div>
        <div :title="'Word ID ' + word.id" class="wordid">{{ word.id }}</div>
    </div>
    <div class="card-body text-center">
        <h1>
            <span v-if="word.kanji">{{ word["kanji"] }}</span>
            <span v-else>{{ word["word"] }}</span>
        </h1>
        <h2 v-if="word.kanji">{{ word.reading }}</h2>

        <h3>means</h3>
        <div>
            {{ word.meanings }}
        </div>
    </div>
    <div class="card-footer">
        <div>
            Click on card to hide meaning
        </div>
    </div>

</template>
<style scoped></style>