<script setup>
import IconLightbulb from './icons/IconLightbulb.vue';
import { ref, computed } from 'vue'
const props = defineProps({
    word: {
        type: Object,
        required: true,
    },
})
const hintToggle = ref(false)
</script>
<template>
    <div class="hint-container">
        <label for="hintToggle" @click.stop class="btn">
            <input v-model="hintToggle" type="checkbox" id="hintToggle" hidden>
            <IconLightbulb /> <span :class="{ open: !hintToggle }">Show</span><span
                :class="{ open: hintToggle }">Hide</span>hint?
        </label>
        <div class="hint-body" :class="{ open: hintToggle }">
            <div><img :src="'/hint-images/' + props.word.word_id + '.webp'" width="400" height="400" alt=""></div>

        </div>
    </div>
</template>
<style lang="scss" scoped>
</style>