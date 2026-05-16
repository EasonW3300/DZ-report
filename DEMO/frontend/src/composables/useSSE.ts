import { ref, onUnmounted } from 'vue'
import type { ProgressState } from '../types'

export function useSSE() {
  const progress = ref<ProgressState | null>(null)
  let eventSource: EventSource | null = null

  function connect(taskId: string) {
    disconnect()
    eventSource = new EventSource(`/api/tasks/${taskId}/progress`)

    eventSource.addEventListener('progress', (e: MessageEvent) => {
      try {
        progress.value = JSON.parse(e.data)
      } catch {}
    })

    eventSource.addEventListener('keepalive', () => {})

    eventSource.onerror = () => {
      eventSource?.close()
      setTimeout(() => {
        if (taskId) connect(taskId)
      }, 3000)
    }
  }

  function disconnect() {
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }
  }

  onUnmounted(disconnect)

  return { progress, connect, disconnect }
}
