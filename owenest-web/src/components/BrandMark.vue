<script setup>
defineProps({ height: { type: Number, default: 26 } })
</script>

<!-- Mizan wordmark; the app icon is its "m". -->
<template>
  <svg :height="height" viewBox="0 -56.16 615.22 176.16" role="img" aria-label="Mizan" class="block w-auto shrink-0 text-ink">
    <path d="M17 120V51.4a34.4 34.4 0 0 1 68.8 0V120M85.8 51.4a34.4 34.4 0 0 1 68.8 0V120M215.12 0V120M253.34 17H316.86L277.82 103H341.34M376.9 60a43 43 0 1 0 86 0a43 43 0 1 0 -86 0M462.9 0V120M523.42 120V54.4a37.4 37.4 0 0 1 74.8 0V120" fill="none" stroke="currentColor" stroke-width="34" stroke-linejoin="miter" />
    <circle cx="215.12" cy="-35.08" r="21.08" fill="currentColor" />
  </svg>
</template>
