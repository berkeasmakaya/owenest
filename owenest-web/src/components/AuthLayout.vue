<script setup>
import { Check } from '@lucide/vue'
import { useBreakpoint } from '../composables/useBreakpoint'
import BrandMark from './BrandMark.vue'
import UiAvatar from './ui/UiAvatar.vue'
import UiMoney from './ui/UiMoney.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})
const { isDesktop } = useBreakpoint()
const points = ['Kira, fatura, market: kim ne ödediyse yaz', 'Kim kime ne kadar borçlu, hesaplamadan gör', 'IBAN kopyala, öde, işaretle']
const example = [
  { name: 'Ayşe', seed: 1, amount: '1250.40' },
  { name: 'Can', seed: 3, amount: '305.00' },
]
</script>

<template>
  <div class="min-h-dvh lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
    <section v-if="isDesktop" class="relative flex flex-col justify-between overflow-hidden bg-brand p-12 text-brand-ink">
      <div class="flex items-center gap-2.5">
        <BrandMark :size="30" inverse />
        <span class="text-lg font-semibold tracking-tight">OweNest</span>
      </div>

      <div class="max-w-md">
        <h2 class="text-[34px] leading-[1.15] font-semibold tracking-tight text-balance">Not defterindeki hesaplara son.</h2>
        <ul class="mt-6 space-y-3 text-[17px] opacity-90">
          <li v-for="p in points" :key="p" class="flex items-start gap-3">
            <Check class="mt-1 size-5 shrink-0" aria-hidden="true" />{{ p }}
          </li>
        </ul>
      </div>

      <figure class="w-full max-w-sm rounded-2xl bg-surface p-5 text-ink shadow-2" aria-label="Örnek ekran">
        <figcaption class="flex items-center justify-between text-sm text-ink-3">
          <span>Moda'daki ev · örnek</span><span>Kasım</span>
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

    <section class="flex min-h-dvh flex-col justify-center px-6 py-10 sm:px-10">
      <div class="mx-auto w-full max-w-sm">
        <BrandMark v-if="!isDesktop" :size="44" class="mb-8" />
        <h1 class="text-[28px] leading-tight font-semibold tracking-tight text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="mt-2 text-[15px] text-ink-2">{{ subtitle }}</p>
        <div class="mt-8"><slot /></div>
      </div>
    </section>
  </div>
</template>
