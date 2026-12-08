<script setup>
import CardFront from './CardFront.vue';
import CardBack from './CardBack.vue';
import { ref, watch } from 'vue'
const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
const revealed = ref(false)
// show the front again whenever a new word comes in
watch(() => props.word, () => { revealed.value = false })


</script>
<template>
    <div class="card rounded" @click="revealed = !revealed">
        <CardBack v-if="revealed" :word="word" />
        <CardFront v-else :word="word" @reveal="revealed = true" />

    </div>
</template>

<style scoped></style>