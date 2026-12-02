<script setup>
defineProps({ size: { type: Number, default: 32 }, inverse: Boolean })
</script>

<!-- Placeholder mark; swap this file when the final logo arrives. -->
<template>
  <svg :width="size" :height="size" viewBox="0 0 32 32" aria-hidden="true" :class="inverse ? 'mark-inverse' : 'mark'">
    <rect width="32" height="32" rx="9" class="tile" />
    <path d="M8 15.5 16 9l8 6.5V23a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1z" fill="none" class="glyph" stroke-width="2.2" stroke-linejoin="round" />
    <path d="M12.5 17.5h7M12.5 20.5h7" class="glyph" stroke-width="2.2" stroke-linecap="round" />
  </svg>
</template>

<style scoped>
.mark .tile { fill: var(--brand); }
.mark .glyph { stroke: var(--brand-ink); }
.mark-inverse .tile { fill: var(--panel-ink); }
.mark-inverse .glyph { stroke: var(--panel); }
</style>
