<script setup>
const model = defineModel({ type: [String, Number], required: true })
defineProps({
  label: { type: String, required: true },
  options: { type: Array, required: true },
})
</script>

<template>
  <div role="radiogroup" :aria-label="label" class="grid auto-cols-fr grid-flow-col gap-1 rounded-xl bg-surface-2 p-1">
    <button
      v-for="o in options"
      :key="o.value"
      type="button"
      role="radio"
      :aria-checked="model === o.value"
      class="flex h-9 cursor-pointer items-center justify-center gap-1.5 rounded-lg px-3 text-sm font-medium transition-all duration-150"
      :class="model === o.value ? 'bg-surface text-ink shadow-1' : 'text-ink-2 hover:text-ink'"
      @click="model = o.value"
    >
      <component :is="o.icon" v-if="o.icon" class="size-4" aria-hidden="true" />
      {{ o.label }}
    </button>
  </div>
</template>
