<script setup>
import { computed } from 'vue'
import { initials } from '../../lib/format'

const props = defineProps({
  name: { type: String, required: true },
  seed: { type: Number, default: 0 },
  size: { type: String, default: 'md' },
})
const hues = [228, 160, 12, 280, 38, 195, 330, 100]
const style = computed(() => ({ '--h': hues[props.seed % hues.length] }))
const sizes = { sm: 'size-7 text-[10px] tracking-tight', md: 'size-9 text-xs', lg: 'size-12 text-base' }
</script>

<template>
  <span
    class="avatar inline-grid shrink-0 place-items-center rounded-full font-semibold ring-2 ring-surface"
    :class="sizes[size]"
    :style="style"
    aria-hidden="true"
  >{{ initials(name) }}</span>
</template>

<style scoped>
.avatar {
  background: oklch(0.9 0.05 var(--h));
  color: oklch(0.38 0.1 var(--h));
}
:global(:root[data-theme='dark']) .avatar {
  background: oklch(0.34 0.06 var(--h));
  color: oklch(0.9 0.05 var(--h));
}
@media (prefers-color-scheme: dark) {
  :global(:root:not([data-theme='light'])) .avatar {
    background: oklch(0.34 0.06 var(--h));
    color: oklch(0.9 0.05 var(--h));
  }
}
</style>
