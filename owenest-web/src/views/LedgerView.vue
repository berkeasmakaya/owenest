<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, Plus, Trash2, WalletMinimal } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { formatDate, parseAmount } from '../lib/format'
import { useBreakpoint } from '../composables/useBreakpoint'
import { toast } from '../composables/useToast'
import PageHeader from '../components/PageHeader.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiInput from '../components/ui/UiInput.vue'
import UiMoney from '../components/ui/UiMoney.vue'
import UiOverlay from '../components/ui/UiOverlay.vue'
import UiSegmented from '../components/ui/UiSegmented.vue'

const { isDesktop } = useBreakpoint()
const month = ref(new Date().toISOString().slice(0, 7))
const items = ref([])
const summary = ref([])
const loaded = ref(false)
const showForm = ref(false)
const busy = ref(false)
const error = ref('')
const form = reactive({ kind: 'expense', amount: '', category: '', note: '' })
const kinds = [
  { value: 'expense', label: 'Gider' },
  { value: 'income', label: 'Gelir' },
]

const monthLabel = computed(() => new Intl.DateTimeFormat('tr-TR', { month: 'long', year: 'numeric' }).format(new Date(`${month.value}-01`)))
const tr = computed(() => summary.value.find((r) => r.currency === 'TRY') ?? { income: '0', expense: '0', net: '0' })

function shift(delta) {
  const d = new Date(`${month.value}-01`)
  d.setMonth(d.getMonth() + delta)
  month.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

async function load() {
  const q = `?month=${month.value}`
  ;[items.value, summary.value] = await Promise.all([
    api(`/ledger/transactions/${q}`).then((page) => page.results),
    api(`/ledger/transactions/summary/${q}`),
  ])
  loaded.value = true
}

function openForm() {
  Object.assign(form, { kind: 'expense', amount: '', category: '', note: '' })
  error.value = ''
  showForm.value = true
}

async function add() {
  const amount = parseAmount(form.amount)
  if (!amount) return (error.value = 'Geçerli bir tutar gir, örn. 250,00')
  busy.value = true
  try {
    const today = new Date()
    const inMonth = month.value === today.toISOString().slice(0, 7)
    await api('/ledger/transactions/', {
      method: 'POST',
      body: { ...form, amount, category: form.category.trim(), note: form.note.trim(), ...(inMonth ? {} : { date: `${month.value}-01` }) },
    })
    showForm.value = false
    toast('Kaydedildi', { tone: 'success' })
    await load()
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

async function remove(t) {
  await api(`/ledger/transactions/${t.id}/`, { method: 'DELETE' })
  toast('Silindi')
  await load()
}

watch(month, load)
onMounted(load)
</script>

<template>
  <PageHeader title="Cüzdan" subtitle="Sadece senin gördüğün gelir ve giderlerin.">
    <template #actions>
      <UiButton v-if="isDesktop" :icon="Plus" @click="openForm">Kayıt ekle</UiButton>
    </template>
  </PageHeader>

  <div class="space-y-6 px-4 pb-24 lg:max-w-4xl lg:px-10 lg:pb-12">
    <div class="flex items-center justify-between rounded-2xl border border-line bg-surface p-1.5 shadow-1">
      <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-xl text-ink-2 hover:bg-surface-2" aria-label="Önceki ay" @click="shift(-1)">
        <ChevronLeft class="size-5" aria-hidden="true" />
      </button>
      <p class="text-[15px] font-medium capitalize">{{ monthLabel }}</p>
      <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-xl text-ink-2 hover:bg-surface-2" aria-label="Sonraki ay" @click="shift(1)">
        <ChevronRight class="size-5" aria-hidden="true" />
      </button>
    </div>

    <section aria-label="Ay özeti" class="grid grid-cols-3 divide-x divide-line rounded-2xl border border-line bg-surface shadow-1">
      <div class="p-4"><p class="text-sm text-ink-2">Gelir</p><p class="mt-0.5 text-lg font-semibold lg:text-2xl"><UiMoney :value="tr.income" /></p></div>
      <div class="p-4"><p class="text-sm text-ink-2">Gider</p><p class="mt-0.5 text-lg font-semibold lg:text-2xl"><UiMoney :value="tr.expense" /></p></div>
      <div class="p-4"><p class="text-sm text-ink-2">Kalan</p><p class="mt-0.5 text-lg font-semibold lg:text-2xl"><UiMoney :value="tr.net" tone /></p></div>
    </section>

    <ul v-if="items.length" class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
      <li v-for="t in items" :key="t.id" class="flex items-center gap-3 px-4 py-3">
        <span class="w-12 shrink-0 text-center text-xs text-ink-3">{{ formatDate(t.date) }}</span>
        <span class="min-w-0 flex-1">
          <span class="block truncate font-medium">{{ t.category || (t.kind === 'income' ? 'Gelir' : 'Gider') }}</span>
          <span v-if="t.note" class="block truncate text-sm text-ink-3">{{ t.note }}</span>
        </span>
        <UiMoney :value="t.kind === 'income' ? t.amount : -t.amount" :currency="t.currency" tone sign class="font-semibold" />
        <button type="button" class="grid size-9 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg" aria-label="Kaydı sil" @click="remove(t)">
          <Trash2 class="size-4" aria-hidden="true" />
        </button>
      </li>
    </ul>
    <div v-else-if="loaded" class="rounded-2xl border border-dashed border-line bg-surface">
      <UiEmpty :icon="WalletMinimal" title="Bu ay kayıt yok" text="Maaşını, faturalarını ya da günlük harcamalarını ekleyerek ayını takip et.">
        <UiButton :icon="Plus" @click="openForm">Kayıt ekle</UiButton>
      </UiEmpty>
    </div>
  </div>

  <button
    v-if="!isDesktop"
    type="button"
    class="press fixed right-4 bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-20 flex h-14 cursor-pointer items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-brand-ink shadow-2"
    @click="openForm"
  >
    <Plus class="size-5" aria-hidden="true" />Kayıt
  </button>

  <UiOverlay v-model:open="showForm" title="Kayıt ekle">
    <form id="tx-form" class="space-y-4 pt-1" @submit.prevent="add">
      <UiSegmented v-model="form.kind" label="Tür" :options="kinds" />
      <UiInput v-model="form.amount" label="Tutar" inputmode="decimal" placeholder="0,00" suffix="TRY" required />
      <UiInput v-model="form.category" label="Kategori" placeholder="Örn. Maaş, Ulaşım" maxlength="40" />
      <UiInput v-model="form.note" label="Not" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" form="tx-form" block :loading="busy">Kaydet</UiButton>
    </template>
  </UiOverlay>
</template>
