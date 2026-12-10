<script setup>
import IconStar from './icons/IconStar.vue';
import { ref, computed } from 'vue'
const hintToggle = ref(false)
</script>
<template>
    <label for="hintToggle" @click.stop>
        <input v-model="hintToggle" type="checkbox" id="hintToggle" hidden>
        <IconStar /> Explain with Qwen
    </label>
    <div class="hint-body" :class="{ open: hintToggle }">
        <div>This is hint</div>
    </div>
</template>
<style lang="sass" scoped></style>