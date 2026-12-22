import type { DocumentPickerAsset } from 'expo-document-picker'
import { z } from 'zod'

const endpoint = 'https://trungnghia1862--bidnexus-ai-web.us-east.modal.run/api/v1/demo'
const input = z.object({
  staff_capacity: z.number(), equipment_capacity: z.number(), budget_vnd: z.number().nullable(),
  workload_bps: z.number(), minimum_margin_bps: z.number(),
  cost_deltas_vnd: z.record(z.string(), z.number()),
  forced_ids: z.array(z.string()), locked_ids: z.array(z.string()), withdrawn_ids: z.array(z.string()),
})
const catalog = z.object({
  defaults: input,
  bids: z.array(z.object({ id: z.string(), staff: z.number(), cost_vnd: z.number(), revenue_vnd: z.number() })),
  companies: z.array(z.object({ id: z.string(), staff: z.number() })),
})
const portfolio = z.object({
  profit_vnd: z.number().nullable(), peak_staff: z.number().nullable(), selected: z.array(z.string()),
  status: z.string(), margin_bps: z.number().nullable(), peak_equipment: z.number().nullable(),
})
const result = z.object({
  input, scenario: portfolio, baseline: portfolio,
  consortium: z.object({ options: z.array(z.object({ member_ids: z.array(z.string()) })) }),
})
const document = z.object({
  needs_ocr: z.boolean(),
  pages: z.array(z.object({ page_number: z.number(), text: z.string() })),
})

export type Catalog = z.infer<typeof catalog>
export type Scenario = z.infer<typeof input>
export type Result = z.infer<typeof result>
export type Analysis = z.infer<typeof document>

async function request<T>(path: string, schema: z.ZodType<T>, options?: RequestInit) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 60000)
  try {
    const response = await fetch(endpoint + path, { ...options, signal: controller.signal })
    if (!response.ok) {
      if (response.status === 413) throw new Error('PDF vượt quá giới hạn xử lý.')
      if (response.status === 422) throw new Error('Kiểm tra lại dữ liệu đầu vào.')
      throw new Error('Yêu cầu thất bại. Vui lòng thử lại.')
    }
    const parsed = schema.safeParse(await response.json())
    if (!parsed.success) throw new Error('Dữ liệu phản hồi không hợp lệ.')
    return parsed.data
  } finally {
    clearTimeout(timer)
  }
}

export const loadCatalog = () => request('', catalog)
export const calculate = (draft: Scenario) => request('/recalculate', result, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(draft),
})

export function analyze(file?: DocumentPickerAsset) {
  if (!file) return request('/documents/sample-analysis', document)
  if (file.size && file.size > 5 * 1024 * 1024) throw new Error('Chọn PDF tối đa 5 MiB.')
  const body = new FormData()
  body.append('file', file.file ?? { uri: file.uri, type: 'application/pdf', name: file.name })
  return request('/documents/analyze', document, { method: 'POST', body })
}
