<script setup>
import { Check } from '@lucide/vue'
import { useBreakpoint } from '../composables/useBreakpoint'
import BrandMark from './BrandMark.vue'
import UiAvatar from './ui/UiAvatar.vue'
import UiMoney from './ui/UiMoney.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  compact: Boolean,
})
const { isDesktop } = useBreakpoint()
const points = ['Kira, fatura, market: kim ne ödediyse yaz', 'Kim kime ne kadar borçlu, hesaplamadan gör', 'IBAN kopyala, öde, işaretle']
const example = [
  { name: 'Ayşe', seed: 1, amount: '1250.40' },
  { name: 'Can', seed: 3, amount: '305.00' },
]
</script>

<template>
  <!-- Desktop: brand panel beside the form -->
  <div v-if="isDesktop" class="grid min-h-dvh grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
    <section class="flex flex-col justify-between overflow-hidden bg-panel p-12 text-panel-ink">
      <div class="flex items-center gap-2.5">
        <BrandMark :size="30" inverse />
        <span class="text-lg font-semibold tracking-tight">OweNest</span>
      </div>

      <div class="max-w-md">
        <h2 class="text-[34px] leading-[1.15] font-semibold tracking-tight text-balance">Not defterindeki hesaplara son.</h2>
        <ul class="mt-6 space-y-3 text-[17px] text-panel-ink-2">
          <li v-for="p in points" :key="p" class="flex items-start gap-3">
            <Check class="mt-1 size-5 shrink-0 text-panel-ink" aria-hidden="true" />{{ p }}
          </li>
        </ul>
      </div>

      <figure class="w-full max-w-sm rounded-2xl bg-surface p-5 text-ink shadow-2" aria-label="Örnek ekran">
        <figcaption class="flex items-center justify-between text-sm text-ink-3">
          <span>Moda'daki ev, örnek</span><span>Kasım</span>
        </figcaption>
        <p class="mt-3 text-sm text-ink-2">Bu evde alacağın</p>
        <p class="text-3xl font-semibold tracking-tight"><UiMoney value="1555.40" tone /></p>
        <ul class="mt-4 divide-y divide-line border-t border-line">
          <li v-for="row in example" :key="row.name" class="flex items-center gap-3 py-2.5 text-[15px]">
            <UiAvatar :name="row.name" :seed="row.seed" size="sm" />
            <span class="flex-1">{{ row.name }} sana ödeyecek</span>
            <UiMoney :value="row.amount" class="font-medium" />
          </li>
        </ul>
      </figure>
    </section>

    <section class="flex flex-col justify-center px-10 py-10">
      <div class="mx-auto w-full max-w-sm">
        <h1 class="text-[28px] leading-tight font-semibold tracking-tight text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="mt-2 text-[15px] text-ink-2">{{ subtitle }}</p>
        <div class="mt-8"><slot /></div>
        <div v-if="$slots.footer" class="mt-6"><slot name="footer" /></div>
      </div>
    </section>
  </div>

  <!-- Mobile: brand band on top, form sheet below within thumb reach -->
  <div v-else class="flex min-h-dvh flex-col bg-panel">
    <header class="px-6 pt-[max(1.25rem,env(safe-area-inset-top))] text-panel-ink" :class="compact ? 'pb-10' : 'pb-12'">
      <div class="flex items-center gap-2.5">
        <BrandMark :size="32" inverse />
        <span class="text-[17px] font-semibold tracking-tight">OweNest</span>
      </div>
      <template v-if="!compact">
        <p class="mt-10 max-w-[18rem] text-[26px] leading-[1.15] font-semibold tracking-tight text-balance">Not defterindeki hesaplara son.</p>
        <p class="mt-2 max-w-[20rem] text-[15px] text-panel-ink-2">Kim kime ne kadar borçlu, hesaplamadan gör.</p>
      </template>
    </header>

    <main class="-mt-5 flex flex-1 flex-col rounded-t-[1.25rem] bg-bg px-6 pt-8 pb-[max(1.5rem,env(safe-area-inset-bottom))]">
      <div class="mx-auto w-full max-w-sm">
        <h1 class="text-[24px] leading-tight font-semibold tracking-tight text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="mt-1.5 text-[15px] text-ink-2">{{ subtitle }}</p>
        <div class="mt-7"><slot /></div>
      </div>
      <div v-if="$slots.footer" class="mx-auto mt-auto w-full max-w-sm pt-8"><slot name="footer" /></div>
    </main>
  </div>
</template>
