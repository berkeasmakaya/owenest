<script setup>
defineProps({ count: { type: Number, required: true } })
</script>

<template>
  <span
    v-if="count > 0"
    class="inline-grid h-5 min-w-5 place-items-center rounded-full bg-neg px-1.5 text-[11px] leading-none font-semibold text-surface tabular"
    :aria-label="`${count} okunmamış`"
  >{{ count > 99 ? '99+' : count }}</span>
</template>
