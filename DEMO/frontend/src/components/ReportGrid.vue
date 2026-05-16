<template>
  <div class="p-5">
    <div class="text-[15px] font-semibold text-[#1a1a2e] mb-4">📊 案件总结报告</div>

    <div class="mb-3">
      <div class="text-[12px] text-gray-400 mb-2 font-medium">镇</div>
      <div class="grid grid-cols-4 gap-2">
        <button v-for="town in towns" :key="town.region"
                class="p-2.5 rounded-lg text-left text-[12px] transition-colors"
                :class="btnClass(town)"
                :disabled="town.status !== 'done'"
                @click="town.status === 'done' && $emit('select', town.region)">
          <div class="font-medium" :class="town.status === 'done' ? 'text-[#0f3460]' : 'text-gray-400'">{{ town.region }}</div>
          <div class="text-[11px] mt-0.5" :class="subTextClass(town)">{{ subText(town) }}</div>
        </button>
      </div>
    </div>

    <div>
      <div class="text-[12px] text-gray-400 mb-2 font-medium">办事处</div>
      <div class="grid grid-cols-3 gap-2">
        <button v-for="office in offices" :key="office.region"
                class="p-2.5 rounded-lg text-left text-[12px] transition-colors"
                :class="btnClass(office)"
                :disabled="office.status !== 'done'"
                @click="office.status === 'done' && $emit('select', office.region)">
          <div class="font-medium" :class="office.status === 'done' ? 'text-[#0f3460]' : 'text-gray-400'">{{ office.region }}</div>
          <div class="text-[11px] mt-0.5" :class="subTextClass(office)">{{ subText(office) }}</div>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ReportSummary } from '../types'

const TOWNS = ['那大镇','和庆镇','南丰镇','大成镇','雅星镇','兰洋镇','光村镇','木棠镇','海头镇','峨蔓镇','王五镇','白马井镇','中和镇','排浦镇','东成镇','新州镇']
const OFFICES = ['干冲区办事处','新英湾区办事处','三都区办事处']

const props = defineProps<{ reports: ReportSummary[] }>()
defineEmits<{ select: [region: string] }>()

function findReport(region: string): ReportSummary {
  return props.reports.find(r => r.region === region) || { region, case_count: 0, status: 'pending' as const }
}

const towns = computed(() => TOWNS.map(findReport))
const offices = computed(() => OFFICES.map(findReport))

function btnClass(report: ReportSummary) {
  if (report.status === 'done') return 'bg-white border border-[#0f3460] hover:bg-blue-50 cursor-pointer'
  if (report.status === 'generating') return 'bg-gray-50 border border-gray-200 cursor-not-allowed'
  if (report.status === 'skipped') return 'bg-gray-50 border border-dashed border-gray-200 cursor-not-allowed'
  return 'bg-gray-50 border border-gray-200 cursor-not-allowed'
}

function subText(report: ReportSummary) {
  if (report.status === 'done') return `${report.case_count}件案件`
  if (report.status === 'generating') return '生成中...'
  if (report.status === 'skipped') return '0件案件'
  if (report.status === 'failed') return '生成失败'
  return '等待中'
}

function subTextClass(report: ReportSummary) {
  if (report.status === 'done') return 'text-gray-400'
  if (report.status === 'failed') return 'text-red-400'
  return 'text-gray-300'
}
</script>
