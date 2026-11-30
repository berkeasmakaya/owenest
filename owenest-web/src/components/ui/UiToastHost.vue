<script setup>
import { CircleCheck, CircleAlert, Info } from '@lucide/vue'
import { dismiss, toasts } from '../../composables/useToast'

const icons = { success: CircleCheck, error: CircleAlert, neutral: Info }
const tones = { success: 'text-pos', error: 'text-neg', neutral: 'text-brand' }
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 bottom-[calc(5.5rem+env(safe-area-inset-bottom))] z-50 flex flex-col items-center gap-2 px-4 lg:inset-x-auto lg:right-6 lg:bottom-6 lg:items-end"
    role="status"
    aria-live="polite"
  >
    <TransitionGroup name="toast">
      <button
        v-for="t in toasts"
        :key="t.id"
        type="button"
        class="pointer-events-auto flex max-w-sm cursor-pointer items-center gap-2.5 rounded-xl border border-line bg-surface px-4 py-3 text-left text-[15px] text-ink shadow-2"
        @click="dismiss(t.id)"
      >
        <component :is="icons[t.tone]" class="size-5 shrink-0" :class="tones[t.tone]" aria-hidden="true" />
        {{ t.message }}
      </button>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active {
  transition: all 260ms var(--ease-out-expo);
}
.toast-leave-active {
  transition: all 150ms ease-in;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
