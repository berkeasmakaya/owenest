<script setup>
import { nextTick, ref, watch } from 'vue'
import { confirmState, settleConfirm } from '../../composables/useConfirm'
import UiButton from './UiButton.vue'

const dialog = ref(null)
watch(
  () => confirmState.open,
  async (open) => {
    await nextTick()
    if (open) dialog.value?.showModal()
    else dialog.value?.close()
  },
)
</script>

<template>
  <dialog
    ref="dialog"
    role="alertdialog"
    aria-labelledby="confirm-title"
    aria-describedby="confirm-body"
    class="m-auto w-[min(26rem,calc(100vw-2rem))] rounded-2xl bg-surface p-0 text-ink shadow-2 backdrop:bg-black/40"
    @cancel.prevent="settleConfirm(false)"
  >
    <div class="p-6">
      <h2 id="confirm-title" class="text-lg font-semibold">{{ confirmState.title }}</h2>
      <p id="confirm-body" class="mt-2 text-[15px] text-ink-2">{{ confirmState.body }}</p>
      <div class="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UiButton variant="secondary" @click="settleConfirm(false)">Vazgeç</UiButton>
        <UiButton :variant="confirmState.danger ? 'danger' : 'primary'" autofocus @click="settleConfirm(true)">
          {{ confirmState.action }}
        </UiButton>
      </div>
    </div>
  </dialog>
</template>
