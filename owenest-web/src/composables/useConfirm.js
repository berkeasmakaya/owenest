import { reactive } from 'vue'

export const confirmState = reactive({ open: false, title: '', body: '', action: '', danger: false, resolve: null })

export function confirm({ title, body = '', action = 'Onayla', danger = false }) {
  return new Promise((resolve) => Object.assign(confirmState, { open: true, title, body, action, danger, resolve }))
}

export function settleConfirm(value) {
  confirmState.resolve?.(value)
  Object.assign(confirmState, { open: false, resolve: null })
}
