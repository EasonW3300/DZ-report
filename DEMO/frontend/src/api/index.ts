import type { Task, ReportSummary, ReportDetail } from '../types'

const BASE = '/api'

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, options)
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export async function uploadExcel(file: File): Promise<Task> {
  const form = new FormData()
  form.append('file', file)
  return request<Task>('/tasks', { method: 'POST', body: form })
}

export async function getTasks(): Promise<Task[]> {
  return request<Task[]>('/tasks')
}

export async function getReports(taskId: string): Promise<ReportSummary[]> {
  return request<ReportSummary[]>(`/tasks/${taskId}/reports`)
}

export async function getReportContent(taskId: string, region: string): Promise<ReportDetail> {
  return request<ReportDetail>(`/tasks/${taskId}/reports/${encodeURIComponent(region)}`)
}

export async function deleteTask(taskId: string): Promise<void> {
  const res = await fetch(`${BASE}/tasks/${taskId}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
}
