import { onBeforeUnmount, onMounted } from 'vue'

export function useLiveRefresh(refresh: () => void | Promise<void>, intervalMs = 15_000) {
  let timer = 0
  let running = false
  const run = () => {
    if (running) return
    running = true
    void Promise.resolve(refresh()).finally(() => { running = false })
  }
  const onVisibility = () => {
    if (document.visibilityState === 'visible') run()
  }

  onMounted(() => {
    window.addEventListener('focus', run)
    document.addEventListener('visibilitychange', onVisibility)
    timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') run()
    }, intervalMs)
  })

  onBeforeUnmount(() => {
    window.removeEventListener('focus', run)
    document.removeEventListener('visibilitychange', onVisibility)
    window.clearInterval(timer)
  })
}
