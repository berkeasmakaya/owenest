<script setup>
import { useId } from 'vue'

const model = defineModel({ type: Boolean, default: false })
defineProps({
  label: { type: String, required: true },
  description: { type: String, default: '' },
  disabled: Boolean,
})
const id = useId()
</script>

<template>
  <div class="flex items-center gap-4 py-3">
    <div class="min-w-0 flex-1">
      <label :for="id" class="block cursor-pointer text-[15px] font-medium text-ink">{{ label }}</label>
      <p v-if="description" class="text-sm text-ink-2">{{ description }}</p>
    </div>
    <button
      :id="id"
      type="button"
      role="switch"
      :aria-checked="model"
      :disabled="disabled"
      class="relative h-7 w-12 shrink-0 cursor-pointer rounded-full transition-colors duration-200 disabled:opacity-50"
      :class="model ? 'bg-brand' : 'bg-line'"
      @click="model = !model"
    >
      <span
        class="absolute top-1 left-1 size-5 rounded-full bg-surface shadow-1 transition-transform duration-200 ease-out-expo"
        :class="model && 'translate-x-5'"
        aria-hidden="true"
      ></span>
    </button>
  </div>
</template>
