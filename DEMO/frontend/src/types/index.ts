export interface Task {
  id: string
  filename: string
  status: 'pending' | 'parsing' | 'labeling' | 'generating' | 'done' | 'failed'
  total_cases: number
  created_at: string
}

export interface ProgressState {
  status: string
  total_cases: number
  parsed_cases: number
  labeled_cases: number
  current_stage_detail: string
  reports_done: number
  reports_total: number
  error_message: string
}

export interface ReportSummary {
  region: string
  case_count: number
  status: 'pending' | 'generating' | 'done' | 'failed' | 'skipped'
}

export interface ReportDetail {
  region: string
  case_count: number
  chapter1: string
  chapter2: string
  chapter3: string
  chapter4: string
  full_report: string
  status: string
}
