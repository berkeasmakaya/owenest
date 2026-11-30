<script setup>
import { useId } from 'vue'
import { ChevronDown } from '@lucide/vue'

const model = defineModel({ type: [String, Number], default: '' })
defineProps({
  label: { type: String, required: true },
  options: { type: Array, required: true },
})
const id = useId()
</script>

<template>
  <div>
    <label :for="id" class="mb-1.5 block text-sm font-medium text-ink-2">{{ label }}</label>
    <div class="relative">
      <select
        :id="id"
        v-model="model"
        class="h-11 w-full cursor-pointer appearance-none rounded-xl border border-line bg-surface pr-10 pl-3.5 text-base text-ink outline-none transition-colors hover:border-ink-3 focus:border-brand focus:ring-3 focus:ring-brand-soft"
      >
        <option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option>
      </select>
      <ChevronDown class="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-ink-3" aria-hidden="true" />
    </div>
  </div>
</template>
