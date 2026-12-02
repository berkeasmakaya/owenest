<script setup>
import { computed } from 'vue'
import { LoaderCircle } from '@lucide/vue'

const props = defineProps({
  variant: { type: String, default: 'primary' },
  size: { type: String, default: 'md' },
  to: { type: [String, Object], default: null },
  type: { type: String, default: 'button' },
  loading: Boolean,
  disabled: Boolean,
  block: Boolean,
  icon: { type: [Object, Function], default: null },
})

const variants = {
  primary: 'bg-brand text-brand-ink hover:bg-brand-hover shadow-1 disabled:bg-surface-2 disabled:text-ink-3 disabled:shadow-none disabled:opacity-100',
  secondary: 'bg-surface text-ink border border-line hover:bg-surface-2',
  ghost: 'text-ink-2 hover:bg-surface-2 hover:text-ink',
  danger: 'bg-neg text-surface hover:opacity-90',
  soft: 'bg-brand-soft text-brand hover:brightness-95',
}
const sizes = {
  sm: 'h-9 px-3 text-sm gap-1.5 rounded-lg',
  md: 'h-11 px-4 text-[15px] gap-2 rounded-xl',
  lg: 'h-13 px-5 text-base gap-2 rounded-xl',
}
const classes = computed(() => [
  'press inline-flex items-center justify-center font-medium whitespace-nowrap transition-colors duration-150 select-none',
  'disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer',
  variants[props.variant],
  sizes[props.size],
  props.block && 'w-full',
])
</script>

<template>
  <RouterLink v-if="to" :to="to" :class="classes">
    <component :is="icon" v-if="icon" class="size-[1.1em] shrink-0" aria-hidden="true" />
    <slot />
  </RouterLink>
  <button v-else :type="type" :class="classes" :disabled="disabled || loading" :aria-busy="loading || undefined">
    <LoaderCircle v-if="loading" class="size-[1.1em] shrink-0 animate-spin" aria-hidden="true" />
    <component :is="icon" v-else-if="icon" class="size-[1.1em] shrink-0" aria-hidden="true" />
    <slot />
  </button>
</template>
