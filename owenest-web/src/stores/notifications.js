import { defineStore } from 'pinia'
import { api } from '../lib/api'

let timer = null

export const useNotifications = defineStore('notifications', {
  state: () => ({ unread: 0 }),
  actions: {
    async refresh() {
      try {
        this.unread = (await api('/notifications/unread/')).count
      } catch {
        /* keep last value */
      }
    },
    // Poll only while the tab is visible.
    start() {
      if (timer) return
      this.refresh()
      timer = setInterval(() => document.visibilityState === 'visible' && this.refresh(), 60_000)
      document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && this.refresh())
    },
    stop() {
      clearInterval(timer)
      timer = null
      this.unread = 0
    },
    async markRead(ids) {
      await api('/notifications/read/', { method: 'POST', body: ids ? { ids } : {} })
      await this.refresh()
    },
  },
})
