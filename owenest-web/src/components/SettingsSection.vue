<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
})
</script>

<template>
  <section class="grid gap-3 lg:grid-cols-[16rem_minmax(0,1fr)] lg:gap-10">
    <div class="px-1 lg:px-0 lg:pt-1">
      <h2 class="text-[15px] font-semibold text-ink">{{ title }}</h2>
      <p v-if="description" class="mt-1 text-sm text-ink-2">{{ description }}</p>
    </div>
    <div class="rounded-2xl border border-line bg-surface p-4 shadow-1 lg:p-6"><slot /></div>
  </section>
</template>
