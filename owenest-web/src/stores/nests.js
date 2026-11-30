import { defineStore } from 'pinia'
import { api } from '../lib/api'

export const useNests = defineStore('nests', {
  state: () => ({ items: [], loaded: false, loading: false, failed: false }),
  getters: {
    active: (state) => state.items.filter((n) => !n.is_archived),
    // Totals per currency: { TRY: { owed: 120, owe: 40 } }
    totals: (state) => {
      const out = {}
      for (const n of state.items) {
        const net = Number(n.my_net)
        const t = (out[n.currency] ??= { owed: 0, owe: 0 })
        if (net > 0) t.owed += net
        else t.owe -= net
      }
      return out
    },
  },
  actions: {
    async load({ force = false } = {}) {
      if (this.loaded && !force) return
      this.loading = true
      this.failed = false
      try {
        this.items = await api('/nests/')
        this.loaded = true
      } catch (err) {
        this.failed = true
        throw err
      } finally {
        this.loading = false
      }
    },
    async create(payload) {
      const nest = await api('/nests/', { method: 'POST', body: payload })
      await this.load({ force: true })
      return nest
    },
    async join(code) {
      const nest = await api('/nests/join/', { method: 'POST', body: { invite_code: code } })
      await this.load({ force: true })
      return nest
    },
    reset() {
      this.$reset()
    },
  },
})
