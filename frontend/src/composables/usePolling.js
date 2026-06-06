import { ref, onUnmounted } from 'vue'

export function usePolling(fn, interval = 2000) {
  const active = ref(false)
  let timer = null

  function start(ms) {
    stop()
    active.value = true
    timer = setInterval(fn, ms || interval)
  }

  function stop() {
    active.value = false
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  onUnmounted(stop)

  return { active, start, stop }
}
