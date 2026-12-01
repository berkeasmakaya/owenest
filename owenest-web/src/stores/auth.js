import { defineStore } from 'pinia'
import { api } from '../lib/api'
import { disablePush } from '../lib/push'

export const useAuth = defineStore('auth', {
  state: () => ({ user: null, loaded: false }),
  actions: {
    async load() {
      await api('/auth/csrf/')
      try {
        this.user = await api('/auth/me/')
      } catch {
        this.user = null
      }
      this.loaded = true
    },
    async login(username, password) {
      this.user = await api('/auth/login/', { method: 'POST', body: { username, password } })
    },
    async register(payload) {
      this.user = await api('/auth/register/', { method: 'POST', body: payload })
    },
    async logout() {
      await disablePush().catch(() => {})
      await api('/auth/logout/', { method: 'POST' })
      this.user = null
    },
    async changePassword(payload) {
      await api('/auth/password/', { method: 'POST', body: payload })
    },
    async update(payload) {
      this.user = await api('/auth/me/', { method: 'PATCH', body: payload })
    },
  },
})
