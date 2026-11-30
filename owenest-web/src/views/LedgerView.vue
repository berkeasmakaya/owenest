<script setup>
import { onMounted, ref, watch } from 'vue'
import { api, errorText, formatMoney } from '../api'

const month = ref(new Date().toISOString().slice(0, 7))
const items = ref([])
const summary = ref({ income: '0', expense: '0', net: '0' })
const empty = { income: '0', expense: '0', net: '0' }
const form = ref({ kind: 'expense', amount: '', category: '', note: '' })
const error = ref('')

async function load() {
  const q = `?month=${month.value}`
  ;[items.value, summary.value] = await Promise.all([
    api(`/ledger/transactions/${q}`).then((page) => page.results),
    api(`/ledger/transactions/summary/${q}`).then((rows) => rows.find((r) => r.currency === 'TRY') ?? empty),
  ])
}

async function add() {
  error.value = ''
  try {
    await api('/ledger/transactions/', { method: 'POST', body: form.value })
    form.value = { ...form.value, amount: '', category: '', note: '' }
    await load()
  } catch (err) {
    error.value = errorText(err)
  }
}

async function remove(t) {
  await api(`/ledger/transactions/${t.id}/`, { method: 'DELETE' })
  await load()
}

watch(month, load)
onMounted(load)
</script>

<template>
  <main class="space-y-4 p-4">
    <header class="flex items-center justify-between pt-2">
      <h1 class="text-2xl font-bold">Cüzdanım</h1>
      <input v-model="month" type="month" class="input w-auto" />
    </header>

    <section class="grid grid-cols-3 gap-2 text-center">
      <div class="card p-3">
        <p class="text-xs text-slate-500">Gelir</p>
        <p class="font-semibold text-brand-700">{{ formatMoney(summary.income) }}</p>
      </div>
      <div class="card p-3">
        <p class="text-xs text-slate-500">Gider</p>
        <p class="font-semibold text-amber-600">{{ formatMoney(summary.expense) }}</p>
      </div>
      <div class="card p-3">
        <p class="text-xs text-slate-500">Kalan</p>
        <p class="font-semibold">{{ formatMoney(summary.net) }}</p>
      </div>
    </section>

    <form class="card space-y-3" @submit.prevent="add">
      <div class="grid grid-cols-2 gap-2">
        <button
          v-for="k in [{ v: 'expense', t: 'Gider' }, { v: 'income', t: 'Gelir' }]"
          :key="k.v"
          type="button"
          class="btn"
          :class="form.kind === k.v ? 'bg-brand-700 text-white' : 'bg-slate-100'"
          @click="form.kind = k.v"
        >
          {{ k.t }}
        </button>
      </div>
      <div class="grid grid-cols-2 gap-2">
        <input v-model="form.amount" class="input" inputmode="decimal" placeholder="Tutar" required />
        <input v-model="form.category" class="input" placeholder="Kategori" />
      </div>
      <input v-model="form.note" class="input" placeholder="Not (isteğe bağlı)" />
      <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
      <button class="btn-primary w-full">Ekle</button>
    </form>

    <div v-for="t in items" :key="t.id" class="card flex items-center gap-3">
      <div class="flex-1">
        <p class="font-medium">{{ t.category || (t.kind === 'income' ? 'Gelir' : 'Gider') }}</p>
        <p class="text-xs text-slate-500">{{ t.date }}<span v-if="t.note"> · {{ t.note }}</span></p>
      </div>
      <p class="font-semibold" :class="t.kind === 'income' ? 'text-brand-700' : 'text-amber-600'">
        {{ t.kind === 'income' ? '+' : '−' }}{{ formatMoney(t.amount) }}
      </p>
      <button class="text-slate-400" aria-label="Sil" @click="remove(t)">✕</button>
    </div>
  </main>
</template>
