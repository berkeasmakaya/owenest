<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { api, errorText } from '../../lib/api'
import { formatMoney, parseAmount, parseQuantity } from '../../lib/format'
import { catalog, formatQuantity, kinds, toInput, unitOf } from '../../lib/savings'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const formId = useId()
const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  asset: { type: Object, default: null }, // summary row when buying more or selling
  side: { type: String, default: 'buy' },
  cash: { type: String, default: '0' },
})
const emit = defineEmits(['saved'])

const today = () => new Date().toLocaleDateString('sv-SE')
const blank = () => ({ kind: 'gold', code: 'gram', name: '', quantity: '', price: '', fee: '', showFee: false, date: today(), note: '', fund: true })
const form = reactive(blank())
const prices = ref({})
const error = ref('')
const busy = ref(false)

const selling = computed(() => props.side === 'sell')
const fresh = computed(() => !props.asset)
const target = computed(() => props.asset ?? { kind: form.kind, code: form.code })
const quantity = computed(() => parseQuantity(form.quantity))
const price = computed(() => parseQuantity(form.price))
const fee = computed(() => (form.fee ? parseAmount(form.fee) : '0'))
const gross = computed(() => (quantity.value && price.value ? Math.round(Number(quantity.value) * Number(price.value) * 100) : 0))
const feeCents = computed(() => Math.round(Number(fee.value || 0) * 100))
const total = computed(() => (selling.value ? gross.value - feeCents.value : gross.value + feeCents.value))
const short = computed(() => (!selling.value && total.value ? Math.max(0, total.value - Math.round(Number(props.cash) * 100)) : 0))
const held = computed(() => Number(props.asset?.quantity ?? 0))
const profit = computed(() => {
  if (!selling.value || !quantity.value || !props.asset?.avg_price) return null
  return total.value - Math.round(Number(quantity.value) * Number(props.asset.avg_price) * 100)
})

const quantityLabel = computed(() => {
  const t = target.value
  if (t.kind === 'fx') return `Miktar (${t.code})`
  if (t.kind === 'stock') return 'Lot'
  if (t.kind === 'fund') return 'Pay adedi'
  if (t.kind === 'gold' || t.kind === 'silver') return t.code === 'gram' ? 'Gram' : 'Adet'
  return 'Miktar'
})
const title = computed(() => {
  if (selling.value) return `${props.asset.name} sat`
  return props.asset ? `${props.asset.name} al` : 'Yatırım ekle'
})

function marketPrice() {
  const t = target.value
  return props.asset?.price ?? prices.value[`${t.kind}:${t.code}`]?.price ?? null
}
function prefill() {
  const p = marketPrice()
  form.price = p ? toInput(Number(p).toFixed(4)) : ''
}

watch(open, async (v) => {
  if (!v) return
  error.value = ''
  Object.assign(form, blank())
  if (!props.asset) prices.value = await api('/savings/prices/').catch(() => ({}))
  prefill()
})
watch(
  () => form.kind,
  (kind) => {
    form.code = catalog[kind]?.[0]?.value ?? ''
    form.name = ''
    prefill()
  },
)
watch(() => form.code, () => fresh.value && form.kind in catalog && prefill())

async function lookupStock() {
  const code = form.code.trim().toUpperCase()
  if (form.kind !== 'stock' || !code || form.price) return
  prices.value = { ...prices.value, ...(await api(`/savings/prices/?stock=${encodeURIComponent(code)}`).catch(() => ({}))) }
  prefill()
}

async function save() {
  if (!quantity.value) return (error.value = 'Geçerli bir miktar gir.')
  if (!price.value) return (error.value = 'Geçerli bir birim fiyat gir.')
  if (form.fee && !parseAmount(form.fee)) return (error.value = 'Komisyonu kontrol et.')
  if (form.date > today()) return (error.value = 'İleri tarihli kayıt eklenemez.')
  if (selling.value && Number(quantity.value) > held.value) return (error.value = `Elinde ${formatQuantity(held.value)} ${unitOf(props.asset)} var.`)
  if (short.value && !form.fund) return (error.value = 'Birikimdeki nakit yetmiyor.')
  busy.value = true
  error.value = ''
  const body = {
    side: props.side,
    quantity: quantity.value,
    price: price.value,
    fee: fee.value || '0',
    date: form.date,
    note: form.note.trim(),
    fund_from_wallet: !!short.value && form.fund,
    ...(props.asset ? { asset: props.asset.id } : { kind: form.kind, code: form.code.trim(), name: form.name.trim() }),
  }
  try {
    await api('/savings/trades/', { method: 'POST', body })
    open.value = false
    toast(selling.value ? 'Satış kaydedildi' : 'Alım kaydedildi', { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="title" :description="selling ? 'Gelen para birikimdeki nakde eklenir.' : 'Para birikimdeki nakitten düşer.'">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <template v-if="fresh">
        <div>
          <p class="mb-1.5 text-sm font-medium text-ink-2">Ne aldın?</p>
          <div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Tür">
            <button
              v-for="k in kinds"
              :key="k.value"
              type="button"
              role="radio"
              :aria-checked="form.kind === k.value"
              class="press flex h-10 cursor-pointer items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors"
              :class="form.kind === k.value ? 'border-brand bg-brand-soft text-ink' : 'border-line text-ink-2 hover:border-ink-3'"
              @click="form.kind = k.value"
            >
              <component :is="k.icon" class="size-4" aria-hidden="true" />{{ k.label }}
            </button>
          </div>
        </div>
        <div v-if="catalog[form.kind]" class="flex flex-wrap gap-2" role="radiogroup" aria-label="Varlık">
          <button
            v-for="c in catalog[form.kind]"
            :key="c.value"
            type="button"
            role="radio"
            :aria-checked="form.code === c.value"
            class="press h-9 cursor-pointer rounded-lg border px-3 text-sm transition-colors"
            :class="form.code === c.value ? 'border-brand bg-brand-soft text-ink' : 'border-line text-ink-2 hover:border-ink-3'"
            @click="form.code = c.value"
          >
            {{ c.label }}
          </button>
        </div>
        <UiInput v-else-if="form.kind === 'stock'" v-model="form.code" label="Hisse kodu" placeholder="Örn. THYAO" maxlength="10" autocapitalize="characters" hint="Fiyatı 15–20 dakika gecikmeli gelir." @blur="lookupStock" />
        <div v-else-if="form.kind === 'fund'" class="grid grid-cols-[7rem_minmax(0,1fr)] gap-3">
          <UiInput v-model="form.code" label="Fon kodu" placeholder="Örn. TTE" maxlength="10" autocapitalize="characters" />
          <UiInput v-model="form.name" label="Adı" placeholder="İsteğe bağlı" maxlength="80" />
        </div>
        <UiInput v-else v-model="form.name" label="Adı" placeholder="Örn. Vadeli mevduat" maxlength="80" />
      </template>
      <p v-else-if="selling" class="rounded-xl bg-surface-2 px-3.5 py-2.5 text-sm text-ink-2">
        Elinde <span class="font-medium text-ink tabular">{{ formatQuantity(asset.quantity) }} {{ unitOf(asset) }}</span>
        <template v-if="asset.avg_price"> · ortalama <span class="font-medium text-ink tabular">{{ formatMoney(asset.avg_price, 'TRY') }}</span></template>
      </p>

      <div class="grid grid-cols-2 gap-3">
        <UiInput v-model="form.quantity" :label="quantityLabel" inputmode="decimal" :decimals="6" placeholder="0" required />
        <UiInput v-model="form.price" label="Birim fiyat" inputmode="decimal" :decimals="6" placeholder="0,00" suffix="₺" required />
      </div>
      <button v-if="selling && held" type="button" class="-mt-3 cursor-pointer text-sm text-ink-2 underline" @click="form.quantity = toInput(asset.quantity)">Tümünü sat</button>
      <UiInput v-if="form.showFee" v-model="form.fee" label="Komisyon" inputmode="decimal" placeholder="0,00" suffix="₺" />
      <button v-else type="button" class="-mt-2 block cursor-pointer text-sm text-ink-2 underline" @click="form.showFee = true">Komisyon ekle</button>
      <UiInput v-model="form.date" label="Tarih" type="date" :max="today()" />

      <div v-if="total" class="space-y-2 rounded-xl border border-line px-3.5 py-3 text-sm">
        <p class="flex justify-between"><span class="text-ink-2">{{ selling ? 'Eline geçen' : 'Toplam' }}</span><span class="font-semibold tabular">{{ formatMoney(total / 100, 'TRY') }}</span></p>
        <p v-if="profit !== null" class="flex justify-between">
          <span class="text-ink-2">Ortalamaya göre</span>
          <span class="font-semibold tabular" :class="profit > 0 ? 'text-pos' : profit < 0 ? 'text-neg' : ''">{{ profit > 0 ? '+' : '' }}{{ formatMoney(profit / 100, 'TRY') }} {{ profit >= 0 ? 'kâr' : 'zarar' }}</span>
        </p>
        <label v-if="short" class="flex cursor-pointer items-start gap-2.5 border-t border-line pt-2.5">
          <input v-model="form.fund" type="checkbox" class="mt-0.5 size-4 accent-[var(--brand)]" />
          <span class="text-ink-2">Birikimde {{ formatMoney(cash, 'TRY') }} var. Eksik <span class="font-medium text-ink tabular">{{ formatMoney(short / 100, 'TRY') }}</span> cüzdandan birikime aktarılsın.</span>
        </label>
      </div>
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" :form="formId" block size="lg" :loading="busy" :disabled="!quantity || !price">
        {{ selling ? 'Satışı kaydet' : 'Alımı kaydet' }}
      </UiButton>
    </template>
  </UiOverlay>
</template>
