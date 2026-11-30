<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { Copy, Plus, ReceiptText } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { formatDate, formatMoney, parseAmount } from '../lib/format'
import { useAuth } from '../stores/auth'
import { useNests } from '../stores/nests'
import { useBreakpoint } from '../composables/useBreakpoint'
import { confirm } from '../composables/useConfirm'
import { toast } from '../composables/useToast'
import PageHeader from '../components/PageHeader.vue'
import TransferCard from '../components/TransferCard.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiInput from '../components/ui/UiInput.vue'
import UiMoney from '../components/ui/UiMoney.vue'
import UiOverlay from '../components/ui/UiOverlay.vue'
import UiSelect from '../components/ui/UiSelect.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const props = defineProps({ id: { type: String, required: true } })
const auth = useAuth()
const nests = useNests()
const { isDesktop } = useBreakpoint()

const nest = ref(null)
const balances = ref(null)
const expenses = ref([])
const showForm = ref(false)
const busy = ref(false)
const error = ref('')
const categories = {
  rent: 'Kira', bill: 'Fatura', grocery: 'Market', food: 'Yemek', transport: 'Ulaşım',
  home: 'Ev eşyası', fun: 'Eğlence', travel: 'Seyahat', other: 'Diğer',
}
const categoryOptions = Object.entries(categories).map(([value, label]) => ({ value, label }))
const form = reactive({ title: '', amount: '', category: 'other', paid_by: null, participants: [] })

const myNet = computed(() => Number(balances.value?.members.find((m) => m.user.id === auth.user.id)?.net ?? 0))
const payerOptions = computed(() => (nest.value?.members ?? []).map((m) => ({ value: m.id, label: m.id === auth.user.id ? 'Ben' : m.label })))

async function load() {
  const base = `/nests/${props.id}`
  ;[nest.value, balances.value, expenses.value] = await Promise.all([
    api(`${base}/`),
    api(`${base}/balances/`),
    api(`${base}/expenses/`).then((page) => page.results),
  ])
  document.title = `${nest.value.name} · OweNest`
}

function openForm() {
  Object.assign(form, {
    title: '', amount: '', category: nest.value.kind === 'home' ? 'bill' : 'food',
    paid_by: auth.user.id, participants: nest.value.members.map((m) => m.id),
  })
  error.value = ''
  showForm.value = true
}

async function addExpense() {
  const amount = parseAmount(form.amount)
  if (!amount) return (error.value = 'Geçerli bir tutar gir, örn. 1.250,40')
  busy.value = true
  error.value = ''
  try {
    await api(`/nests/${props.id}/expenses/`, {
      method: 'POST',
      body: {
        title: form.title.trim(), amount, category: form.category,
        payers: [{ user: form.paid_by }], split: { method: 'equal', participants: form.participants },
      },
    })
    showForm.value = false
    toast('Harcama eklendi', { tone: 'success' })
    await Promise.all([load(), nests.load({ force: true })])
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

async function settle(t) {
  const ok = await confirm({
    title: 'Ödeme kaydedilsin mi?',
    body: `${t.from.label} → ${t.to.label}: ${formatMoney(t.amount, balances.value.currency)}`,
    action: 'Kaydet',
  })
  if (!ok) return
  try {
    await api(`/nests/${props.id}/settlements/`, { method: 'POST', body: { from_user: t.from.id, to_user: t.to.id, amount: t.amount } })
    toast('Ödeme kaydedildi', { tone: 'success' })
    await Promise.all([load(), nests.load({ force: true })])
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}

async function copyInvite() {
  await navigator.clipboard.writeText(nest.value.invite_code).catch(() => {})
  toast('Davet kodu kopyalandı')
}

watch(() => props.id, load)
onMounted(load)
</script>

<template>
  <template v-if="nest">
    <PageHeader :title="nest.name" :subtitle="`${nest.members.length} kişi · ${nest.currency}`" back="/">
      <template #actions>
        <UiButton variant="secondary" :size="isDesktop ? 'md' : 'sm'" :icon="Copy" @click="copyInvite">Davet kodu</UiButton>
        <UiButton v-if="isDesktop" :icon="Plus" @click="openForm">Harcama ekle</UiButton>
      </template>
    </PageHeader>

    <div class="grid gap-6 px-4 pb-24 lg:grid-cols-[minmax(0,1fr)_24rem] lg:gap-8 lg:px-10 lg:pb-12">
      <aside class="space-y-3 lg:order-2">
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <p class="text-sm text-ink-2">Bu gruptaki durumun</p>
          <p class="mt-1 text-[32px] leading-tight font-semibold tracking-tight">
            <UiMoney :value="myNet" :currency="nest.currency" tone abs />
          </p>
          <p class="text-sm text-ink-2">{{ myNet > 0 ? 'alacağın var' : myNet < 0 ? 'borcun var' : 'hesaplar kapalı' }}</p>
        </section>
        <TransferCard
          v-for="(t, i) in balances.transfers"
          :key="i"
          :transfer="t"
          :me-id="auth.user.id"
          :currency="nest.currency"
          @settle="settle"
        />
      </aside>

      <section class="lg:order-1">
        <h2 class="mb-3 text-[15px] font-semibold">Harcamalar</h2>
        <ul v-if="expenses.length" class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
          <li v-for="e in expenses" :key="e.id" class="flex items-center gap-3 px-4 py-3.5">
            <span class="w-12 shrink-0 text-center text-xs leading-tight text-ink-3">{{ formatDate(e.date) }}</span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ e.title }}</span>
              <span class="block truncate text-sm text-ink-3">
                {{ categories[e.category] }} · {{ e.payers.map((p) => (p.user.id === auth.user.id ? 'Sen' : p.user.label)).join(', ') }} ödedi
              </span>
            </span>
            <UiMoney :value="e.amount" :currency="nest.currency" class="font-semibold" />
          </li>
        </ul>
        <div v-else class="rounded-2xl border border-dashed border-line bg-surface">
          <UiEmpty :icon="ReceiptText" title="Henüz harcama yok" text="Kira, fatura ya da market: ilk harcamayı ekle, gerisini OweNest hesaplasın.">
            <UiButton :icon="Plus" @click="openForm">Harcama ekle</UiButton>
          </UiEmpty>
        </div>
      </section>
    </div>

    <button
      v-if="!isDesktop"
      type="button"
      class="press fixed right-4 bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-20 flex h-14 cursor-pointer items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-brand-ink shadow-2"
      @click="openForm"
    >
      <Plus class="size-5" aria-hidden="true" />Harcama
    </button>

    <UiOverlay v-model:open="showForm" title="Harcama ekle" description="Şimdilik eşit bölüşme; diğer yöntemler yakında.">
      <form id="expense-form" class="space-y-4 pt-1" @submit.prevent="addExpense">
        <UiInput v-model="form.title" label="Ne için?" placeholder="Örn. Kasım elektrik" maxlength="120" required />
        <div class="grid grid-cols-2 gap-3">
          <UiInput v-model="form.amount" label="Tutar" inputmode="decimal" placeholder="0,00" :suffix="nest.currency" required />
          <UiSelect v-model="form.category" label="Kategori" :options="categoryOptions" />
        </div>
        <UiSelect v-model="form.paid_by" label="Kim ödedi?" :options="payerOptions" />
        <fieldset>
          <legend class="mb-1.5 text-sm font-medium text-ink-2">Kimler arasında bölünsün?</legend>
          <div class="flex flex-wrap gap-2">
            <label
              v-for="m in nest.members"
              :key="m.id"
              class="flex h-10 cursor-pointer items-center rounded-xl border px-3.5 text-[15px] transition-colors has-checked:border-brand has-checked:bg-brand-soft has-checked:text-brand"
              :class="'border-line text-ink-2 has-focus-visible:ring-2 has-focus-visible:ring-brand'"
            >
              <input v-model="form.participants" type="checkbox" :value="m.id" class="sr-only" />
              {{ m.id === auth.user.id ? 'Ben' : m.label }}
            </label>
          </div>
        </fieldset>
        <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
      </form>
      <template #footer>
        <UiButton type="submit" form="expense-form" block :loading="busy" :disabled="!form.participants.length || !form.title.trim()">Kaydet</UiButton>
      </template>
    </UiOverlay>
  </template>

  <div v-else class="space-y-4 p-4 lg:p-10">
    <UiSkeleton class="h-10 w-56" />
    <UiSkeleton class="h-32" />
    <UiSkeleton class="h-64" />
  </div>
</template>
