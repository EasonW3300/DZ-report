import { ref } from 'vue'
import type { Task, ReportSummary } from '../types'
import { getTasks, getReports, deleteTask } from '../api'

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

  async function removeTask(taskId: string) {
    await deleteTask(taskId)
    tasks.value = tasks.value.filter(t => t.id !== taskId)
    if (activeTaskId.value === taskId) {
      activeTaskId.value = tasks.value.length > 0 ? tasks.value[0].id : null
      reports.value = []
      if (activeTaskId.value) {
        loadReports(activeTaskId.value)
      }
    }
  }

  return { tasks, activeTaskId, reports, loading, loadTasks, loadReports, switchTask, removeTask }
}
