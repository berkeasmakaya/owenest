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
const sizes = { xs: 'size-5 text-[9px] tracking-tight ring-[1.5px]', sm: 'size-7 text-[10px] tracking-tight', md: 'size-9 text-xs', lg: 'size-12 text-base' }
</script>

<template>
  <span
    class="avatar inline-grid shrink-0 place-items-center rounded-full font-semibold ring-2 ring-surface"
    :class="sizes[size]"
    :style="style"
    aria-hidden="true"
  >{{ initials(name) }}</span>
</template>

