import { reactive } from 'vue'

export const toasts = reactive([])
let nextId = 1

export function toast(message, { tone = 'neutral', timeout = 3200 } = {}) {
  const id = nextId++
  toasts.push({ id, message, tone })
  setTimeout(() => dismiss(id), timeout)
}

export function dismiss(id) {
  const i = toasts.findIndex((t) => t.id === id)
  if (i !== -1) toasts.splice(i, 1)
}
