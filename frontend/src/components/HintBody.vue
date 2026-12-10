<script setup>
import IconLightbulb from './icons/IconLightbulb.vue';
import { ref, computed } from 'vue'
const hintToggle = ref(false)
</script>
<template>
    <div class="hint-container">
        <label for="hintToggle" @click.stop>
            <input v-model="hintToggle" type="checkbox" id="hintToggle" hidden>
            <IconLightbulb /> Show hint?
        </label>
        <div class="hint-body" :class="{ open: hintToggle }">
            <div>This is hint</div>
        </div>
    </div>
</template>
<style lang="sass" scoped></style>