<template>
  <div class="p-6 bg-white m-4 rounded-xl border border-gray-200 shadow-sm">
    <div class="flex items-center justify-between mb-4 pb-3 border-b-2 border-[#0f3460]">
      <div>
        <div class="text-lg font-bold text-[#1a1a2e]">儋州市{{ region }}案件总结报告</div>
        <div class="text-[12px] text-gray-400 mt-1">共 {{ caseCount }} 件案件</div>
      </div>
      <div class="flex gap-2">
        <button @click="downloadWord" class="px-4 py-1.5 bg-[#27ae60] text-white rounded-md text-[12px] hover:bg-[#219a52]">📥 下载Word</button>
        <button @click="$emit('close')" class="px-4 py-1.5 bg-gray-100 text-gray-500 rounded-md text-[12px] hover:bg-gray-200">✕ 关闭</button>
      </div>
    </div>
    <div class="leading-relaxed text-[13px] text-gray-700 whitespace-pre-wrap">{{ content }}</div>
  </div>
</template>

<script setup lang="ts">
const props = defineProps<{ region: string; caseCount: number; content: string }>()
defineEmits<{ close: [] }>()

function downloadWord() {
  const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="utf-8"><title>儋州市${props.region}案件总结报告</title></head><body>${props.content.replace(/\n/g, '<br>')}</body></html>`
  const blob = new Blob([html], { type: 'application/msword' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `儋州市${props.region}案件总结报告.doc`
  a.click()
  URL.revokeObjectURL(url)
}
</script>
