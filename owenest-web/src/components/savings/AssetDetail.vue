<script setup>
import { computed, ref, watch } from 'vue'
import { Minus, Plus, Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { formatDate, formatMoney, parseQuantity } from '../../lib/format'
import { formatQuantity, toInput, unitOf } from '../../lib/savings'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ asset: { type: Object, default: null } })
const emit = defineEmits(['buy', 'sell', 'changed'])

const trades = ref([])
const manual = ref('')
const editingPrice = ref(false)
const money = (v) => formatMoney(v, 'TRY')
const unit = computed(() => (props.asset ? unitOf(props.asset) : ''))
const needsManual = computed(() => ['fund', 'other'].includes(props.asset?.kind) || !props.asset?.price)
const sourceText = computed(() => {
  const a = props.asset
  if (!a?.price_at) return ''
  const when = formatDate(a.price_at, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
  return a.price_source === 'manual' ? `Senin girdiğin · ${when}` : `Gecikmeli piyasa fiyatı · ${when}`
})
const pnl = (v) => (v === null || v === undefined ? '' : `${Number(v) > 0 ? '+' : ''}${money(v)}`)
const pctText = computed(() => {
  const a = props.asset
  if (!a || a.unrealized === null || !Number(a.cost)) return ''
  return `%${((Number(a.unrealized) / Number(a.cost)) * 100).toLocaleString('tr-TR', { maximumFractionDigits: 1 })}`
})
const tone = (v) => (Number(v) > 0 ? 'text-pos' : Number(v) < 0 ? 'text-neg' : '')

async function load() {
  trades.value = await api(`/savings/trades/?asset=${props.asset.id}`).catch(() => [])
}
watch(open, (v) => {
  if (!v || !props.asset) return
  editingPrice.value = false
  manual.value = toInput(props.asset.manual_price ?? props.asset.price)
  load()
})
watch(() => props.asset, (a) => open.value && a && load())

async function savePrice() {
  const value = parseQuantity(manual.value)
  if (!value) return toast('Geçerli bir fiyat gir.', { tone: 'error' })
  await api(`/savings/assets/${props.asset.id}/`, { method: 'PATCH', body: { manual_price: value } })
  editingPrice.value = false
  toast('Fiyat güncellendi', { tone: 'success' })
  emit('changed')
}
async function removeTrade(t) {
  const ok = await confirm({ title: 'İşlem silinsin mi?', body: 'Ortalama ve kâr/zarar yeniden hesaplanır.', action: 'Sil', danger: true })
  if (!ok) return
  try {
    await api(`/savings/trades/${t.id}/`, { method: 'DELETE' })
    toast('Silindi')
    await load()
    emit('changed')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
async function removeAsset() {
  const ok = await confirm({ title: `${props.asset.name} silinsin mi?`, body: 'Tüm alım ve satımlarıyla birlikte silinir.', action: 'Sil', danger: true })
  if (!ok) return
  try {
    await api(`/savings/assets/${props.asset.id}/`, { method: 'DELETE' })
    open.value = false
    toast('Silindi')
    emit('changed')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="asset?.name ?? ''" :description="asset?.kind === 'stock' ? asset.code : ''">
    <div v-if="asset" class="space-y-5 pt-1">
      <dl class="grid grid-cols-2 gap-x-4 gap-y-3 rounded-xl border border-line p-4 text-sm">
        <div><dt class="text-ink-3">Elindeki</dt><dd class="mt-0.5 font-medium tabular">{{ formatQuantity(asset.quantity) }} {{ unit }}</dd></div>
        <div><dt class="text-ink-3">Ortalama maliyet</dt><dd class="mt-0.5 font-medium tabular">{{ asset.avg_price ? money(asset.avg_price) : '—' }}</dd></div>
        <div><dt class="text-ink-3">Güncel fiyat</dt><dd class="mt-0.5 font-medium tabular">{{ asset.price ? money(asset.price) : 'Yok' }}</dd></div>
        <div><dt class="text-ink-3">Değeri</dt><dd class="mt-0.5 font-medium tabular">{{ money(asset.value) }}</dd></div>
        <div><dt class="text-ink-3">Kâr/zarar</dt><dd class="mt-0.5 font-semibold tabular" :class="tone(asset.unrealized)">{{ asset.unrealized != null ? pnl(asset.unrealized) : '—' }}<template v-if="pctText"> · {{ pctText }}</template></dd></div>
        <div><dt class="text-ink-3">Satışlardan</dt><dd class="mt-0.5 font-semibold tabular" :class="tone(asset.realized)">{{ pnl(asset.realized) }}</dd></div>
        <p v-if="sourceText" class="col-span-2 text-xs text-ink-3">{{ sourceText }}</p>
      </dl>

      <div class="grid grid-cols-2 gap-2">
        <UiButton :icon="Plus" @click="emit('buy', asset)">Al</UiButton>
        <UiButton variant="secondary" :icon="Minus" :disabled="!asset.open" @click="emit('sell', asset)">Sat</UiButton>
      </div>

      <div v-if="needsManual || editingPrice" class="flex items-end gap-2">
        <UiInput v-model="manual" label="Güncel fiyatı gir" inputmode="decimal" :decimals="6" suffix="₺" class="flex-1" />
        <UiButton variant="secondary" @click="savePrice">Kaydet</UiButton>
      </div>
      <button v-else type="button" class="cursor-pointer text-sm text-ink-2 underline" @click="editingPrice = true">Fiyatı elle gir</button>

      <section>
        <h3 class="mb-1.5 text-sm font-medium text-ink-2">İşlemler</h3>
        <ul class="divide-y divide-line rounded-xl border border-line">
          <li v-for="t in trades" :key="t.id" class="flex items-center gap-3 py-2.5 pr-1 pl-3.5">
            <span class="min-w-0 flex-1">
              <span class="block text-[15px]">
                <span :class="t.side === 'sell' ? 'text-pos' : ''" class="font-medium">{{ t.side === 'buy' ? 'Alış' : 'Satış' }}</span>
                · {{ formatQuantity(t.quantity) }} {{ unit }} × {{ money(t.price) }}
              </span>
              <span class="block text-sm text-ink-3">{{ formatDate(t.date, { day: 'numeric', month: 'long', year: 'numeric' }) }}<template v-if="Number(t.fee)"> · komisyon {{ money(t.fee) }}</template></span>
            </span>
            <span class="text-sm font-medium tabular">{{ money(t.total) }}</span>
            <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg" aria-label="İşlemi sil" @click="removeTrade(t)">
              <Trash2 class="size-4" aria-hidden="true" />
            </button>
          </li>
        </ul>
      </section>
      <button type="button" class="cursor-pointer text-sm text-neg underline" @click="removeAsset">Bu varlığı sil</button>
    </div>
  </UiOverlay>
</template>
