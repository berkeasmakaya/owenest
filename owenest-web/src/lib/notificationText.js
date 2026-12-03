import { formatMoney } from './format'

// Turkish sentence for one notification, from the reader's point of view.
export function notificationText(n, meId) {
  const d = n.data ?? {}
  const actor = n.actor?.label ?? 'Biri'
  const nest = n.nest?.name ?? 'grup'
  const money = (v) => formatMoney(v, d.currency ?? n.nest?.currency ?? 'TRY')
  const share = d.shares?.[String(meId)]
  const paidByMe = d.payers && String(meId) in d.payers
  const yours = share && !paidByMe ? `. Payın ${money(share)}` : ''
  const note = d.note ? ` · Not: ${d.note}` : ''
  switch (n.verb) {
    case 'expense.created':
      return `${actor}, ${nest} grubuna “${d.title}” ekledi · ${money(d.amount)}${yours}${note}`
    case 'expense.updated':
      return `${actor}, ${nest} grubundaki “${d.title}” harcamasını düzenledi${d.amount ? ` · ${money(d.amount)}` : ''}${yours}`
    case 'expense.deleted':
      return `${actor}, ${nest} grubundaki “${d.title}” harcamasını sildi`
    case 'settlement.created':
      return d.to_user === meId
        ? `${actor} sana ${money(d.amount)} ödedi · ${nest}${note}`
        : `${actor}, senden ${money(d.amount)} aldığını kaydetti · ${nest}${note}`
    case 'reminder.weekly':
      return `${nest} grubunda ${money(d.amount)} borcun var`
    case 'reminder.nudge':
      return `${actor}, ${nest} grubundaki ${money(d.amount)} borcunu hatırlattı`
    case 'member.joined':
      return `${actor}, ${nest} grubuna katıldı`
    case 'recurring.created':
      if (d.owes && d.payer) return `“${d.title}” bu ay eklendi · ${nest}. Payın ${money(d.share)}, ödeyeceğin kişi: ${d.payer}`
      if (d.owes) return `“${d.title}” bu ay eklendi · ${nest}. Payın ${money(d.share)}`
      return `“${d.title}” bu ay eklendi · ${nest}`
    case 'recurring.failed':
      return `“${d.title}” düzenli harcaması durduruldu: ${d.reason}`
    default:
      return 'Yeni bir gelişme var'
  }
}
