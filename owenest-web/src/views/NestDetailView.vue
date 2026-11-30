<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, errorText, formatMoney } from '../api'
import { useAuth } from '../stores/auth'
import TransferCard from '../components/TransferCard.vue'

const props = defineProps({ id: { type: String, required: true } })
const auth = useAuth()

const nest = ref(null)
const balances = ref(null)
const expenses = ref([])
const showForm = ref(false)
const error = ref('')
const categories = { rent: 'Kira', bill: 'Fatura', grocery: 'Market', food: 'Yemek', transport: 'Ulaşım', other: 'Diğer' }

const emptyForm = () => ({
  title: '',
  amount: '',
  category: nest.value?.kind === 'home' ? 'bill' : 'food',
  paid_by: auth.user.id,
  split_between: nest.value?.members.map((m) => m.id) ?? [],
})
const form = ref(emptyForm())

const myNet = computed(() => balances.value?.members.find((m) => m.user.id === auth.user.id)?.net ?? '0')

async function load() {
  const base = `/nests/${props.id}`
  ;[nest.value, balances.value, expenses.value] = await Promise.all([
    api(`${base}/`),
    api(`${base}/balances/`),
    api(`${base}/expenses/`).then((page) => page.results),
  ])
}

async function addExpense() {
  error.value = ''
  try {
    const { title, amount, category, paid_by, split_between } = form.value
    await api(`/nests/${props.id}/expenses/`, {
      method: 'POST',
      body: { title, amount, category, payers: [{ user: paid_by }], split: { method: 'equal', participants: split_between } },
    })
    showForm.value = false
    await load()
    form.value = emptyForm()
  } catch (err) {
    error.value = errorText(err)
  }
}

async function settle(t) {
  if (!confirm(`${t.from.label} → ${t.to.label}: ${formatMoney(t.amount, balances.value.currency)} ödendi olarak işaretlensin mi?`)) return
  await api(`/nests/${props.id}/settlements/`, {
    method: 'POST',
    body: { from_user: t.from.id, to_user: t.to.id, amount: t.amount },
  })
  await load()
}

async function removeExpense(e) {
  if (!confirm(`"${e.title}" silinsin mi?`)) return
  await api(`/nests/${props.id}/expenses/${e.id}/`, { method: 'DELETE' })
  await load()
}

function openForm() {
  form.value = emptyForm()
  showForm.value = !showForm.value
}

onMounted(load)
</script>

<template>
  <main v-if="nest" class="space-y-5 p-4">
    <header class="pt-2">
      <RouterLink to="/" class="text-sm text-brand-700">‹ Gruplar</RouterLink>
      <h1 class="text-2xl font-bold">{{ nest.name }}</h1>
      <p class="text-sm text-slate-500">
        Davet kodu: <span class="font-mono font-semibold text-slate-700">{{ nest.invite_code }}</span>
      </p>
    </header>

    <section class="card text-center">
      <p class="text-sm text-slate-500">Bu gruptaki durumun</p>
      <p class="text-3xl font-bold" :class="+myNet < 0 ? 'text-amber-600' : +myNet > 0 ? 'text-brand-700' : ''">
        {{ formatMoney(Math.abs(myNet), balances.currency) }}
      </p>
      <p class="text-sm text-slate-500">
        {{ +myNet < 0 ? 'borçlusun' : +myNet > 0 ? 'alacaklısın' : 'hesaplar kapalı 🎉' }}
      </p>
    </section>

    <section v-if="balances.transfers.length" class="space-y-2">
      <h2 class="font-semibold">Ödemeler</h2>
      <TransferCard
        v-for="(t, i) in balances.transfers"
        :key="i"
        :transfer="t"
        :me-id="auth.user.id"
        :currency="balances.currency"
        @settle="settle"
      />
    </section>

    <section class="space-y-2">
      <div class="flex items-center justify-between">
        <h2 class="font-semibold">Harcamalar</h2>
        <button class="btn-primary text-sm" @click="openForm">+ Harcama</button>
      </div>

      <form v-if="showForm" class="card space-y-3" @submit.prevent="addExpense">
        <input v-model="form.title" class="input" placeholder="Ne için? (Örn. Kasım elektrik)" required />
        <div class="grid grid-cols-2 gap-2">
          <input v-model="form.amount" class="input" inputmode="decimal" placeholder="Tutar" required />
          <select v-model="form.category" class="input">
            <option v-for="(t, v) in categories" :key="v" :value="v">{{ t }}</option>
          </select>
        </div>
        <div>
          <label class="label">Kim ödedi?</label>
          <select v-model="form.paid_by" class="input">
            <option v-for="m in nest.members" :key="m.id" :value="m.id">{{ m.label }}</option>
          </select>
        </div>
        <div>
          <label class="label">Kimler arasında eşit bölünsün?</label>
          <div class="flex flex-wrap gap-2">
            <label v-for="m in nest.members" :key="m.id" class="btn-ghost cursor-pointer text-sm has-checked:bg-brand-100 has-checked:text-brand-800">
              <input v-model="form.split_between" type="checkbox" :value="m.id" class="sr-only" />
              {{ m.label }}
            </label>
          </div>
        </div>
        <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
        <button class="btn-primary w-full" :disabled="!form.split_between.length">Kaydet</button>
      </form>

      <div v-for="e in expenses" :key="e.id" class="card flex items-center gap-3">
        <div class="flex-1">
          <p class="font-medium">{{ e.title }}</p>
          <p class="text-xs text-slate-500">
            {{ categories[e.category] }} · {{ e.payers.map((p) => p.user.label).join(', ') }} ödedi · {{ e.date }}
          </p>
        </div>
        <p class="font-semibold">{{ formatMoney(e.amount, nest.currency) }}</p>
        <button class="text-slate-400" aria-label="Sil" @click="removeExpense(e)">✕</button>
      </div>
      <p v-if="!expenses.length" class="text-center text-sm text-slate-500">Henüz harcama yok.</p>
    </section>
  </main>
</template>
