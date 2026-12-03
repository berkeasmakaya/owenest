<script setup>
import { computed, ref, useAttrs, useId } from 'vue'
import { Eye, EyeOff } from '@lucide/vue'
import { groupAmount } from '../../lib/format'

const model = defineModel({ type: [String, Number], default: '' })
const props = defineProps({
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
  suffix: { type: String, default: '' },
  hideLabel: Boolean,
  type: { type: String, default: 'text' },
  decimals: { type: Number, default: 2 },
})
defineOptions({ inheritAttrs: false })
const id = useId()
const shown = ref(false)
const isPassword = computed(() => props.type === 'password')
const inputType = computed(() => (isPassword.value && shown.value ? 'text' : props.type))

// Decimal inputs show thousands dots while typing.
const attrs = useAttrs()
const isAmount = computed(() => attrs.inputmode === 'decimal')

// API values like "16000.00" read the dot as decimal; pass commas when decimals > 2.
const shownValue = computed(() => (isAmount.value && model.value !== '' ? groupAmount(String(model.value), { decimalDot: props.decimals <= 2, decimals: props.decimals }) : model.value))

function onInput(e) {
  const input = e.target
  if (!isAmount.value) return (model.value = input.value)
  const before = input.value
  const caret = input.selectionStart ?? before.length
  const next = groupAmount(before, { decimalDot: e.data === '.', decimals: props.decimals })
  const typedComma = e.data === '.' && next.includes(',') && !before.includes(',')
  const kept = before.slice(0, caret).replace(/[^\d,]/g, '').length + (typedComma ? 1 : 0)
  input.value = next
  model.value = next
  // Keep the caret after the same digits.
  let pos = 0
  for (let seen = 0; pos < next.length && seen < kept; pos++) if (next[pos] !== '.') seen++
  input.setSelectionRange(pos, pos)
}
</script>

<template>
  <div>
    <label :for="id" class="mb-1.5 block text-sm font-medium text-ink-2" :class="hideLabel && 'sr-only'">{{ label }}</label>
    <div
      class="flex h-11 items-center rounded-xl border bg-surface transition-colors focus-within:border-brand focus-within:ring-3 focus-within:ring-brand-soft"
      :class="error ? 'border-neg' : 'border-line hover:border-ink-3'"
    >
      <input
        :id="id"
        :value="shownValue"
        v-bind="$attrs"
        :type="inputType"
        class="h-full w-full min-w-0 bg-transparent px-3.5 text-base text-ink outline-none placeholder:text-ink-3 focus-visible:outline-none"
        :aria-invalid="!!error || undefined"
        :aria-describedby="error || hint ? `${id}-help` : undefined"
        @input="onInput"
      />
      <span v-if="suffix" class="pr-3.5 text-sm text-ink-3">{{ suffix }}</span>
      <button
        v-if="isPassword"
        type="button"
        class="mr-0.5 grid size-10 shrink-0 cursor-pointer place-items-center rounded-lg text-ink-3 hover:text-ink"
        :aria-label="shown ? 'Şifreyi gizle' : 'Şifreyi göster'"
        :aria-pressed="shown"
        @click="shown = !shown"
      >
        <component :is="shown ? EyeOff : Eye" class="size-[18px]" aria-hidden="true" />
      </button>
    </div>
    <p v-if="error || hint" :id="`${id}-help`" class="mt-1.5 text-sm" :class="error ? 'text-neg' : 'text-ink-3'">
      {{ error || hint }}
    </p>
  </div>
</template>
