<script setup>
defineProps({
  label: { type: String, required: true },
  icon: { type: [Object, Function], required: true },
  to: { type: [String, Object], default: null },
})
const classes =
  'press inline-grid size-11 place-items-center rounded-xl text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink cursor-pointer'
</script>

<template>
  <RouterLink v-if="to" :to="to" :class="classes" :aria-label="label" :title="label">
    <component :is="icon" class="size-5" aria-hidden="true" />
  </RouterLink>
  <button v-else type="button" :class="classes" :aria-label="label" :title="label">
    <component :is="icon" class="size-5" aria-hidden="true" />
  </button>
</template>
