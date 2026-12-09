<script setup>
import CardFront from './CardFront.vue';
import CardBack from './CardBack.vue';
import { ref, watch } from 'vue'
import IconLightbulb from './icons/IconLightbulb.vue';
const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
const revealed = ref(false)
// show the front again whenever a new word comes in
watch(() => props.word, () => { revealed.value = false })
const hintToggle = ref(false)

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
            <label for="hintToggle" @click.stop>
                <input v-model="hintToggle" type="checkbox" id="hintToggle" hidden>
                <IconLightbulb /> Show hint?
            </label>
            <div class="hint-body" :class="{ open: hintToggle }">
                <div>This is hint</div>
            </div>
        </div>
    </div>
</template>

<style scoped></style>