<script setup>
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import { X } from '@lucide/vue'
import { useBreakpoint } from '../../composables/useBreakpoint'

const open = defineModel('open', { type: Boolean, default: false })
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  width: { type: String, default: '30rem' },
})
const { isDesktop } = useBreakpoint()
const dialog = ref(null)
const closing = ref(false)
const titleId = useId()

function lockScroll(lock) {
  document.documentElement.style.overflow = lock ? 'hidden' : ''
}

watch(open, async (value) => {
  await nextTick()
  const el = dialog.value
  if (!el) return
  if (value && !el.open) {
    closing.value = false
    el.showModal()
    lockScroll(true)
  } else if (!value && el.open) {
    closing.value = true
    setTimeout(() => {
      el.close()
      closing.value = false
      lockScroll(false)
    }, 160)
  }
}, { immediate: true })

function onCancel(event) {
  event.preventDefault()
  open.value = false
}

function onBackdrop(event) {
  if (event.target === dialog.value) open.value = false
}

onBeforeUnmount(() => lockScroll(false))
</script>

<template>
  <dialog
    ref="dialog"
    :aria-labelledby="titleId"
    class="overlay m-0 max-h-none max-w-none bg-transparent p-0 text-ink backdrop:bg-black/40"
    :class="[isDesktop ? 'is-drawer' : 'is-sheet', closing && 'is-closing']"
    @cancel="onCancel"
    @click="onBackdrop"
  >
    <div
      class="panel flex flex-col bg-surface shadow-2"
      :style="isDesktop ? { width: `min(${width}, 100vw)` } : null"
    >
      <div v-if="!isDesktop" class="mx-auto mt-2.5 h-1 w-10 shrink-0 rounded-full bg-line" aria-hidden="true"></div>
      <header class="flex shrink-0 items-start gap-3 px-5 pt-4 pb-3 lg:px-6 lg:pt-6">
        <div class="min-w-0 flex-1">
          <h2 :id="titleId" class="text-lg font-semibold text-balance text-ink">{{ title }}</h2>
          <p v-if="description" class="mt-0.5 text-sm text-ink-2">{{ description }}</p>
        </div>
        <button
          type="button"
          class="-mt-1 -mr-2 grid size-10 cursor-pointer place-items-center rounded-xl text-ink-3 hover:bg-surface-2 hover:text-ink"
          aria-label="Kapat"
          @click="open = false"
        >
          <X class="size-5" aria-hidden="true" />
        </button>
      </header>
      <div class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-5 lg:px-6"><slot /></div>
      <footer
        v-if="$slots.footer"
        class="shrink-0 border-t border-line px-5 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] lg:px-6 lg:pb-5"
      >
        <slot name="footer" />
      </footer>
    </div>
  </dialog>
</template>

<style scoped>
.overlay::backdrop {
  animation: fade 200ms ease-out;
}
.is-sheet {
  inset: auto 0 0 0;
  width: 100%;
}
.is-sheet .panel {
  max-height: 92dvh;
  border-radius: 1.25rem 1.25rem 0 0;
  animation: rise 280ms var(--ease-out-expo);
}
.is-drawer {
  inset: 0 0 0 auto;
  height: 100dvh;
}
.is-drawer .panel {
  height: 100%;
  border-left: 1px solid var(--line);
  animation: slide 260ms var(--ease-out-expo);
}
.is-closing .panel {
  animation: none;
  opacity: 0;
  transition: opacity 150ms ease-in, transform 150ms ease-in;
}
.is-closing.is-sheet .panel {
  transform: translateY(24px);
}
.is-closing.is-drawer .panel {
  transform: translateX(24px);
}
.is-closing::backdrop {
  opacity: 0;
  transition: opacity 150ms ease-in;
}
@keyframes rise {
  from {
    transform: translateY(100%);
  }
}
@keyframes slide {
  from {
    transform: translateX(40px);
    opacity: 0;
  }
}
@keyframes fade {
  from {
    opacity: 0;
  }
}
</style>
