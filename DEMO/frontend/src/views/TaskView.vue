<template>
  <div class="flex h-screen bg-[#f5f6fa]">
    <TaskSidebar
      :tasks="tasks"
      :active-task-id="activeTaskId"
      @select="switchTask"
      @upload="handleUpload"
      @remove="handleRemove"
    />

    <div class="flex-1 flex flex-col overflow-hidden">
      <ProgressPanel
        v-if="activeTaskId && progress"
        :progress="progress"
        :filename="activeTask?.filename"
      />

      <div class="flex-1 overflow-y-auto">
        <div v-if="!activeTaskId" class="flex items-center justify-center h-full">
          <div class="text-center text-gray-400">
            <div class="text-5xl mb-4">📁</div>
            <div class="text-lg">请上传Excel文件开始处理</div>
            <div class="text-sm mt-2">支持 .xlsx 和 .xls 格式</div>
          </div>
        </div>

        <template v-else-if="selectedRegion">
          <div class="px-5 pt-4">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-[15px] font-semibold text-[#1a1a2e]">📊 报告</span>
              <button v-for="r in doneReports" :key="r.region"
                      class="px-2.5 py-1 rounded-md text-[11px] cursor-pointer transition-colors"
                      :class="r.region === selectedRegion ? 'bg-[#e3f2fd] text-[#0f3460] border border-[#0f3460] font-medium' : 'bg-white text-[#0f3460] border border-gray-200 hover:bg-gray-50'"
                      @click="selectRegion(r.region)">
                {{ r.region }}
              </button>
              <button class="px-2.5 py-1 bg-gray-100 text-gray-500 rounded-md text-[11px]" @click="selectedRegion = null">收起</button>
            </div>
          </div>
          <ReportContent
            v-if="reportDetail"
            :region="reportDetail.region"
            :case-count="reportDetail.case_count"
            :content="reportDetail.full_report"
            @close="selectedRegion = null"
          />
        </template>

        <ReportGrid
          v-else-if="activeTaskId"
          :reports="reports"
          @select="selectRegion"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import type { ReportDetail } from '../types'
import { useTask } from '../composables/useTask'
import { useSSE } from '../composables/useSSE'
import { uploadExcel, getReportContent } from '../api'
import TaskSidebar from '../components/TaskSidebar.vue'
import ProgressPanel from '../components/ProgressPanel.vue'
import ReportGrid from '../components/ReportGrid.vue'
import ReportContent from '../components/ReportContent.vue'

const { tasks, activeTaskId, reports, loadTasks, loadReports, switchTask, removeTask } = useTask()
const { progress, connect, disconnect } = useSSE()

const selectedRegion = ref<string | null>(null)
const reportDetail = ref<ReportDetail | null>(null)
const uploading = ref(false)

const activeTask = computed(() => tasks.value.find(t => t.id === activeTaskId.value))
const doneReports = computed(() => reports.value.filter(r => r.status === 'done'))

watch(activeTaskId, (id) => {
  selectedRegion.value = null
  reportDetail.value = null
  if (id) {
    connect(id)
    loadReports(id)
  } else {
    disconnect()
  }
})

watch(() => progress.value?.status, (status) => {
  if (status === 'done' || status === 'failed') {
    if (activeTaskId.value) loadReports(activeTaskId.value)
  }
})

async function handleUpload(file: File) {
  if (uploading.value) return
  uploading.value = true
  try {
    const task = await uploadExcel(file)
    await loadTasks()
    switchTask(task.id)
  } catch (e) {
    alert('上传失败: ' + (e as Error).message)
  } finally {
    uploading.value = false
  }
}

async function selectRegion(region: string) {
  if (!activeTaskId.value) return
  selectedRegion.value = region
  try {
    reportDetail.value = await getReportContent(activeTaskId.value, region)
  } catch {
    reportDetail.value = null
  }
}

async function handleRemove(taskId: string) {
  try {
    disconnect()
    await removeTask(taskId)
    selectedRegion.value = null
    reportDetail.value = null
    if (activeTaskId.value) {
      connect(activeTaskId.value)
    }
  } catch (e) {
    alert('删除失败: ' + (e as Error).message)
  }
}

onMounted(loadTasks)
</script>
