import { z } from './validation'

const base = '/api/v1/demo/workspace'
const requirementTypes = [
  'personnel', 'equipment', 'similar_contracts', 'certification',
  'working_schedule', 'contract_duration', 'service_quality', 'financial', 'other',
] as const
const ruleFields = z.object({
  requirement_type: z.enum(requirementTypes),
  operator: z.enum(['gte', 'eq', 'lte']).nullable(),
  threshold: z.number().int().nonnegative().nullable(),
  unit: z.string().nullable(),
  mandatory: z.boolean(),
  applicability: z.enum(['AGGREGATE', 'PER_MEMBER', 'PER_WORK_SHARE']).nullable(),
  work_share: z.string().nullable().optional(),
})
const requirementSchema = ruleFields.extend({
  requirement_id: z.string(),
  tender_id: z.string(),
  document_id: z.string(),
  document_version: z.number().int(),
  page_number: z.number().int(),
  evidence_text: z.string(),
  verification_status: z.enum(['UNVERIFIED', 'VERIFIED', 'REJECTED']),
  verified_by: z.string().nullable(),
  verified_at: z.iso.datetime({ offset: true }).nullable(),
  requirement_version: z.number().int(),
})
const summarySchema = z.object({
  id: z.string(),
  title: z.string(),
  status: z.string(),
  document_version: z.number().int(),
  synthetic: z.boolean(),
  mandatory_count: z.number().int(),
  verified_count: z.number().int(),
  missing_count: z.number().int(),
})
const tenderSchema = summarySchema.extend({
  document_id: z.string(),
  revision: z.number().int(),
  file_hash: z.string(),
  needs_ocr: z.boolean(),
  review_complete: z.boolean(),
  requirements: z.array(requirementSchema),
  pages: z.array(z.object({ page_number: z.number().int(), text: z.string(), needs_ocr: z.boolean() })),
})
const week = z.object({ week: z.iso.date(), staff: z.number(), equipment: z.number() })
const consent = z.object({
  recipient: z.string(),
  shared_fields: z.array(z.string()),
  window: z.object({ start: z.string(), end: z.string() }),
  purpose: z.string().optional(),
  revoked_at: z.string().nullable().optional(),
})
const companySchema = z.object({
  id: z.string(),
  weeks: z.array(week),
  commitments: z.array(week.extend({ contract_id: z.string() })),
  similar_contracts: z.number().nullable(),
  labor_rate_vnd: z.number(),
  equipment_rate_vnd: z.number(),
  material_rate_vnd: z.number(),
  fixed_overhead_vnd: z.number(),
  transportation_rate_vnd: z.number().optional(),
  contingency_bps: z.number().optional(),
  consent: consent.nullable().optional(),
  conflicted: z.boolean().optional(),
})
const tenderPlanSchema = z.object({
  tender_id: z.string(),
  start_week: z.iso.date(),
  weeks: z.number(),
  workload_units: z.number(),
  revenue_vnd: z.number(),
  hours_per_week: z.number(),
  units_per_person_hour: z.number(),
  units_per_equipment_hour: z.number(),
  cost_adjustment_vnd: z.number(),
  cost_variation_bps: z.number().optional(),
  risk_seed: z.number().optional(),
  risk_samples: z.number().optional(),
  consortia: z.array(z.object({
    id: z.string(),
    members: z.array(z.object({
      company_id: z.string(),
      workload_bps: z.number(),
      revenue_bps: z.number(),
      work_share: z.string().nullable().optional(),
    })),
  })),
})
const decisionInput = z.object({
  anchor_id: z.string(),
  companies: z.array(companySchema),
  tenders: z.array(tenderPlanSchema),
  minimum_margin_bps: z.number(),
  budget_vnd: z.number().nullable(),
  withdrawn_ids: z.array(z.string()),
  forced_ids: z.array(z.string()),
  excluded_ids: z.array(z.string()),
  locked_ids: z.array(z.string()),
})
const whatIf = z.object({ tender_id: z.string(), requirement_id: z.string(), threshold: z.number().int() })

const conditionSchema = z.object({
  requirement_id: z.string(),
  status: z.string(),
  code: z.string(),
  mandatory: z.boolean(),
  actual_minimum: z.number().nullable().optional(),
})
const costBreakdown = z.object({
  labor_vnd: z.number(), equipment_vnd: z.number(), materials_vnd: z.number(),
  fixed_overhead_vnd: z.number(), transportation_vnd: z.number(), contingency_vnd: z.number(),
  cost_adjustment_vnd: z.number(), total_vnd: z.number(),
})
const allocation = z.object({
  company_id: z.string(), week: z.iso.date(), workload_units: z.number(),
  required_staff: z.number(), required_equipment: z.number(),
  // An unconfirmed partner has no capacity row. Keep that distinction visible
  // instead of rejecting the complete scenario response at the UI boundary.
  available_staff: z.number().nullable(), available_equipment: z.number().nullable(),
  staff_shortage: z.number().nullable(), equipment_shortage: z.number().nullable(),
  conflicts: z.array(z.string()),
  estimated_hours: z.number().nullable(), sla_hours: z.number(), meets_sla: z.boolean(),
  // Capacity simulation diagnostics. These fields were added after the initial
  // workspace contract, so keep them optional for previously persisted results.
  available_hours_estimate: z.number().nullable().optional(),
  available_throughput_units_per_hour: z.number().nullable().optional(),
  shortage_units: z.number().nullable().optional(),
})
const alternativeSchema = z.object({
  id: z.string(),
  member_ids: z.array(z.string()),
  shares: z.array(tenderPlanSchema.shape.consortia.element.shape.members.element),
  eligibility: z.string(),
  conditions: z.array(conditionSchema),
  cost_vnd: z.number().nullable(),
  revenue_vnd: z.number().nullable(),
  profit_vnd: z.number().nullable(),
  floor_price_vnd: z.number().nullable(),
  reasons: z.array(z.string()),
  weeks: z.array(allocation),
  cost_breakdown: costBreakdown.nullable(),
  margin_bps: z.number().nullable().optional(),
  warnings: z.array(z.string()),
  cost_risk: z.object({
    seed: z.number(), cost_variation_bps: z.number(), samples: z.number(), distribution: z.string(),
    p10_vnd: z.number(), p50_vnd: z.number(), p90_vnd: z.number(),
  }).nullable(),
})
const tenderResult = z.object({
  tender_id: z.string(),
  title: z.string().optional(),
  eligibility: z.string(),
  alternatives: z.array(alternativeSchema),
  selection_reason: z.string(),
})
const resultSummary = z.object({
  status: z.string(),
  selected: z.array(z.string()),
  selected_tender_ids: z.array(z.string()),
  profit_vnd: z.number().nullable(),
})
const resultSchema = resultSummary.extend({
  elapsed_ms: z.number(),
  optimisation_ms: z.number(),
  tenders: z.array(tenderResult),
  capacity: z.array(z.object({
    company_id: z.string(), week: z.iso.date(), total_staff: z.number(), total_equipment: z.number(),
    allocated_staff: z.number(), allocated_equipment: z.number(), available_staff: z.number(),
    available_equipment: z.number(), conflicts: z.array(z.string()),
    overallocated_staff: z.number(), overallocated_equipment: z.number(),
  })),
  reasons: z.array(z.string()).optional(),
})
const scenarioSummary = z.object({
  scenario_id: z.string(),
  version: z.number().int(),
  status: z.string(),
  actor: z.string(),
  created_at: z.iso.datetime({ offset: true }),
})
const scenarioVersion = scenarioSummary.extend({
  parent_version: z.number().nullable(),
  processing_ms: z.number(),
  restored_from_version: z.number().int().optional(),
  input: decisionInput,
  what_if: z.array(whatIf),
  result: resultSchema,
  requirements: z.array(z.object({
    tender_id: z.string(), title: z.string(), document_version: z.number(), synthetic: z.boolean(),
    requirements: z.array(requirementSchema),
  })),
  approval: z.object({
    status: z.string(), actor: z.string(), occurred_at: z.iso.datetime({ offset: true }),
    reason: z.string().nullable(),
  }).nullable(),
  comparison: z.object({
    baseline_version: z.number(), current_version: z.number(), changed_inputs: z.array(z.string()),
    baseline: resultSummary, current: resultSummary,
    changes: z.array(z.object({ tender_id: z.string(), before: tenderResult.nullable(), after: tenderResult.nullable() })),
  }),
})

export type Requirement = z.infer<typeof requirementSchema>
export type RuleFields = z.infer<typeof ruleFields>
export type TenderSummary = z.infer<typeof summarySchema>
export type TenderDetail = z.infer<typeof tenderSchema>
export type DecisionInput = z.infer<typeof decisionInput>
export type CompanyPlan = z.infer<typeof companySchema>
export type TenderPlan = z.infer<typeof tenderPlanSchema>
export type WhatIf = z.infer<typeof whatIf>
export type ScenarioSummary = z.infer<typeof scenarioSummary>
export type ScenarioVersion = z.infer<typeof scenarioVersion>
export type Alternative = z.infer<typeof alternativeSchema>
export type Allocation = z.infer<typeof allocation>

const errorLabels: Record<string, string> = {
  INVALID_INPUT: 'Kiểm tra dữ liệu vừa nhập và thử lại.',
  WORKSPACE_DISABLED: 'Luồng nhập hồ sơ cần bản chạy nội bộ.',
  WORKSPACE_SESSION_REQUIRED: 'Phiên làm việc đã hết hạn. Tải lại trang để mở phiên mới.',
  WORKSPACE_STORAGE_UNAVAILABLE: 'Chưa truy cập được nơi lưu hồ sơ và kịch bản.',
  ORIGIN_FORBIDDEN: 'Không thể xác thực nguồn yêu cầu.',
  REQUEST_TOO_LARGE: 'Dữ liệu gửi vượt kích thước cho phép.',
  EVIDENCE_NOT_ON_SOURCE_PAGE: 'Đoạn trích phải khớp nguyên văn trên trang đã chọn.',
  EVIDENCE_ALREADY_ATTACHED: 'Đoạn trích này đã có trên hồ sơ.',
  MANDATORY_REVIEW_INCOMPLETE: 'Xác minh các điều khoản bắt buộc trước khi hoàn tất rà soát.',
  WORK_SHARE_SCOPE_INVALID: 'Nhập mã phần việc khi có yêu cầu áp dụng theo phần việc.',
  RESTRICTIVE_CHECK_NEEDS_TEXT: 'Hồ sơ còn trang cần OCR nên chưa kiểm được điều khoản.',
  SCENARIO_VERSION_CONFLICT: 'Có phiên bản mới hơn. Mở bản mới nhất để tính lại.',
  INVALID_APPROVAL_TRANSITION: 'Trạng thái duyệt đã thay đổi. Tải lại kết quả trước khi thao tác.',
  WHAT_IF_REQUIREMENT_NOT_IN_CURRENT_DOCUMENT: 'Giả định đang trỏ đến phiên bản PDF cũ. Xóa rồi chọn lại điều khoản.',
  WHAT_IF_REQUIRES_VERIFIED_THRESHOLD: 'Chỉ mô phỏng ngưỡng của điều khoản đã xác minh.',
  SCENARIO_LOCK_REQUIRES_FEASIBLE_BASELINE: 'Cần một kết quả cơ sở khả thi để giữ lựa chọn.',
}

async function request<T>(path: string, schema: z.ZodType<T>, init?: RequestInit) {
  const response = await fetch(base + path, { cache: 'no-store', ...init })
  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null)
    const detail = z.object({ detail: z.string() }).safeParse(payload)
    const fallback = response.status === 409 ? 'Dữ liệu đã thay đổi. Hãy tải lại rồi thử lại.' :
      'Yêu cầu chưa thực hiện được (' + response.status + ').'
    throw new WorkflowError(detail.success ? errorLabels[detail.data.detail] ??
      (/^[A-Z_]+$/.test(detail.data.detail) ? fallback : detail.data.detail) : fallback, response.status)
  }
  const data = schema.safeParse(await response.json())
  if (!data.success) throw new Error('Phản hồi không khớp với dữ liệu của giao diện.')
  return data.data
}

export class WorkflowError extends Error {
  constructor(message: string, readonly status: number) { super(message) }
}

function json(body: unknown): RequestInit {
  return { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }
}

const pathFor = (id: string, version?: number) =>
  '/scenarios/' + encodeURIComponent(id) + (version === undefined ? '' : '/' + version)
const tenderPath = (id: string) => '/tenders/' + encodeURIComponent(id)
const get = (signal?: AbortSignal) => ({ signal })

export const openWorkspace = (signal?: AbortSignal) => request('/session', z.object({ active: z.literal(true) }), get(signal))
export const listTenders = (signal?: AbortSignal) => request('/tenders', z.array(summarySchema), get(signal))
export const readTender = (id: string, signal?: AbortSignal) => request(tenderPath(id), tenderSchema, get(signal))
export function addSample(staff: number) {
  const query = new URLSearchParams({ staff: String(staff), title: 'Hồ sơ vệ sinh mẫu · ' + staff + ' người' })
  return request('/tenders/sample?' + query, tenderSchema, { method: 'POST' })
}

export function uploadTender(file: File, title: string, synthetic: boolean, selected?: TenderDetail) {
  const body = new FormData()
  body.set('file', file)
  const query = new URLSearchParams({ synthetic: String(synthetic) })
  if (selected) query.set('revision', String(selected.revision))
  else if (title) query.set('title', title)
  return request((selected ? tenderPath(selected.id) + '/documents' : '/tenders') + '?' + query,
    tenderSchema, { method: 'POST', body })
}

export const verifyRequirement = (
  tender: TenderDetail, requirementId: string, actor: string, fields: RuleFields,
  verification_status: 'VERIFIED' | 'REJECTED',
) => request(tenderPath(tender.id) + '/requirements/' + encodeURIComponent(requirementId) + '/verify',
  tenderSchema, json({ revision: tender.revision, actor, ...fields, verification_status }))

export const addEvidence = (tender: TenderDetail, page_number: number, evidence_text: string) =>
  request(tenderPath(tender.id) + '/requirements', tenderSchema,
    json({ revision: tender.revision, page_number, evidence_text }))

export const completeReview = (tender: TenderDetail, actor: string) =>
  request(tenderPath(tender.id) + '/review', tenderSchema,
    json({ revision: tender.revision, actor, complete: true }))

const restrictiveSchema = z.object({
  flags: z.array(z.object({
    rule_id: z.string(), severity: z.enum(['low', 'medium', 'high']), requirement_id: z.string(),
    page_number: z.number().int(), explanation: z.string(), legal_basis: z.string(),
  })),
  checked_requirements: z.number().int(),
  draft: z.string().nullable(),
})
export const checkRestrictive = (id: string, context: {
  budget_vnd: number; duration_weeks: number
  estimated_headcount: number | null; estimated_equipment_units: number | null
}) => request(tenderPath(id) + '/restrictive-check', restrictiveSchema, json(context))

export const pdfUrl = (id: string, version: number, page?: number) =>
  base + tenderPath(id) + '/documents/' + version + '/pdf' + (page ? '#page=' + page : '')

export const listScenarios = (signal?: AbortSignal) => request('/scenarios', z.array(scenarioSummary), get(signal))
export const scenarioHistory = (id: string, signal?: AbortSignal) =>
  request(pathFor(id), z.array(scenarioSummary), get(signal))
export const readScenario = (id: string, version: number, signal?: AbortSignal) =>
  request(pathFor(id, version), scenarioVersion, get(signal))

export const calculateScenario = (
  actor: string, input: DecisionInput, what_if: WhatIf[], parent: ScenarioVersion | null,
) => request('/scenarios', scenarioVersion, json({
  actor, input, what_if, ...(parent ? { scenario_id: parent.scenario_id, parent_version: parent.version } : {}),
}))

export const undoScenario = (scenario: ScenarioVersion, actor: string, head_version: number) =>
  request(pathFor(scenario.scenario_id, scenario.version) + '/undo', scenarioVersion, json({ actor, head_version }))

export const decideScenario = (
  scenario: ScenarioVersion, actor: string, action: 'SUBMIT' | 'APPROVE' | 'REJECT', reason: string,
) => request(pathFor(scenario.scenario_id, scenario.version) + '/approval', scenarioVersion,
  json({ actor, action, ...(reason.trim() ? { reason: reason.trim() } : {}) }))

export const exportUrl = (scenario: ScenarioVersion) =>
  base + pathFor(scenario.scenario_id, scenario.version) + '/export'
