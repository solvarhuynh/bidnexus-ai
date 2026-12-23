import { z } from './validation'

const numberMap = z.record(z.string(), z.number())
const scenarioInputSchema = z.object({
  staff_capacity: z.number().int(),
  equipment_capacity: z.number().int(),
  budget_vnd: z.number().int().nullable(),
  workload_bps: z.number().int(),
  minimum_margin_bps: z.number().int(),
  cost_deltas_vnd: numberMap,
  forced_ids: z.array(z.string()),
  locked_ids: z.array(z.string()),
  withdrawn_ids: z.array(z.string()),
})

const catalogSchema = z.object({
  dataset: z.object({
    version: z.number().int(), seed: z.number().int(), synthetic: z.literal(true),
    generated_companies: z.number().int(), generated_tenders: z.number().int(),
  }),
  defaults: scenarioInputSchema,
  bids: z.array(z.object({
    id: z.string(), revenue_vnd: z.number(), cost_vnd: z.number(),
    staff: z.number(), equipment: z.number(),
    window: z.object({ start: z.string(), end: z.string() }),
  })),
  companies: z.array(z.object({
    id: z.string(), staff: z.number(), similar_contracts: z.number(), consent: z.boolean(),
  })),
  requirements: z.object({ minimum_staff: z.number(), minimum_similar_contracts: z.number() }),
  requirement_sources: z.array(z.object({
    evidence_id: z.string(), version: z.literal(1), page_number: z.number().positive(),
    path: z.literal('/api/v1/demo/documents/sample'), file_hash: z.string(),
  })).default([]),
})

const portfolioSchema = z.object({
  status: z.string(), selected: z.array(z.string()),
  profit_vnd: z.number().nullable(), revenue_vnd: z.number().nullable(),
  cost_vnd: z.number().nullable(), peak_staff: z.number().nullable(),
  peak_equipment: z.number().nullable(), margin_bps: z.number().nullable(),
  floor_prices_vnd: numberMap, reasons: z.array(z.string()), elapsed_ms: z.number(),
  diagnostics: z.array(z.object({
    code: z.string(), bid_ids: z.array(z.string()),
    required: z.number().nullable().optional(), available: z.number().nullable().optional(),
  })).optional(),
})

const conditionSchema = z.object({
  rule_id: z.string(), key: z.string(), unit: z.string(), minimum: z.number(), scope: z.string(),
  mandatory: z.boolean(), member_ids: z.array(z.string()), status: z.string(),
  actual_minimum: z.number().nullable(), code: z.string(), evidence_ids: z.array(z.string()),
})

const evaluationSchema = z.object({
  member_ids: z.array(z.string()), status: z.string(),
  conditions: z.array(conditionSchema), rule_version: z.string(), reasons: z.array(z.string()),
})

const consortiumSchema = z.object({
  status: z.string(), options: z.array(evaluationSchema), anchor: evaluationSchema,
})

const estimateSchema = z.object({
  model_version: z.string(),
  assumptions: z.object({
    workload_units: z.number(), staff: z.number(), equipment: z.number(),
    sla_hours: z.number(), seed: z.number(), samples: z.number(),
  }),
  capacity_units_per_hour: z.number(), estimated_hours: z.number().nullable(),
  shortage_units: z.number(), meets_sla: z.boolean(),
  min_cost_vnd: z.number(), median_cost_vnd: z.number(), max_cost_vnd: z.number(),
  cost_distribution: z.string(),
})

const comparisonSchema = z.object({
  scenario_id: z.string(), calculated_at: z.string(), dataset_version: z.number(),
  input: scenarioInputSchema,
  baseline: portfolioSchema,
  scenario: portfolioSchema,
  consortium: consortiumSchema,
  consortium_baseline: consortiumSchema.optional(),
  consortium_pairs: z.array(evaluationSchema).default([]),
  fair_share: z.object({
    candidates_vnd: numberMap, selected_vnd: numberMap, selected_members: z.array(z.string()),
  }),
  simulation: z.object({ baseline: estimateSchema.nullable(), scenario: estimateSchema.nullable() }),
  changes: z.array(z.string()),
  elapsed_ms: z.number(),
})

const documentSchema = z.object({
  document_id: z.string(), file_hash: z.string(), version: z.number(),
  source: z.string(), synthetic: z.boolean().nullable(), method: z.string(),
  needs_ocr: z.boolean(),
  pages: z.array(z.object({ page_number: z.number(), text: z.string(), needs_ocr: z.boolean() })),
  chunks: z.array(z.object({
    chunk_id: z.string(), document_id: z.string(), page_number: z.number(), text: z.string(),
    start_offset: z.number(), end_offset: z.number(), source: z.string(), version: z.number(),
  })),
  suggestions: z.array(z.object({
    category: z.string(), verification_status: z.literal('UNVERIFIED'),
    evidence: z.object({ chunk_id: z.string(), page_number: z.number(), excerpt: z.string() }),
  })),
  matches: z.array(z.object({
    chunk_id: z.string(), page_number: z.number(), text: z.string(), score: z.number(),
  })),
})

export type DemoCatalog = z.infer<typeof catalogSchema>
export type ScenarioInput = z.infer<typeof scenarioInputSchema>
export type Comparison = z.infer<typeof comparisonSchema>
export type PortfolioDecision = z.infer<typeof portfolioSchema>
export type DocumentAnalysis = z.infer<typeof documentSchema>
export type Evaluation = z.infer<typeof evaluationSchema>
export type Estimate = z.infer<typeof estimateSchema>

const prefix = '/api/v1/demo'

async function request<T>(path: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const response = await fetch(prefix + path, { cache: 'no-store', ...init })
  if (!response.ok) {
    const errors: Record<number, string> = {
      400: 'Dữ liệu yêu cầu không hợp lệ. Kiểm tra lại tệp hoặc tham số.',
      413: 'Tài liệu vượt giới hạn xử lý. Hãy dùng một PDF nhỏ hơn.',
      415: 'Định dạng này không được hỗ trợ. Hãy chọn tệp PDF.',
      422: 'Có tham số ngoài giới hạn hoặc lựa chọn mâu thuẫn. Kiểm tra rồi tính lại.',
    }
    throw new Error(errors[response.status] ?? 'Không xử lý được yêu cầu. Vui lòng thử lại.')
  }

  const parsed = schema.safeParse(await response.json())
  if (!parsed.success) throw new Error('Phản hồi không đúng định dạng dự kiến. Vui lòng thử lại.')
  return parsed.data
}

export function fetchCatalog(signal: AbortSignal) {
  return request('', catalogSchema, { signal })
}

export function calculate(input: ScenarioInput, signal?: AbortSignal) {
  return request('/recalculate', comparisonSchema, {
    method: 'POST', signal,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
}

export function analyzeDocument(file: File | null, query: string) {
  if (!file) {
    const params = new URLSearchParams()
    if (query) params.set('query', query)
    return request('/documents/sample-analysis?' + params, documentSchema)
  }
  const body = new FormData()
  body.set('file', file)
  if (query) body.set('query', query)
  return request('/documents/analyze', documentSchema, { method: 'POST', body })
}
