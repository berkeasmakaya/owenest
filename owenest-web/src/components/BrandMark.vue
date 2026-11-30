<script setup>
defineProps({ size: { type: Number, default: 32 }, inverse: Boolean })
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="9" fill="var(--brand)" :style="inverse && { fill: 'var(--brand-ink)' }" />
    <path d="M8 15.5 16 9l8 6.5V23a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1z" fill="none" stroke="var(--brand-ink)" stroke-width="2.2" stroke-linejoin="round" :style="inverse && { stroke: 'var(--brand)' }" />
    <path d="M12.5 17.5h7M12.5 20.5h7" stroke="var(--brand-ink)" stroke-width="2.2" stroke-linecap="round" :style="inverse && { stroke: 'var(--brand)' }" />
  </svg>
</template>
