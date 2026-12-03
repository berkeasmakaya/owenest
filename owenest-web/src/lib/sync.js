import { onBeforeUnmount, ref, watch } from 'vue'

// Bumped whenever data may have changed: own writes, other tabs, pushes, app resume.
export const syncTick = ref(0)
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('owenest-sync') : null
let hiddenAt = 0

export function changed({ broadcast = true } = {}) {
  syncTick.value++
  if (broadcast) channel?.postMessage('changed')
}

if (typeof window !== 'undefined') {
  if (channel) channel.onmessage = () => changed({ broadcast: false })
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') hiddenAt = Date.now()
    else if (hiddenAt && Date.now() - hiddenAt > 15_000) changed({ broadcast: false })
  })
  navigator.serviceWorker?.addEventListener('message', (e) => e.data?.type === 'push' && changed({ broadcast: false }))
}

// Re-run `fn` on every sync tick while the component lives.
export function onSync(fn) {
  const stop = watch(syncTick, () => fn())
  onBeforeUnmount(stop)
}
