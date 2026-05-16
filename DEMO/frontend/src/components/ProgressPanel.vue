<template>
  <div v-if="progress" class="p-5 border-b border-gray-200 bg-white">
    <div class="flex items-center justify-between mb-3">
      <div class="text-[15px] font-semibold text-[#1a1a2e]">
        {{ isDone ? '✓ 处理完成' : '⏳ 处理进度' }}
      </div>
      <div class="text-[12px] text-gray-400">{{ filename }}</div>
    </div>

    <div v-if="!isDone" class="mb-2.5">
      <div class="bg-gray-200 rounded-[10px] h-2 overflow-hidden">
        <div class="h-full bg-gradient-to-r from-[#0f3460] to-[#4fc3f7] rounded-[10px] transition-all duration-300"
             :style="{ width: progressPercent + '%' }"></div>
      </div>
    </div>

    <div class="flex gap-1 mb-2.5">
      <span v-for="(stage, idx) in stages" :key="idx"
            class="px-2.5 py-1 rounded-xl text-[11px]"
            :class="stageClass(idx)">
        {{ stage.label }}
      </span>
    </div>

    <div class="text-[12px] text-gray-500 bg-gray-50 px-3 py-2 rounded-md">
      {{ progress.current_stage_detail || '等待处理...' }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ProgressState } from '../types'

const props = defineProps<{ progress: ProgressState | null; filename?: string }>()

const isDone = computed(() => props.progress?.status === 'done' || props.progress?.status === 'failed')

const stages = [
  { key: 'parsing', label: 'Excel解析' },
  { key: 'labeling', label: '分类打标' },
  { key: 'generating', label: '报告生成' },
]

const stageOrder = ['pending', 'parsing', 'labeling', 'generating', 'done', 'failed']

function stageClass(idx: number) {
  if (!props.progress) return 'bg-gray-100 text-gray-400'
  const currentIdx = stageOrder.indexOf(props.progress.status)
  if (idx < currentIdx) return 'bg-green-100 text-green-700'
  if (idx === currentIdx && !isDone.value) return 'bg-[#4fc3f7] text-white'
  return 'bg-gray-100 text-gray-400'
}

const progressPercent = computed(() => {
  if (!props.progress) return 0
  const s = props.progress
  if (s.status === 'done') return 100
  if (s.status === 'parsing') return s.total_cases ? (s.parsed_cases / s.total_cases) * 33 : 10
  if (s.status === 'labeling') return s.total_cases ? 33 + (s.labeled_cases / s.total_cases) * 33 : 43
  if (s.status === 'generating') return s.reports_total ? 66 + (s.reports_done / s.reports_total) * 34 : 76
  return 0
})
</script>
