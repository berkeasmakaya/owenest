<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { ChevronDown, Minus, Plus, Trash2 } from '@lucide/vue'
import { api, errorText, newIdempotencyKey } from '../../lib/api'
import { categories } from '../../lib/categories'
import { formatMoney, parseAmount } from '../../lib/format'
import { previewSplit, toCents } from '../../lib/split'
import { toast } from '../../composables/useToast'
import UiAvatar from '../ui/UiAvatar.vue'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'
import UiSegmented from '../ui/UiSegmented.vue'
import UiSwitch from '../ui/UiSwitch.vue'
import MemberChip from './MemberChip.vue'

const formId = useId()

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
  expense: { type: Object, default: null },
})
const emit = defineEmits(['saved'])

const methods = [
  { value: 'equal', label: 'Eşit' },
  { value: 'exact', label: 'Tutar' },
  { value: 'percent', label: 'Yüzde' },
  { value: 'shares', label: 'Pay' },
  { value: 'itemized', label: 'Kalem' },
]
const hints = {
  equal: 'Seçilen kişiler arasında eşit bölünür.',
  exact: 'Herkesin payını tutar olarak gir.',
  percent: 'Herkesin payını yüzde olarak gir; toplam 100 olmalı.',
  shares: 'Örn. 2 gece kalan 2, 1 gece kalan 1 pay alır.',
  itemized: 'Fişteki her kalemi kimlerin paylaştığını seç.',
}

const today = () => new Date().toLocaleDateString('sv-SE')
const blank = () => ({
  title: '',
  amount: '',
  category: props.nest.kind === 'home' ? 'bill' : 'food',
  date: today(),
  note: '',
  showNote: false,
  repeat: false,
  multiPayer: false,
  payer: props.meId,
  payerAmounts: {},
  method: 'equal',
  participants: props.nest.members.map((m) => m.id),
  entries: {},
  items: [{ name: '', amount: '', participants: props.nest.members.map((m) => m.id) }],
})
const form = reactive(blank())
const error = ref('')
const busy = ref(false)
let idemKey = newIdempotencyKey()

const trimDecimal = (v) => ((v ?? null) === null ? '' : String(Number(v)).replace('.', ','))
const moneyText = (v) => String(v).replace('.', ',')

function fill(expense) {
  Object.assign(form, blank())
  if (!expense) return
  const ids = (rows) => rows.map((r) => r.user.id)
  Object.assign(form, {
    title: expense.title,
    amount: moneyText(expense.amount),
    category: expense.category,
    date: expense.date,
    note: expense.note,
    showNote: !!expense.note,
    method: expense.split_method,
    multiPayer: expense.payers.length > 1,
    payer: expense.payers[0]?.user.id ?? props.meId,
    payerAmounts: Object.fromEntries(expense.payers.map((p) => [p.user.id, moneyText(p.amount)])),
    participants: ids(expense.shares),
    entries: Object.fromEntries(expense.shares.map((s) => [s.user.id, (s.value ?? null) === null ? '' : trimDecimal(s.value)])),
    items: expense.items.length
      ? expense.items.map((i) => ({ name: i.name, amount: moneyText(i.amount), participants: [...i.participants] }))
      : blank().items,
  })
}

watch(open, (value) => {
  if (!value) return
  fill(props.expense)
  error.value = ''
  idemKey = newIdempotencyKey()
})

// People who can appear: current members plus anyone already on this expense.
const people = computed(() => {
  const list = [...props.nest.members]
  for (const row of [...(props.expense?.payers ?? []), ...(props.expense?.shares ?? [])]) {
    if (!list.some((m) => m.id === row.user.id)) list.push(row.user)
  }
  return list
})
const nameOf = (id) => (id === props.meId ? 'Sen' : (people.value.find((m) => m.id === id)?.label ?? '?'))

const preview = computed(() => previewSplit(form))
const repeatDay = computed(() => Number(form.date?.slice(8, 10)) || 1)
const total = computed(() => preview.value.total ?? null)
const payerCheck = computed(() => {
  if (!form.multiPayer || total.value === null) return { ok: true }
  let sum = 0
  for (const text of Object.values(form.payerAmounts)) {
    if (!String(text).trim()) continue
    const c = toCents(text)
    if (c === null) return { ok: false, message: 'Ödenen tutarları kontrol et.' }
    sum += c
  }
  const diff = total.value - sum
  if (!diff) return { ok: true, remaining: 0 }
  return { ok: false, remaining: diff, message: diff > 0 ? `${formatMoney(diff / 100, props.nest.currency)} kimin ödediği belirsiz.` : `Ödenenler ${formatMoney(-diff / 100, props.nest.currency)} fazla.` }
})
const canSave = computed(() => form.title.trim() && !preview.value.error && payerCheck.value.ok && !busy.value)

function toggle(list, id) {
  const i = list.indexOf(id)
  if (i === -1) list.push(id)
  else list.splice(i, 1)
}
function setMethod(method) {
  form.method = method
  if (method === 'shares') for (const m of props.nest.members) form.entries[m.id] ||= '1'
  if (method === 'percent' || method === 'exact') form.entries = {}
}
function step(id, delta) {
  const now = Number(String(form.entries[id] || '0').replace(',', '.')) || 0
  form.entries[id] = String(Math.max(0, now + delta)).replace('.', ',')
}
function splitEvenly() {
  if (form.method === 'percent') {
    const n = people.value.length
    const base = Math.floor(10000 / n) / 100
    people.value.forEach((m, i) => (form.entries[m.id] = String(i === 0 ? +(100 - base * (n - 1)).toFixed(2) : base).replace('.', ',')))
  }
}

function payload() {
  const decimal = (text) => String(text).trim().replace(/\./g, '').replace(',', '.')
  const body = {
    title: form.title.trim(),
    category: form.category,
    date: form.date,
    note: form.showNote ? form.note.trim() : '',
    payers: form.multiPayer
      ? Object.entries(form.payerAmounts)
          .filter(([, t]) => toCents(t))
          .map(([user, t]) => ({ user: Number(user), amount: parseAmount(t) }))
      : [{ user: form.payer }],
    split: { method: form.method },
  }
  if (form.method !== 'itemized') body.amount = parseAmount(form.amount)
  if (form.method === 'equal') body.split.participants = [...form.participants]
  else if (form.method === 'itemized') {
    body.split.items = form.items.map((i) => ({ name: i.name.trim() || 'Kalem', amount: parseAmount(i.amount), participants: [...i.participants] }))
  } else {
    body.split.entries = Object.entries(form.entries)
      .filter(([, t]) => String(t).trim())
      .map(([user, t]) => ({ user: Number(user), value: form.method === 'exact' ? parseAmount(t) : decimal(t) }))
  }
  if (props.expense) body.version = props.expense.version
  return body
}

async function save() {
  if (!canSave.value) return
  // iOS date pickers ignore max.
  if (form.date > today()) return (error.value = 'İleri tarihli harcama eklenemez.')
  busy.value = true
  error.value = ''
  const base = `/nests/${props.nest.id}/expenses/`
  try {
    const saved = props.expense
      ? await api(`${base}${props.expense.id}/`, { method: 'PUT', body: payload() })
      : await api(base, { method: 'POST', body: payload(), headers: { 'Idempotency-Key': idemKey } })
    if (!props.expense && form.repeat) {
      const { title, date, ...template } = payload()
      await api(`/nests/${props.nest.id}/recurring/`, {
        method: 'POST',
        body: { title, template, day_of_month: repeatDay.value },
      }).catch((err) => toast(`Harcama eklendi ama tekrar kurulamadı: ${errorText(err)}`, { tone: 'error' }))
    }
    open.value = false
    toast(props.expense ? 'Harcama güncellendi' : form.repeat ? 'Harcama eklendi, her ay tekrarlanacak' : 'Harcama eklendi', { tone: 'success' })
    emit('saved', saved)
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="expense ? 'Harcamayı düzenle' : 'Harcama ekle'" width="40rem">
    <form :id="formId" class="space-y-6 pt-1" novalidate @submit.prevent="save">
      <!-- Basics -->
      <div class="space-y-4">
        <UiInput v-model="form.title" label="Ne için?" placeholder="Örn. Kasım elektrik" maxlength="120" required />
        <div class="grid grid-cols-[minmax(0,1fr)_10rem] gap-3">
          <UiInput
            v-if="form.method !== 'itemized'"
            v-model="form.amount"
            label="Tutar"
            inputmode="decimal"
            placeholder="0,00"
            :suffix="nest.currency"
            class="text-lg font-semibold"
            :error="form.amount && total === null ? 'Geçerli bir tutar gir, örn. 1.250,50' : ''"
          />
          <div v-else>
            <p class="mb-1.5 text-sm font-medium text-ink-2">Tutar</p>
            <p class="flex h-11 items-center rounded-xl bg-surface-2 px-3.5 text-lg font-semibold">
              <span class="tabular">{{ formatMoney((total ?? 0) / 100, nest.currency) }}</span>
              <span class="ml-2 text-sm font-normal text-ink-3">kalemlerden</span>
            </p>
          </div>
          <UiInput v-model="form.date" label="Tarih" type="date" :max="today()" />
        </div>
        <div>
          <p class="mb-1.5 text-sm font-medium text-ink-2">Kategori</p>
          <div class="-mx-5 flex gap-2 overflow-x-auto px-5 pb-1 lg:mx-0 lg:flex-wrap lg:px-0" role="radiogroup" aria-label="Kategori">
            <button
              v-for="c in categories"
              :key="c.value"
              type="button"
              role="radio"
              :aria-checked="form.category === c.value"
              class="press flex h-10 shrink-0 cursor-pointer items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors"
              :class="form.category === c.value ? 'border-brand bg-brand-soft text-ink' : 'border-line text-ink-2 hover:border-ink-3'"
              @click="form.category = c.value"
            >
              <component :is="c.icon" class="size-4" aria-hidden="true" />{{ c.label }}
            </button>
          </div>
        </div>
      </div>

      <!-- Payers -->
      <section class="space-y-3">
        <div class="flex items-center justify-between">
          <h3 class="text-[15px] font-semibold">Kim ödedi?</h3>
          <button type="button" class="cursor-pointer text-sm font-medium text-brand underline" @click="form.multiPayer = !form.multiPayer">
            {{ form.multiPayer ? 'Tek kişi ödedi' : 'Birden fazla kişi ödedi' }}
          </button>
        </div>
        <div v-if="!form.multiPayer" class="flex flex-wrap gap-2" role="radiogroup" aria-label="Ödeyen">
          <button
            v-for="m in people"
            :key="m.id"
            type="button"
            role="radio"
            :aria-checked="form.payer === m.id"
            class="press flex h-11 cursor-pointer items-center gap-2 rounded-full border pr-3.5 pl-1.5 text-[15px] transition-colors"
            :class="form.payer === m.id ? 'border-brand bg-brand-soft text-ink' : 'border-line text-ink-2 hover:border-ink-3'"
            @click="form.payer = m.id"
          >
            <UiAvatar :name="m.label" :seed="m.id" size="sm" />{{ nameOf(m.id) }}
          </button>
        </div>
        <div v-else class="divide-y divide-line rounded-xl border border-line">
          <label v-for="m in people" :key="m.id" class="flex items-center gap-3 px-3 py-2">
            <UiAvatar :name="m.label" :seed="m.id" size="sm" />
            <span class="flex-1 text-[15px]">{{ nameOf(m.id) }}</span>
            <input
              v-model="form.payerAmounts[m.id]"
              inputmode="decimal"
              placeholder="0,00"
              :aria-label="`${nameOf(m.id)} ödediği tutar`"
              class="tabular h-10 w-32 rounded-lg border border-line bg-surface px-3 text-right outline-none focus:border-brand focus:ring-3 focus:ring-brand-soft"
            />
          </label>
          <p v-if="!payerCheck.ok && total" class="px-3 py-2 text-sm text-neg">{{ payerCheck.message }}</p>
        </div>
      </section>

      <!-- Split -->
      <section class="space-y-3">
        <h3 class="text-[15px] font-semibold">Nasıl bölünsün?</h3>
        <UiSegmented :model-value="form.method" label="Bölüştürme yöntemi" :options="methods" @update:model-value="setMethod" />
        <p class="text-sm text-ink-2">{{ hints[form.method] }}</p>

        <div v-if="form.method === 'equal'" class="flex flex-wrap gap-2">
          <MemberChip
            v-for="m in people"
            :key="m.id"
            :member="m"
            :label="nameOf(m.id)"
            :selected="form.participants.includes(m.id)"
            @toggle="toggle(form.participants, m.id)"
          />
        </div>

        <div v-else-if="form.method !== 'itemized'" class="divide-y divide-line rounded-xl border border-line">
          <div v-for="m in people" :key="m.id" class="flex items-center gap-3 px-3 py-2">
            <UiAvatar :name="m.label" :seed="m.id" size="sm" />
            <span class="min-w-0 flex-1 truncate text-[15px]">{{ nameOf(m.id) }}</span>
            <span v-if="form.method !== 'exact' && preview.shares?.[m.id] != null" class="tabular text-sm text-ink-3">
              {{ formatMoney(preview.shares[m.id] / 100, nest.currency) }}
            </span>
            <div v-if="form.method === 'shares'" class="flex items-center gap-1">
              <button type="button" class="grid size-9 cursor-pointer place-items-center rounded-lg border border-line text-ink-2 hover:bg-surface-2" :aria-label="`${nameOf(m.id)} payını azalt`" @click="step(m.id, -1)">
                <Minus class="size-4" aria-hidden="true" />
              </button>
              <input
                v-model="form.entries[m.id]"
                inputmode="decimal"
                :aria-label="`${nameOf(m.id)} pay sayısı`"
                class="tabular h-9 w-12 rounded-lg border border-line bg-surface text-center outline-none focus:border-brand"
              />
              <button type="button" class="grid size-9 cursor-pointer place-items-center rounded-lg border border-line text-ink-2 hover:bg-surface-2" :aria-label="`${nameOf(m.id)} payını artır`" @click="step(m.id, 1)">
                <Plus class="size-4" aria-hidden="true" />
              </button>
            </div>
            <div v-else class="relative">
              <input
                v-model="form.entries[m.id]"
                inputmode="decimal"
                placeholder="0"
                :aria-label="`${nameOf(m.id)} ${form.method === 'percent' ? 'yüzdesi' : 'payı'}`"
                class="tabular h-10 w-32 rounded-lg border border-line bg-surface pr-9 pl-3 text-right outline-none focus:border-brand focus:ring-3 focus:ring-brand-soft"
              />
              <span class="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-sm text-ink-3">
                {{ form.method === 'percent' ? '%' : nest.currency === 'TRY' ? '₺' : nest.currency }}
              </span>
            </div>
          </div>
          <div class="flex items-center justify-between px-3 py-2.5 text-sm">
            <template v-if="form.method === 'exact'">
              <span class="text-ink-2">Dağıtılmamış</span>
              <span class="tabular font-medium" :class="preview.remaining ? 'text-neg' : 'text-pos'">
                {{ formatMoney((preview.remaining ?? total ?? 0) / 100, nest.currency) }}
              </span>
            </template>
            <template v-else-if="form.method === 'percent'">
              <button type="button" class="cursor-pointer font-medium text-brand underline" @click="splitEvenly">Eşit dağıt</button>
              <span class="tabular font-medium" :class="preview.percentTotal === 100 ? 'text-pos' : 'text-neg'">
                Toplam %{{ (preview.percentTotal ?? 0).toLocaleString('tr-TR') }}
              </span>
            </template>
            <template v-else>
              <span class="text-ink-2">Toplam pay</span>
              <span class="tabular font-medium">
                {{ Object.values(form.entries).reduce((s, t) => s + (Number(String(t).replace(',', '.')) || 0), 0).toLocaleString('tr-TR') }}
              </span>
            </template>
          </div>
        </div>

        <div v-else class="space-y-3">
          <article v-for="(item, i) in form.items" :key="i" class="space-y-3 rounded-xl border border-line p-3">
            <div class="flex gap-2">
              <input
                v-model="item.name"
                :placeholder="`Kalem ${i + 1}, örn. Süt`"
                maxlength="120"
                :aria-label="`Kalem ${i + 1} adı`"
                class="h-10 min-w-0 flex-1 rounded-lg border border-line bg-surface px-3 outline-none focus:border-brand focus:ring-3 focus:ring-brand-soft"
              />
              <input
                v-model="item.amount"
                inputmode="decimal"
                placeholder="0,00"
                :aria-label="`Kalem ${i + 1} tutarı`"
                class="tabular h-10 w-28 rounded-lg border border-line bg-surface px-3 text-right outline-none focus:border-brand focus:ring-3 focus:ring-brand-soft"
              />
              <button
                type="button"
                class="grid size-10 shrink-0 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg disabled:opacity-40"
                :disabled="form.items.length === 1"
                :aria-label="`Kalem ${i + 1} sil`"
                @click="form.items.splice(i, 1)"
              >
                <Trash2 class="size-4" aria-hidden="true" />
              </button>
            </div>
            <div class="flex flex-wrap gap-2">
              <MemberChip
                v-for="m in people"
                :key="m.id"
                :member="m"
                :label="nameOf(m.id)"
                :selected="item.participants.includes(m.id)"
                @toggle="toggle(item.participants, m.id)"
              />
            </div>
          </article>
          <UiButton variant="secondary" :icon="Plus" block @click="form.items.push({ name: '', amount: '', participants: people.map((m) => m.id) })">
            Kalem ekle
          </UiButton>
        </div>
      </section>

      <!-- Preview -->
      <section v-if="preview.shares && !preview.error" aria-label="Kim ne kadar ödeyecek" class="rounded-xl bg-surface-2 p-3">
        <p class="mb-2 text-sm font-medium text-ink-2">Paylar</p>
        <ul class="space-y-1.5">
          <li v-for="(cents, id) in preview.shares" :key="id" class="flex items-center justify-between text-[15px]">
            <span>{{ nameOf(Number(id)) }}</span>
            <span class="tabular font-medium">{{ formatMoney(cents / 100, nest.currency) }}</span>
          </li>
        </ul>
      </section>

      <UiSwitch
        v-if="!expense"
        v-model="form.repeat"
        label="Her ay tekrarla"
        :description="`Her ayın ${repeatDay}. günü otomatik eklenir${repeatDay > 28 ? '; daha kısa aylarda ayın son günü' : ''}. Kira ve faturalar için.`"
        class="rounded-xl border border-line px-3.5"
      />

      <div>
        <button v-if="!form.showNote" type="button" class="flex cursor-pointer items-center gap-1 text-sm font-medium text-ink-2 hover:text-ink" @click="form.showNote = true">
          <ChevronDown class="size-4" aria-hidden="true" />Not ekle
        </button>
        <UiInput v-else v-model="form.note" label="Not" maxlength="500" placeholder="İsteğe bağlı" />
      </div>
    </form>

    <template #footer>
      <p v-if="error" role="alert" class="mb-3 rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
      <p v-else-if="preview.error && (form.amount || form.method === 'itemized')" class="mb-3 text-sm text-neg">{{ preview.error }}</p>
      <UiButton type="submit" :form="formId" block size="lg" :loading="busy" :disabled="!canSave">
        {{ expense ? 'Değişiklikleri kaydet' : 'Kaydet' }}<template v-if="total"> · {{ formatMoney(total / 100, nest.currency) }}</template>
      </UiButton>
    </template>
  </UiOverlay>
</template>
