<template>
  <div class="report-card p-6 bg-white my-4 mx-auto rounded-xl shadow-[0_8px_30px_rgba(0,0,0,0.12)]">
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
    <div class="report-body" v-html="renderedHtml"></div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps<{ region: string; caseCount: number; content: string }>()
defineEmits<{ close: [] }>()

const renderedHtml = computed(() => {
  const title = `# ${props.region}违纪违法案件总结报告\n\n`
  const fullText = title + convertToMarkdown(props.content || '')
  return marked.parse(fullText) as string
})

function convertToMarkdown(text: string): string {
  const lines = text.split('\n')
  const result: string[] = []
  for (const line of lines) {
    const trimmed = line.trim()
    if (/^[一二三四五六七八九十]+、/.test(trimmed)) {
      const colonIdx = trimmed.search(/[：:]/)
      if (colonIdx > 0) {
        result.push('## ' + trimmed.slice(0, colonIdx))
        result.push(trimmed.slice(colonIdx + 1).trim())
      } else {
        result.push('## ' + trimmed)
      }
    } else if (/^（[一二三四五六七八九十]+）/.test(trimmed)) {
      const colonIdx = trimmed.search(/[：:]/)
      if (colonIdx > 0) {
        result.push('### ' + trimmed.slice(0, colonIdx))
        result.push(trimmed.slice(colonIdx + 1).trim())
      } else {
        result.push('### ' + trimmed)
      }
    } else {
      result.push(line)
    }
  }
  return result.join('\n')
}

function downloadWord() {
  const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="utf-8"><style>body{font-family:宋体;font-size:20px;line-height:1.8}h1{text-align:center;font-size:28px;font-weight:bold}h2{font-size:22px;font-weight:bold;border-left:3px solid #0f3460;padding-left:8px;margin:12px 0}h3{font-size:20px;font-weight:bold;margin:8px 0}p{text-indent:2em;margin:8px 0}</style></head><body>${renderedHtml.value}</body></html>`
  const blob = new Blob([html], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `儋州市${props.region}案件总结报告.docx`
  a.click()
  URL.revokeObjectURL(url)
}
</script>
