import { defineStore } from 'pinia'
import { ref } from 'vue'

import { alertsApi, type OperationalAlert } from '@/api/modules/alerts'

export const useAlertsStore = defineStore('alerts', () => {
  const unreadCount = ref(0)
  const bannerAlerts = ref<OperationalAlert[]>([])
  const loading = ref(false)
  let refreshPromise: Promise<void> | null = null
  let sessionGeneration = 0

  function refresh() {
    if (refreshPromise) return refreshPromise
    loading.value = true
    const generation = sessionGeneration
    const request = alertsApi.list('unread')
      .then((response) => {
        if (generation !== sessionGeneration) return
        unreadCount.value = response.unread_count
        bannerAlerts.value = response.results.filter(item => item.disposition === 'unread')
      })
      .finally(() => {
        if (refreshPromise === request) {
          loading.value = false
          refreshPromise = null
        }
      })
    refreshPromise = request
    return refreshPromise
  }

  function synchronize(unread: number, banners: OperationalAlert[]) {
    unreadCount.value = unread
    bannerAlerts.value = banners.filter(item => item.disposition === 'unread')
  }

  function synchronizeList(unread: number, results: OperationalAlert[], includesUnread: boolean) {
    unreadCount.value = unread
    if (includesUnread) bannerAlerts.value = results.filter(item => item.disposition === 'unread')
    else if (unread === 0) bannerAlerts.value = []
  }

  function reset() {
    sessionGeneration += 1
    unreadCount.value = 0
    bannerAlerts.value = []
    loading.value = false
    refreshPromise = null
  }

  return { unreadCount, bannerAlerts, loading, refresh, synchronize, synchronizeList, reset }
})
