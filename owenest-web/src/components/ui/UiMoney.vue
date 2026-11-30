<script setup>
import { computed } from 'vue'
import { formatMoney } from '../../lib/format'

const props = defineProps({
  value: { type: [String, Number], required: true },
  currency: { type: String, default: 'TRY' },
  tone: { type: Boolean, default: false },
  sign: { type: Boolean, default: false },
  abs: { type: Boolean, default: false },
})
const n = computed(() => Number(props.value))
const text = computed(() => formatMoney(props.abs ? Math.abs(n.value) : n.value, props.currency, { sign: props.sign }))
const color = computed(() => {
  if (!props.tone || n.value === 0) return ''
  return n.value > 0 ? 'text-pos' : 'text-neg'
})
</script>

<template>
  <span class="tabular whitespace-nowrap" :class="color">{{ text }}</span>
</template>
