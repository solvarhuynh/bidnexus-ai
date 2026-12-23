import { z } from './validation'

const controlsSchema = z.object({
  staff_capacity: z.number().int(),
  alpha_bps: z.number().int(),
  backup_staff: z.number().int(),
  win_shift_bps: z.number().int(),
})
const metricsSchema = z.object({
  scenarios: z.number(),
  expected_profit_vnd: z.number(),
  profit_p10_vnd: z.number(),
  profit_p90_vnd: z.number(),
  expected_wins_milli: z.number(),
  overflow_probability_bps: z.number(),
  expected_backup_cost_vnd: z.number(),
})
const planSchema = z.object({
  input: controlsSchema,
  synthetic: z.literal(true),
  status: z.string(),
  cautious: metricsSchema,
  chosen: metricsSchema,
  within_limit: z.boolean(),
  backup_cost_per_person_week_vnd: z.number(),
  overflow_penalty_vnd: z.number(),
  weeks: z.array(z.object({
    week: z.iso.date(), cautious_overflow_bps: z.number(), chosen_overflow_bps: z.number(),
  })),
  tenders: z.array(z.object({
    id: z.string(), budget_vnd: z.number(), cost_vnd: z.number(), staff: z.number(),
    weeks: z.array(z.iso.date()),
    prices: z.array(z.object({
      option_id: z.string(), price_ratio_bps: z.number(), price_vnd: z.number(),
      win_probability_bps: z.number(), expected_profit_vnd: z.number(),
    })),
    cautious_option: z.string().nullable(),
    chosen_option: z.string().nullable(),
    excluded_reason: z.string().nullable(),
  })),
})

export type RiskControls = z.infer<typeof controlsSchema>
export type RiskMetrics = z.infer<typeof metricsSchema>
export type RiskPlan = z.infer<typeof planSchema>

async function request<T>(path: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/v1/demo/opportunities' + path, { cache: 'no-store', ...init })
  if (!response.ok) throw new Error(response.status === 422
    ? 'Có thông số ngoài giới hạn. Kiểm tra rồi tính lại.' : 'Chưa tính được danh mục. Thử lại sau ít phút.')
  const parsed = schema.safeParse(await response.json())
  if (!parsed.success) throw new Error('Phản hồi không đúng định dạng dự kiến. Vui lòng thử lại.')
  return parsed.data
}

export const fetchRiskDefaults = (signal: AbortSignal) => request('/defaults', controlsSchema, { signal })
export const planRisk = (controls: RiskControls, signal?: AbortSignal) => request('/plan', planSchema, {
  method: 'POST', signal, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(controls),
})
