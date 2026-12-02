<script setup>
import { useBreakpoint } from '../composables/useBreakpoint'
import BrandMark from './BrandMark.vue'
import UiMoney from './ui/UiMoney.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  compact: Boolean,
})
const { isDesktop } = useBreakpoint()
const month = (() => {
  const m = new Intl.DateTimeFormat('tr-TR', { month: 'long' }).format(new Date())
  return m.charAt(0).toLocaleUpperCase('tr-TR') + m.slice(1)
})()
const monthShort = month.slice(0, 3)
const totals = [
  { label: 'Gelir', value: '42500', tone: true },
  { label: 'Gider', value: '27180' },
  { label: 'Ortak payın', value: '9380' },
]
// Sample statement, not real data.
const rows = [
  { day: '01', title: 'Maaş', note: 'Kişisel', value: '42500.00' },
  { day: '01', title: 'Kira', tag: "Moda'daki ev", note: '2 kişiye bölündü', value: '-9000.00' },
  { day: '04', title: 'Market', tag: "Moda'daki ev", note: 'Kalem kalem bölündü', value: '-214.50' },
  { day: '06', title: 'Kahve', note: 'Kişisel', value: '-145.00' },
  { day: '09', title: 'Can ödedi', tag: 'Kapadokya gezisi', note: 'IBAN ile', value: '305.00' },
  { day: '12', title: 'Elektrik', tag: "Moda'daki ev", note: '3 kişiye bölündü', value: '-380.20' },
]
</script>

<template>
  <!-- Desktop: form on the left, sample statement on paper to the right -->
  <div v-if="isDesktop" class="grid min-h-dvh grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] bg-surface">
    <section class="flex flex-col px-14 py-10">
      <div class="flex items-center gap-2.5">
        <BrandMark :size="30" />
        <span class="text-lg font-semibold tracking-tight">OweNest</span>
      </div>
      <div class="my-auto w-full max-w-sm py-10">
        <h1 class="text-[34px] leading-[1.1] font-semibold tracking-[-0.035em] text-balance text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="mt-3 text-base text-ink-2">{{ subtitle }}</p>
        <div class="mt-8"><slot /></div>
        <div v-if="$slots.footer" class="mt-6"><slot name="footer" /></div>
      </div>
    </section>

    <section class="flex flex-col overflow-hidden border-l border-line bg-paper px-16 py-14" aria-label="Örnek ekstre">
      <div class="flex items-baseline justify-between border-b border-ink pb-4">
        <p class="text-[64px] leading-none font-semibold tracking-[-0.045em]">{{ month }}</p>
        <span class="text-[15px] text-ink-3">örnek</span>
      </div>
      <dl class="grid grid-cols-3 border-b border-line">
        <div v-for="t in totals" :key="t.label" class="py-5">
          <dt class="text-[13px] text-ink-2">{{ t.label }}</dt>
          <dd class="mt-1 text-2xl font-semibold tracking-tight"><UiMoney :value="t.value" :tone="t.tone" /></dd>
        </div>
      </dl>
      <ul class="statement mt-1 flex-1">
        <li
          v-for="(r, i) in rows"
          :key="i"
          class="grid grid-cols-[3.5rem_minmax(0,1fr)_auto] items-baseline gap-4 border-b border-line py-4 text-[15px]"
          :style="{ animationDelay: `${i * 70}ms` }"
        >
          <span class="text-[13px] text-ink-3 tabular">{{ r.day }} {{ monthShort }}</span>
          <span class="min-w-0">
            <span class="font-semibold">{{ r.title }}</span>
            <span v-if="r.tag" class="ml-2 rounded-full border border-line bg-surface px-2 py-px text-xs text-ink-2">{{ r.tag }}</span>
            <span class="mt-0.5 block text-[13px] text-ink-2">{{ r.note }}</span>
          </span>
          <UiMoney :value="r.value" tone sign class="font-semibold" />
        </li>
      </ul>
    </section>
  </div>

  <!-- Mobile: statement summary on paper, form below -->
  <div v-else class="flex min-h-dvh flex-col bg-surface">
    <header class="border-b border-line bg-paper px-5 pt-[max(1.25rem,env(safe-area-inset-top))]" :class="compact ? 'pb-5' : 'pb-1'">
      <div class="flex items-center gap-2.5">
        <BrandMark :size="30" />
        <span class="text-[17px] font-semibold tracking-tight">OweNest</span>
      </div>
      <template v-if="!compact">
        <div class="mt-7 flex items-baseline justify-between border-b border-ink pb-3">
          <p class="text-[40px] leading-none font-semibold tracking-[-0.045em]">{{ month }}</p>
          <span class="text-sm text-ink-3">örnek</span>
        </div>
        <dl class="grid grid-cols-3">
          <div v-for="t in totals" :key="t.label" class="py-3.5">
            <dt class="text-xs text-ink-2">{{ t.label }}</dt>
            <dd class="mt-0.5 text-[17px] font-semibold tracking-tight"><UiMoney :value="t.value" :tone="t.tone" /></dd>
          </div>
        </dl>
      </template>
    </header>

    <main class="flex flex-1 flex-col px-5 pt-7 pb-[max(1.5rem,env(safe-area-inset-bottom))]">
      <div class="mx-auto w-full max-w-sm">
        <h1 class="text-[26px] leading-tight font-semibold tracking-[-0.03em] text-balance text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="mt-2 text-[15px] text-ink-2">{{ subtitle }}</p>
        <div class="mt-7"><slot /></div>
      </div>
      <div v-if="$slots.footer" class="mx-auto mt-auto w-full max-w-sm pt-8"><slot name="footer" /></div>
    </main>
  </div>
</template>

<style scoped>
.statement {
  mask-image: linear-gradient(to bottom, #000 70%, transparent);
}
.statement li {
  animation: rise 700ms var(--ease-out-expo) both;
}
@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
}
</style>
