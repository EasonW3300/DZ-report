<template>
  <div class="w-[220px] bg-[#1a1a2e] text-white flex flex-col h-full border-r border-gray-700">
    <div class="p-4 border-b border-white/10">
      <div class="text-[15px] font-semibold mb-3">📋 案例列表</div>
      <label class="block w-full p-2.5 bg-gradient-to-br from-[#0f3460] to-[#16213e] text-white border border-dashed border-white/30 rounded-lg cursor-pointer text-center text-[13px] hover:border-white/60 transition-colors">
        + 上传新案例
        <input type="file" accept=".xlsx,.xls" class="hidden" @change="onFileChange" />
      </label>
    </div>
    <div class="flex-1 overflow-y-auto">
      <div
        v-for="task in tasks"
        :key="task.id"
        class="px-4 py-3 cursor-pointer transition-colors group"
        :class="task.id === activeTaskId ? 'bg-[rgba(15,52,96,0.6)] border-l-3 border-[#4fc3f7]' : 'hover:bg-white/5 border-l-3 border-transparent'"
        @click="$emit('select', task.id)"
      >
        <div class="flex items-center justify-between">
          <div class="font-medium text-[13px]">案例 {{ taskIndex(task.id) }}</div>
          <button
            class="opacity-0 group-hover:opacity-100 text-white/40 hover:text-red-400 transition-all text-[14px] leading-none p-0.5"
            title="删除"
            @click.stop="confirmDelete(task.id)"
          >✕</button>
        </div>
        <div class="text-[11px] opacity-70 mt-0.5 truncate">{{ task.filename }}</div>
        <div class="text-[11px] mt-0.5" :class="statusColor(task.status)">
          {{ statusText(task.status) }}
        </div>
      </div>
    </div>

    <div v-if="showConfirm" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50" @click.self="showConfirm = false">
      <div class="bg-[#1a1a2e] border border-white/20 rounded-xl p-6 w-[320px] shadow-2xl">
        <div class="text-[15px] font-semibold mb-3">确认删除</div>
        <div class="text-[13px] text-white/70 mb-5">确认删除该案例分析吗？删除后数据将无法恢复。</div>
        <div class="flex gap-3 justify-end">
          <button class="px-4 py-2 text-[13px] rounded-lg bg-white/10 hover:bg-white/20 transition-colors" @click="showConfirm = false">取消</button>
          <button class="px-4 py-2 text-[13px] rounded-lg bg-red-500 hover:bg-red-600 transition-colors text-white" @click="doDelete">确定</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { Task } from '../types'

const props = defineProps<{ tasks: Task[]; activeTaskId: string | null }>()
const emit = defineEmits<{ select: [id: string]; upload: [file: File]; remove: [id: string] }>()

const showConfirm = ref(false)
const pendingDeleteId = ref<string | null>(null)

function taskIndex(id: string) {
  return props.tasks.findIndex(t => t.id === id) + 1
}

function statusText(status: string) {
  const map: Record<string, string> = {
    pending: '● 等待中', parsing: '● 解析中', labeling: '● 打标中',
    generating: '● 生成中', done: '✓ 已完成', failed: '✗ 失败',
  }
  return map[status] || status
}

function statusColor(status: string) {
  if (status === 'done') return 'text-green-400'
  if (status === 'failed') return 'text-red-400'
  return 'text-[#4fc3f7]'
}

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) {
    emit('upload', file)
    input.value = ''
  }
}

function confirmDelete(id: string) {
  pendingDeleteId.value = id
  showConfirm.value = true
}

function doDelete() {
  if (pendingDeleteId.value) {
    emit('remove', pendingDeleteId.value)
  }
  showConfirm.value = false
  pendingDeleteId.value = null
}
</script>
