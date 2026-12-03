import { defineStore } from 'pinia'
import { watch } from 'vue'
import { api } from '../lib/api'
import { changed, syncTick } from '../lib/sync'

let timer = null

export const useNotifications = defineStore('notifications', {
  state: () => ({ unread: 0 }),
  actions: {
    async refresh() {
      try {
        const count = (await api('/notifications/unread/')).count
        // New notification means someone changed shared data.
        if (count > this.unread && timer) changed({ broadcast: false })
        this.unread = count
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
      watch(syncTick, () => this.refresh())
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
