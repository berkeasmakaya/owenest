<script setup>
defineProps({
  icon: { type: [Object, Function], required: true },
  title: { type: String, required: true },
  text: { type: String, default: '' },
})
</script>

<template>
  <div class="flex flex-col items-center px-6 py-12 text-center">
    <span class="mb-4 grid size-12 place-items-center rounded-2xl bg-brand-soft text-brand">
      <component :is="icon" class="size-6" aria-hidden="true" />
    </span>
    <h3 class="text-base font-semibold text-ink">{{ title }}</h3>
    <p v-if="text" class="mt-1 max-w-sm text-sm text-ink-2">{{ text }}</p>
    <div v-if="$slots.default" class="mt-5 flex flex-wrap justify-center gap-2"><slot /></div>
  </div>
</template>
