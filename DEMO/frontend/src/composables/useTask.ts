import { ref } from 'vue'
import type { Task, ReportSummary } from '../types'
import { getTasks, getReports } from '../api'

export function useTask() {
  const tasks = ref<Task[]>([])
  const activeTaskId = ref<string | null>(null)
  const reports = ref<ReportSummary[]>([])
  const loading = ref(false)

  async function loadTasks() {
    loading.value = true
    try {
      tasks.value = await getTasks()
      if (!activeTaskId.value && tasks.value.length > 0) {
        activeTaskId.value = tasks.value[0].id
      }
    } finally {
      loading.value = false
    }
  }

  async function loadReports(taskId: string) {
    try {
      reports.value = await getReports(taskId)
    } catch {
      reports.value = []
    }
  }

  function switchTask(taskId: string) {
    activeTaskId.value = taskId
    reports.value = []
    loadReports(taskId)
  }

  return { tasks, activeTaskId, reports, loading, loadTasks, loadReports, switchTask }
}
