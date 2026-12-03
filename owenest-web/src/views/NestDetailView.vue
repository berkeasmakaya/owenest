<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { CloudOff, Plus, ReceiptText, Settings, UserPlus } from '@lucide/vue'
import { api, errorText, nextPath } from '../lib/api'
import { onSync } from '../lib/sync'
import { confirm } from '../composables/useConfirm'
import { categories } from '../lib/categories'
import { useAuth } from '../stores/auth'
import { useNests } from '../stores/nests'
import { useBreakpoint } from '../composables/useBreakpoint'
import { toast } from '../composables/useToast'
import PageHeader from '../components/PageHeader.vue'
import TransferCard from '../components/TransferCard.vue'
import ActivityFeed from '../components/nest/ActivityFeed.vue'
import ExpenseComposer from '../components/nest/ExpenseComposer.vue'
import ExpenseDetail from '../components/nest/ExpenseDetail.vue'
import ExpenseRows from '../components/nest/ExpenseRows.vue'
import InvitePanel from '../components/nest/InvitePanel.vue'
import MembersPanel from '../components/nest/MembersPanel.vue'
import NestSettingsOverlay from '../components/nest/NestSettingsOverlay.vue'
import RecurringList from '../components/nest/RecurringList.vue'
import OpenItems from '../components/nest/OpenItems.vue'
import SettleOverlay from '../components/nest/SettleOverlay.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiIconButton from '../components/ui/UiIconButton.vue'
import UiMoney from '../components/ui/UiMoney.vue'
import UiOverlay from '../components/ui/UiOverlay.vue'
import UiSegmented from '../components/ui/UiSegmented.vue'
import UiSelect from '../components/ui/UiSelect.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const props = defineProps({ id: { type: String, required: true } })
const auth = useAuth()
const nests = useNests()
const { isDesktop } = useBreakpoint()
const me = computed(() => auth.user.id)

const nest = ref(null)
const balances = ref(null)
const expenses = ref([])
const payments = ref([])
const next = ref(null)
const loadError = ref('')
const category = ref('')
const tab = ref('expenses')
const activity = ref(null)
const recurring = ref(null)
const openItems = ref(null)

const composer = ref({ open: false, expense: null })
const detail = ref({ open: false, expense: null })
const settle = ref({ open: false, transfer: null })
const showMembers = ref(false)
const showSettings = ref(false)

const myNet = computed(() => Number(balances.value?.members.find((m) => m.user.id === me.value)?.net ?? 0))
const myTransfers = computed(() => (balances.value?.transfers ?? []).filter((t) => t.from.id === me.value || t.to.id === me.value))
const otherTransfers = computed(() => (balances.value?.transfers ?? []).filter((t) => t.from.id !== me.value && t.to.id !== me.value))
const isOwner = computed(() => nest.value?.owner_id === me.value)
const tabs = [
  { value: 'expenses', label: 'Harcama ve ödemeler' },
  { value: 'activity', label: 'Aktivite' },
]
const until = computed(() => (next.value ? (expenses.value.at(-1)?.date ?? null) : null))
const categoryOptions = [{ value: '', label: 'Tüm kategoriler' }, ...categories.map((c) => ({ value: c.value, label: c.label }))]

const base = () => `/nests/${props.id}`
async function loadExpenses() {
  const q = category.value ? `?category=${category.value}` : ''
  const [page, pays] = await Promise.all([
    api(`${base()}/expenses/${q}`),
    category.value ? null : api(`${base()}/settlements/`).catch(() => null),
  ])
  expenses.value = page.results
  payments.value = pays?.results ?? []
  next.value = nextPath(page.next)
}
async function loadMore() {
  const page = await api(next.value)
  expenses.value.push(...page.results)
  next.value = nextPath(page.next)
}
async function load() {
  try {
    ;[nest.value, balances.value] = await Promise.all([api(`${base()}/`), api(`${base()}/balances/`), loadExpenses()])
    document.title = `${nest.value.name} · OweNest`
    loadError.value = ''
  } catch (err) {
    loadError.value = errorText(err)
  }
}
async function openPayment(p) {
  const mine = p.created_by?.id === me.value || isOwner.value
  const from = p.from_user.id === me.value ? 'Sen' : p.from_user.label
  const to = p.to_user.id === me.value ? 'sana' : p.to_user.label
  const body = [`${from} → ${to}`, p.note].filter(Boolean).join(' · ')
  if (!mine) return toast(`${body}. Bu kaydı sadece ekleyen kişi ya da grup sahibi geri alabilir.`)
  const ok = await confirm({ title: 'Ödeme geri alınsın mı?', body: `${body}. Borçlar ödemeden önceki haline döner.`, action: 'Geri al', danger: true })
  if (!ok) return
  try {
    await api(`${base()}/settlements/${p.id}/`, { method: 'DELETE' })
    toast('Ödeme geri alındı')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
async function refresh() {
  await Promise.all([load(), nests.load({ force: true }).catch(() => {})])
  activity.value?.refresh()
  recurring.value?.load()
  openItems.value?.load()
}

async function remind(t) {
  try {
    await api(`${base()}/remind/`, { method: 'POST', body: { user: t.from.id } })
    toast(`${t.from.label} kişisine hatırlatma gönderildi`, { tone: 'success' })
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}

function newExpense() {
  composer.value = { open: true, expense: null }
}
function openExpense(e) {
  detail.value = { open: true, expense: e }
}
function editExpense(e) {
  detail.value.open = false
  composer.value = { open: true, expense: e }
}
function openSettle(t) {
  settle.value = { open: true, transfer: t }
}

function onKey(e) {
  const typing = /input|textarea|select/i.test(document.activeElement?.tagName ?? '')
  if (isDesktop.value && !typing && !document.querySelector('dialog[open]') && e.key.toLowerCase() === 'n' && !e.metaKey && !e.ctrlKey) {
    e.preventDefault()
    newExpense()
  }
}

watch(() => props.id, () => {
  nest.value = null
  load()
})
watch(category, loadExpenses)
onSync(refresh)
onMounted(() => {
  load()
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div v-if="loadError && !nest" class="grid min-h-[60dvh] place-items-center px-4">
    <UiEmpty :icon="CloudOff" title="Grup açılamadı" :text="loadError">
      <UiButton variant="secondary" @click="load">Tekrar dene</UiButton>
      <UiButton to="/">Gruplara dön</UiButton>
    </UiEmpty>
  </div>

  <template v-else-if="nest">
    <PageHeader :title="nest.name" :subtitle="`${nest.members.length} kişi · ${nest.currency}`" back="/">
      <template #actions>
        <template v-if="isDesktop">
          <UiButton variant="secondary" :icon="UserPlus" @click="showMembers = true">Davet et</UiButton>
          <UiIconButton v-if="isOwner" :icon="Settings" label="Grup ayarları" @click="showSettings = true" />
          <UiButton :icon="Plus" title="Kısayol: N" @click="newExpense">Harcama ekle</UiButton>
        </template>
        <template v-else>
          <UiIconButton :icon="UserPlus" label="Üyeler ve davet" @click="showMembers = true" />
          <UiIconButton v-if="isOwner" :icon="Settings" label="Grup ayarları" @click="showSettings = true" />
        </template>
      </template>
    </PageHeader>

    <div class="px-4 pb-28 lg:grid lg:grid-cols-[minmax(0,1fr)_23rem] lg:items-start lg:gap-8 lg:px-10 lg:pb-12">
      <!-- Status: first on mobile, right column on desktop -->
      <aside class="space-y-4 lg:sticky lg:top-6 lg:order-2">
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <p class="text-sm text-ink-2">Bu grupta</p>
          <p v-if="myNet" class="mt-1 text-[30px] leading-9 font-semibold tracking-tight">
            <UiMoney :value="myNet" :currency="nest.currency" tone abs />
            <span class="ml-2 text-lg font-medium text-ink-2">{{ myNet > 0 ? 'alacaklısın' : 'borçlusun' }}</span>
          </p>
          <p v-else class="mt-1 text-[17px] font-medium text-ink">Açık borcun ya da alacağın yok.</p>
        </section>

        <div class="space-y-3">
          <TransferCard v-for="(t, i) in myTransfers" :key="`m${i}`" :transfer="t" :me-id="me" :currency="nest.currency" @settle="openSettle" @remind="remind" />
          <OpenItems ref="openItems" :nest-id="nest.id" />
          <template v-if="otherTransfers.length">
            <h2 class="px-1 pt-2 text-sm font-medium text-ink-2">Diğer üyeler arasında</h2>
            <TransferCard v-for="(t, i) in otherTransfers" :key="`o${i}`" :transfer="t" :me-id="me" :currency="nest.currency" />
          </template>
          <section v-if="isDesktop" class="rounded-2xl border border-line bg-surface px-4 pt-3 pb-2 shadow-1">
            <h2 class="text-sm font-medium text-ink-2">Üyeler</h2>
            <MembersPanel :nest="nest" :balances="balances" :me-id="me" @changed="refresh" />
          </section>
        </div>
      </aside>

      <main class="mt-6 lg:order-1 lg:mt-0">
        <UiSegmented v-if="!isDesktop" v-model="tab" label="Bölüm" :options="tabs" class="mb-5" />
        <div v-else class="mb-4 flex items-center justify-between gap-4">
          <UiSegmented v-model="tab" label="Bölüm" :options="tabs" class="w-96" />
          <UiSelect v-if="tab !== 'activity'" v-model="category" label="Kategori" :options="categoryOptions" class="w-52 [&_label]:sr-only" />
        </div>

        <template v-if="tab === 'expenses'">
          <RecurringList ref="recurring" :nest="nest" :me-id="me" />
          <ExpenseRows v-if="expenses.length || payments.length" :expenses="expenses" :payments="payments" :until="until" :nest="nest" :me-id="me" @open="openExpense" @payment="openPayment" />
          <div v-else class="rounded-2xl border border-dashed border-line bg-surface">
            <UiEmpty
              :icon="ReceiptText"
              :title="category ? 'Bu kategoride harcama yok' : 'Henüz harcama yok'"
              :text="category ? 'Başka bir kategori seç.' : 'Kira, fatura, market fişi: ilk harcamayı ekle; kimin ne borçlu olduğunu OweNest hesaplasın.'"
            >
              <UiButton v-if="!category" :icon="Plus" @click="newExpense">Harcama ekle</UiButton>
            </UiEmpty>
          </div>
          <UiButton v-if="next" variant="secondary" block class="mt-4" @click="loadMore">Daha fazla göster</UiButton>
        </template>

        <ActivityFeed v-else-if="tab === 'activity'" ref="activity" :nest="nest" :me-id="me" />
      </main>
    </div>

    <button
      v-if="!isDesktop"
      type="button"
      class="press fixed right-4 bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-20 flex h-14 cursor-pointer items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-brand-ink shadow-2"
      @click="newExpense"
    >
      <Plus class="size-5" aria-hidden="true" />Harcama
    </button>

    <ExpenseComposer v-model:open="composer.open" :nest="nest" :me-id="me" :expense="composer.expense" />
    <ExpenseDetail v-model:open="detail.open" :nest="nest" :me-id="me" :expense="detail.expense" @edit="editExpense" />
    <SettleOverlay v-model:open="settle.open" :nest="nest" :me-id="me" :transfer="settle.transfer" />
    <NestSettingsOverlay v-if="isOwner" v-model:open="showSettings" :nest="nest" @saved="refresh" />
    <UiOverlay v-model:open="showMembers" title="Üyeler ve davet" description="Linki paylaş; açan kişi giriş yapınca gruba katılır.">
      <div class="space-y-6 pt-1">
        <InvitePanel :nest="nest" :is-owner="isOwner" @rotated="(code) => (nest.invite_code = code)" />
        <MembersPanel :nest="nest" :balances="balances" :me-id="me" @changed="refresh" />
      </div>
    </UiOverlay>
  </template>

  <div v-else class="space-y-4 p-4 lg:p-10">
    <UiSkeleton class="h-10 w-56" />
    <UiSkeleton class="h-32" />
    <UiSkeleton class="h-64" />
  </div>
</template>
