import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import {
  addEvidence, addSample, calculateScenario, completeReview, decideScenario, exportUrl,
  listScenarios, listTenders, openWorkspace, pdfUrl, readScenario, readTender, scenarioHistory,
  undoScenario, uploadTender, verifyRequirement, WorkflowError,
} from '../lib/workflow'
import type {
  Allocation, Alternative, CompanyPlan, DecisionInput, Requirement, RuleFields, ScenarioVersion,
  TenderDetail, TenderPlan, TenderSummary, WhatIf,
} from '../lib/workflow'
import { GlassSurface } from './glass'
import { NavIcon } from './NavIcon'
import { RestrictiveCheck } from './RestrictiveCheck'
import { Failure, FileDrop, formatBps, formatDate, formatDay, formatMoney, formatNumber, LoadingState, Panel, StatusBadge } from './ui'

const categories: Record<RuleFields['requirement_type'], { label: string; unit: string | null }> = {
  personnel: { label: 'Nhân sự', unit: 'person' },
  equipment: { label: 'Thiết bị', unit: 'equipment_unit' },
  similar_contracts: { label: 'Hợp đồng tương tự', unit: 'contract' },
  certification: { label: 'Chứng chỉ', unit: 'certificate' },
  working_schedule: { label: 'Lịch làm việc', unit: 'hour' },
  contract_duration: { label: 'Thời hạn hợp đồng', unit: 'week' },
  service_quality: { label: 'Mức dịch vụ (SLA)', unit: 'hour' },
  financial: { label: 'Tài chính', unit: 'vnd' },
  other: { label: 'Điều kiện khác', unit: null },
}
const labels: Record<string, string> = {
  CALCULATED: 'Đã tính', DRAFT: 'Bản nháp', PENDING_APPROVAL: 'Chờ duyệt',
  APPROVED: 'Đã duyệt', REJECTED: 'Đã từ chối', VERIFIED: 'Đã xác minh',
  NEEDS_OCR: 'Cần OCR', NEEDS_VERIFICATION: 'Chờ xác minh', READY_FOR_EVALUATION: 'Sẵn sàng đánh giá',
  UPLOADED: 'Đã tải', PROCESSING: 'Đang xử lý', ELIGIBLE: 'Đủ điều kiện', NOT_ELIGIBLE: 'Chưa đủ điều kiện',
}
const units: Record<string, string> = {
  person: 'người', equipment_unit: 'thiết bị', contract: 'hợp đồng', certificate: 'chứng chỉ',
  hour: 'giờ', week: 'tuần', vnd: '₫',
}
const operators = { gte: 'ít nhất', eq: 'bằng', lte: 'tối đa' } as const

function ruleSentence(item: RuleFields) {
  if (item.threshold === null || item.operator === null) return 'chưa có ngưỡng'
  const amount = item.unit === 'vnd' ? formatMoney(item.threshold) :
    formatNumber(item.threshold) + (item.unit ? ' ' + (units[item.unit] ?? item.unit) : '')
  return operators[item.operator] + ' ' + amount
}

const tenderKey = (id: string) => ['workspace-tender', id]
const versionKey = (ref: Pick<ScenarioVersion, 'scenario_id' | 'version'>) =>
  ['workspace-version', ref.scenario_id, ref.version]

function WorkflowStatus({ status }: { status: string }) {
  if (!labels[status]) return <StatusBadge status={status} />
  const tone = ['APPROVED', 'VERIFIED', 'READY_FOR_EVALUATION', 'ELIGIBLE'].includes(status) ? 'good' :
    ['REJECTED', 'NOT_ELIGIBLE'].includes(status) ? 'bad' : 'warn'
  return <span className={'badge badge-' + tone} title={status}>{labels[status]}</span>
}

function NumberInput({ label, value, onChange, min = 0, max, step = 1, hideLabel = false }: {
  label: string
  value: number | null
  onChange: (next: number | null) => void
  min?: number
  max?: number
  step?: number
  hideLabel?: boolean
}) {
  const readable = label.includes('₫') && value !== null && Math.abs(value) >= 1_000_000
  return <label className="field"><span className={hideLabel ? 'sr-only' : undefined}>{label}</span>
    <input type="number" min={min} max={max} step={step} value={value ?? ''}
      onChange={event => onChange(Number.isFinite(event.target.valueAsNumber) ? event.target.valueAsNumber : null)} />
    {readable && <small className="field-hint" aria-hidden="true">{formatMoney(value)}</small>}
  </label>
}

function UploadForm({ upload, selected, pending }: {
  upload: (file: File, title: string, synthetic: boolean, selected?: TenderDetail) => void
  selected?: TenderDetail
  pending: boolean
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const file = form.get('file')
    if (file instanceof File && file.size > 0) {
      upload(file, String(form.get('title') ?? ''), form.get('synthetic') === 'on', selected)
    }
  }
  return <form className="document-form" onSubmit={submit}>
    <FileDrop label={selected ? 'PDF phiên bản mới' : 'Hồ sơ mời thầu (PDF)'} name="file" required disabled={pending} />
    {!selected && <label className="field">Tên gói thầu<input name="title" maxLength={160} /></label>}
    <label className="check-field"><input type="checkbox" name="synthetic" defaultChecked={selected?.synthetic} /> Hồ sơ giả lập</label>
    <div><button type="submit" disabled={pending}>{selected ? 'Tải phiên bản mới' : 'Nhập hồ sơ'}</button></div>
  </form>
}

function RequirementEditor({ item, tender, save, pending, defaultOpen }: {
  item: Requirement
  tender: TenderDetail
  save: (fields: RuleFields, status: 'VERIFIED' | 'REJECTED') => void
  pending: boolean
  defaultOpen: boolean
}) {
  const [fields, setFields] = useState<RuleFields>({
    requirement_type: item.requirement_type, unit: item.unit, operator: item.operator,
    threshold: item.threshold, mandatory: item.mandatory, applicability: item.applicability,
    work_share: item.work_share,
  })
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    save(fields, 'VERIFIED')
  }
  return <details className="workflow-disclosure requirement" open={defaultOpen || undefined}>
    <summary><span className="page-tab">Trang {item.page_number}</span>
      <span className="requirement-name">{categories[item.requirement_type].label} <small>{ruleSentence(item)}</small></span>
      <WorkflowStatus status={item.verification_status} /></summary>
    <blockquote>{item.evidence_text}</blockquote>
    <details className="workflow-source">
      <summary>Đọc trang {item.page_number}</summary>
      <div className="workflow-page-text page-text" tabIndex={0}>
        {tender.pages.find(page => page.page_number === item.page_number)?.text || 'Trang chưa có văn bản trích xuất.'}
      </div>
      <a className="text-link" href={pdfUrl(tender.id, item.document_version)} download>Tải PDF v{item.document_version}</a>
    </details>
    <form className="stack workflow-rule-form" onSubmit={submit}>
      <div className="workflow-fields">
        <label className="field">Loại điều kiện<select value={fields.requirement_type}
          onChange={e => {
            const requirement_type = e.target.value as RuleFields['requirement_type']
            setFields({ ...fields, requirement_type, unit: categories[requirement_type].unit })
          }}>
          {Object.entries(categories).map(([id, value]) => <option key={id} value={id}>{value.label}</option>)}
        </select></label>
        <label className="field">Toán tử<select value={fields.operator ?? ''}
          onChange={e => setFields({ ...fields, operator: (e.target.value || null) as RuleFields['operator'] })}>
          <option value="">Chưa xác định</option><option value="gte">Ít nhất</option><option value="eq">Bằng</option>
          <option value="lte">Tối đa</option>
        </select></label>
        <NumberInput label={'Ngưỡng' + (fields.unit ? ' (' + (units[fields.unit] ?? fields.unit) + ')' : '')}
          value={fields.threshold} onChange={threshold => setFields({ ...fields, threshold })} />
        <label className="field">Phạm vi<select value={fields.applicability ?? ''}
          onChange={e => {
            const applicability = (e.target.value || null) as RuleFields['applicability']
            setFields({ ...fields, applicability, work_share: applicability === 'PER_WORK_SHARE' ? fields.work_share : null })
          }}>
          <option value="">Chưa xác định</option><option value="AGGREGATE">Cộng gộp</option>
          <option value="PER_MEMBER">Từng thành viên</option><option value="PER_WORK_SHARE">Theo phần việc</option>
        </select></label>
        {fields.applicability === 'PER_WORK_SHARE' && <label className="field">Mã phần việc
          <input maxLength={80} required value={fields.work_share ?? ''}
            onChange={e => setFields({ ...fields, work_share: e.target.value })} /></label>}
      </div>
      <label className="check-field"><input type="checkbox" checked={fields.mandatory}
        onChange={e => setFields({ ...fields, mandatory: e.target.checked })} /> Bắt buộc</label>
      <div className="workflow-actions">
        <button type="submit" disabled={pending}>Xác minh điều khoản</button>
        <button type="button" className="secondary" disabled={pending} onClick={() => save({
          requirement_type: item.requirement_type, operator: item.operator, threshold: item.threshold,
          unit: item.unit, applicability: item.applicability, work_share: item.work_share, mandatory: false,
        }, 'REJECTED')}>
          Loại gợi ý
        </button>
      </div>
    </form>
  </details>
}

function EvidenceEditor({ tender, add, pending }: {
  tender: TenderDetail; add: (page: number, excerpt: string) => void; pending: boolean
}) {
  const [page, setPage] = useState(tender.pages[0]?.page_number ?? 1)
  const [excerpt, setExcerpt] = useState('')
  const text = tender.pages.find(item => item.page_number === page)?.text ?? ''
  return <details className="workflow-disclosure">
    <summary>Đọc văn bản và bổ sung điều khoản</summary>
    <form className="stack workflow-rule-form" onSubmit={event => {
      event.preventDefault()
      add(page, excerpt)
      setExcerpt('')
    }}>
      <label className="field">Trang nguồn
        <select value={page} onChange={e => { setPage(Number(e.target.value)); setExcerpt('') }}>
          {tender.pages.map(item => <option key={item.page_number} value={item.page_number}>Trang {item.page_number}</option>)}
        </select>
      </label>
      <div className="workflow-page-text page-text" tabIndex={0}>{text || 'Trang chưa có văn bản trích xuất.'}</div>
      <label className="field">Đoạn trích nguyên văn
        <textarea value={excerpt} required maxLength={1200} rows={2} onChange={e => setExcerpt(e.target.value)} />
      </label>
      <div><button type="submit" disabled={pending || !excerpt.trim() || !text.includes(excerpt.trim())}>
        Thêm điều khoản
      </button></div>
    </form>
  </details>
}

function TenderWorkspace({ tenders, actor, onPlan }: {
  tenders: TenderSummary[]
  actor: string
  onPlan: (id: string) => void
}) {
  const client = useQueryClient()
  const [selected, setSelected] = useState<string | null>(null)
  const [sampleStaff, setSampleStaff] = useState<number | null>(6)
  const [readyOnly, setReadyOnly] = useState(false)
  const selectedId = selected && tenders.some(tender => tender.id === selected) ? selected : tenders[0]?.id
  const detail = useQuery({
    enabled: !!selectedId, queryKey: tenderKey(selectedId ?? ''),
    queryFn: ({ signal }) => readTender(selectedId!, signal),
  })
  const work = useMutation({
    mutationFn: (action: () => Promise<TenderDetail>) => action(),
    onSuccess: next => {
      client.setQueryData(tenderKey(next.id), next)
      void client.invalidateQueries({ queryKey: ['workspace-tenders'] })
      setSelected(next.id)
      setReadyOnly(false)
    },
  })
  const current = detail.data
  const upload = (file: File, title: string, synthetic: boolean, replace?: TenderDetail) =>
    work.mutate(() => uploadTender(file, title, synthetic, replace))
  const requireActor = (action: () => Promise<TenderDetail>) => {
    if (actor.trim()) work.mutate(action)
  }

  const importForms = <>
    <UploadForm key={tenders.length} upload={upload} pending={work.isPending} />
    <form className="workflow-sample" onSubmit={e => {
      e.preventDefault()
      if (sampleStaff !== null) work.mutate(() => addSample(sampleStaff))
    }}>
      <div><h3>Chưa có hồ sơ?</h3><p className="muted">Dùng PDF giả lập để đi thử cả quy trình.</p></div>
      <NumberInput label="Ngưỡng nhân sự của hồ sơ mẫu" value={sampleStaff} onChange={setSampleStaff} min={1} max={50} />
      <button type="submit" className="secondary" disabled={work.isPending || sampleStaff === null}>Thêm hồ sơ mẫu</button>
    </form>
  </>

  if (tenders.length === 0) return <div className="stack" aria-busy={work.isPending}>
    {work.isError && <Failure message={work.error.message} />}
    <Panel title="Bắt đầu từ hồ sơ mời thầu" className="workflow-start">{importForms}</Panel>
  </div>

  const settled = current?.requirements.filter(item => item.verification_status !== 'UNVERIFIED').length ?? 0
  const nextRequirement = current?.requirements.find(item => item.verification_status === 'UNVERIFIED')?.requirement_id

  return <div className="workflow-split">
    <div className="stack">
      <Panel title="Hồ sơ" action={<label className="check-field">
        <input type="checkbox" checked={readyOnly} onChange={e => setReadyOnly(e.target.checked)} /> Đã xác minh
      </label>}>
        <ul className="workflow-tenders">
          {tenders.filter(tender => !readyOnly || tender.status === 'READY_FOR_EVALUATION').map(tender => <li key={tender.id}>
            <button className="workflow-tender" type="button" aria-pressed={tender.id === selectedId} disabled={work.isPending}
              onClick={() => { work.reset(); setSelected(tender.id) }}>
              <strong>{tender.title}</strong>
              <small>{tender.synthetic ? 'Giả lập, ' : ''}PDF v{tender.document_version}. {tender.verified_count}/{tender.mandatory_count} bắt buộc đã xác minh</small>
              <WorkflowStatus status={tender.status} />
            </button>
          </li>)}
        </ul>
        {readyOnly && !tenders.some(tender => tender.status === 'READY_FOR_EVALUATION') &&
          <p className="panel-note">Chưa có hồ sơ nào xác minh xong.</p>}
      </Panel>
      <details className="panel workflow-import">
        <summary><h2>Thêm hồ sơ</h2></summary>
        {importForms}
      </details>
    </div>
    <div className="stack" aria-busy={work.isPending}>
      {work.isError && <Failure message={work.error.message} retry={() => {
        work.reset()
        void detail.refetch()
      }} />}
      {detail.isError && <Failure message={detail.error.message} retry={() => void detail.refetch()} />}
      {detail.isFetching && !current && <LoadingState label="Đang đọc hồ sơ…" />}
      {current && <Panel title={current.title}
        action={<a className="text-link" href={pdfUrl(current.id, current.document_version)} download>
          Tải PDF v{current.document_version}
        </a>}>
        <div className="stack panel-body">
          <div className="verify-progress">
            <div className="workflow-actions"><WorkflowStatus status={current.status} />
              <span>{current.missing_count > 0 ? 'Còn ' + current.missing_count + ' điều khoản chờ xác minh' :
                current.review_complete ? 'Đã rà đủ điều khoản' : 'Không còn điều khoản chờ. Xác nhận đã rà đủ để lập phương án.'}</span></div>
            {current.requirements.length > 0 && <div className="verify-track" role="img"
              aria-label={'Đã xử lý ' + settled + '/' + current.requirements.length + ' điều khoản'}>
              {current.requirements.map(item => <i key={item.requirement_id} data-status={item.verification_status} />)}
            </div>}
          </div>
          {!actor.trim() && <p className="notice">Nhập tên ở ô Người thao tác để xác minh và lưu kết quả.</p>}
          {current.needs_ocr && <p className="notice" role="status">Có trang cần OCR. Hãy tải bản PDF có lớp văn bản để tiếp tục.</p>}
          <div>
            {current.requirements.map(item => <RequirementEditor key={item.requirement_id + '-' + item.requirement_version}
              item={item} tender={current} defaultOpen={item.requirement_id === nextRequirement} pending={work.isPending || !actor.trim()}
              save={(fields, status) => requireActor(() => verifyRequirement(current, item.requirement_id, actor.trim(), fields, status))} />)}
            {current.requirements.length === 0 && <p className="muted">Chưa trích xuất được điều khoản. Đọc văn bản và bổ sung từ trang nguồn.</p>}
          </div>
          <EvidenceEditor key={current.document_id + '-' + current.document_version} tender={current} pending={work.isPending || current.needs_ocr}
            add={(page, excerpt) => work.mutate(() => addEvidence(current, page, excerpt))} />
          {!current.needs_ocr && <RestrictiveCheck key={current.id + '-' + current.revision} tender={current} />}
          <details className="workflow-disclosure">
            <summary>Tải phiên bản PDF mới</summary>
            <UploadForm selected={current} upload={upload} pending={work.isPending} />
          </details>
          <div className="workflow-actions panel-foot">
            <button type="button" className="secondary" disabled={work.isPending || current.review_complete || current.needs_ocr ||
              current.verified_count === 0 || current.missing_count > 0 || !actor.trim()}
              onClick={() => requireActor(() => completeReview(current, actor.trim()))}>Xác nhận đã rà đủ điều khoản</button>
            <button type="button" disabled={!current.review_complete || work.isPending}
              onClick={() => onPlan(current.id)}>Lập phương án</button>
          </div>
        </div>
      </Panel>}
    </div>
  </div>
}

function nextMonday() {
  const now = new Date()
  now.setUTCDate(now.getUTCDate() + ((8 - now.getUTCDay()) % 7))
  return now.toISOString().slice(0, 10)
}

function weeksFor(plan: TenderPlan) {
  const start = Date.parse(plan.start_week)
  if (!Number.isFinite(start)) return []
  return Array.from({ length: Math.max(0, Math.min(12, plan.weeks)) }, (_, index) =>
    new Date(start + index * 7 * 86_400_000).toISOString().slice(0, 10))
}

function createCompany(id: string): CompanyPlan {
  return {
    id, weeks: [], commitments: [], similar_contracts: null, labor_rate_vnd: 0,
    equipment_rate_vnd: 0, material_rate_vnd: 0, fixed_overhead_vnd: 0,
    transportation_rate_vnd: 0, contingency_bps: 0,
  }
}

function initialInput(): DecisionInput {
  return {
    anchor_id: 'X', companies: [createCompany('X')], tenders: [],
    minimum_margin_bps: 0, budget_vnd: null, withdrawn_ids: [], forced_ids: [], excluded_ids: [], locked_ids: [],
  }
}

function newPlan(tender_id: string, start_week: string): TenderPlan {
  return {
    tender_id, start_week, weeks: 1, workload_units: 1, revenue_vnd: 0,
    hours_per_week: 40, units_per_person_hour: 1, units_per_equipment_hour: 0,
    cost_adjustment_vnd: 0, consortia: [],
  }
}

const rateFields = [
  ['similar_contracts', 'Hợp đồng tương tự'],
  ['labor_rate_vnd', 'Lao động (₫/giờ)'],
  ['equipment_rate_vnd', 'Thiết bị (₫/giờ/máy)'],
  ['material_rate_vnd', 'Vật tư (₫/đơn vị việc)'],
  ['fixed_overhead_vnd', 'Chi phí cố định (₫/gói)'],
  ['transportation_rate_vnd', 'Vận chuyển (₫/tuần)'],
] as const

function CompanyEditor({ company, weeks, anchorId, withdrawn, onChange, withdraw, remove }: {
  company: CompanyPlan
  weeks: string[]
  anchorId: string
  withdrawn: boolean
  onChange: (company: CompanyPlan) => void
  withdraw: (next: boolean) => void
  remove: () => void
}) {
  const anchor = company.id === anchorId
  const capacityWeeks = company.weeks.map(item => item.week).sort()
  const changeWeek = (week: string, field: 'staff' | 'equipment', value: number | null) => {
    const current = company.weeks.find(item => item.week === week) ?? { week, staff: 0, equipment: 0 }
    onChange({ ...company, weeks: [...company.weeks.filter(item => item.week !== week), { ...current, [field]: value ?? 0 }] })
  }
  const changeCommitment = (index: number, update: Partial<CompanyPlan['commitments'][number]>) =>
    onChange({ ...company, commitments: company.commitments.map((item, current) => current === index ? { ...item, ...update } : item) })

  const setConsent = (active: boolean) => {
    const now = new Date()
    const expiry = new Date(now.getTime() + 90 * 86_400_000)
    onChange({
      ...company,
      consent: active ? {
        recipient: anchorId,
        shared_fields: ['staff', 'equipment', 'similar_contracts', 'cost', 'work_share'],
        window: { start: now.toISOString().slice(0, 10) + 'T00:00:00Z', end: expiry.toISOString().slice(0, 10) + 'T00:00:00Z' },
      } : null,
    })
  }

  return <details className="workflow-disclosure" open={anchor || undefined}>
    <summary>{anchor ? 'Doanh nghiệp dự thầu ' : 'Đối tác '}{company.id}
      {company.weeks.length === 0 && <small>Chưa nhập năng lực</small>}
    </summary>
    <div className="stack workflow-rule-form">
      {!anchor && <div className="workflow-fields">
        <label className="check-field"><input type="checkbox" checked={!!company.consent}
          onChange={e => setConsent(e.target.checked)} /> Có đồng ý chia sẻ năng lực và chi phí</label>
        <label className="check-field"><input type="checkbox" checked={withdrawn}
          onChange={e => withdraw(e.target.checked)} /> Rút khỏi kịch bản</label>
        <label className="check-field"><input type="checkbox" checked={company.conflicted ?? false}
          onChange={e => onChange({ ...company, conflicted: e.target.checked })} /> Xung đột lợi ích</label>
        {company.consent && (() => {
          const consent = company.consent
          return (['start', 'end'] as const).map(field => <label className="field" key={field}>
            {field === 'start' ? 'Đồng ý từ ngày' : 'Đồng ý đến trước ngày'}
            <input type="date" required value={consent.window[field].slice(0, 10)} onChange={e => {
              onChange({ ...company, consent: { ...consent, window: { ...consent.window, [field]: e.target.value + 'T00:00:00Z' } } })
            }} />
          </label>)
        })()}
      </div>}
      {weeks.length > 0 && <div className="table-wrap">
        <table className="workflow-input-table">
          <thead><tr><th scope="col">Tuần bắt đầu</th><th scope="col">Nhân sự</th><th scope="col">Thiết bị</th></tr></thead>
          <tbody>{weeks.map(week => {
            const values = company.weeks.find(item => item.week === week)
            return <tr key={week}><th scope="row">{formatDay(week)}</th><td>
              <NumberInput hideLabel label={'Tổng người, tuần ' + formatDay(week)} value={values?.staff ?? null} onChange={value => changeWeek(week, 'staff', value)} />
            </td><td>
              <NumberInput hideLabel label={'Tổng thiết bị, tuần ' + formatDay(week)} value={values?.equipment ?? null} onChange={value => changeWeek(week, 'equipment', value)} />
            </td></tr>
          })}</tbody>
        </table>
      </div>}
      {weeks.length === 0 && <p className="muted">Chọn gói và ngày bắt đầu để lập lịch năng lực.</p>}
      <div className="stack">
        <h3>Hợp đồng hiện hữu</h3>
        {company.commitments.map((item, index) => <div key={index} className="workflow-allocation">
          <label className="field">Mã hợp đồng<input required maxLength={80} value={item.contract_id}
            onChange={e => changeCommitment(index, { contract_id: e.target.value })} /></label>
          <label className="field">Tuần phân bổ<select value={item.week}
            onChange={e => changeCommitment(index, { week: e.target.value })}>
            {capacityWeeks.map(week => <option key={week} value={week}>{formatDay(week)}</option>)}
          </select></label>
          <NumberInput label="Người đã phân bổ" value={item.staff} onChange={value => changeCommitment(index, { staff: value ?? 0 })} />
          <NumberInput label="Thiết bị đã phân bổ" value={item.equipment}
            onChange={value => changeCommitment(index, { equipment: value ?? 0 })} />
          <button type="button" className="secondary" onClick={() => onChange({
            ...company, commitments: company.commitments.filter((_, current) => index !== current),
          })}>Bỏ dòng</button>
        </div>)}
        <div><button className="secondary" type="button" disabled={capacityWeeks.length === 0 || company.commitments.length >= 80} onClick={() => onChange({
          ...company, commitments: [...company.commitments, {
            contract_id: '', week: capacityWeeks[0], staff: 0, equipment: 0,
          }],
        })}>Thêm phân bổ</button></div>
      </div>
      <details className="workflow-disclosure">
        <summary>Năng lực và định mức chi phí</summary>
        <div className="workflow-fields workflow-rule-form">
          {rateFields.map(([key, label]) => <NumberInput key={key} label={label}
            value={company[key] ?? (key === 'similar_contracts' ? null : 0)}
            onChange={value => onChange({ ...company, [key]: key === 'similar_contracts' ? value : value ?? 0 })} />)}
          <NumberInput label="Dự phòng (%)" value={(company.contingency_bps ?? 0) / 100} step={0.01} max={99.99}
            onChange={value => onChange({ ...company, contingency_bps: Math.round((value ?? 0) * 100) })} />
        </div>
      </details>
      {!anchor && <div><button type="button" className="secondary" onClick={remove}>Bỏ đối tác</button></div>}
    </div>
  </details>
}

function WhatIfEditor({ tenderId, values, onChange }: {
  tenderId: string
  values: WhatIf[]
  onChange: (next: WhatIf[]) => void
}) {
  const [open, setOpen] = useState(false)
  const detail = useQuery({
    enabled: open, queryKey: tenderKey(tenderId), queryFn: ({ signal }) => readTender(tenderId, signal),
  })
  const editable = detail.data?.requirements.filter(item =>
    item.verification_status === 'VERIFIED' && item.threshold !== null && item.operator !== null,
  ) ?? []
  return <details className="workflow-disclosure" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>Giả định điều khoản{values.length > 0 ? ' (' + values.length + ')' : ''}</summary>
    <div className="workflow-rule-form stack">
      <p className="muted">Chỉ dùng khi mô phỏng. Phiên bản hồ sơ và bằng chứng vẫn được lưu nguyên.</p>
      {detail.isFetching && <p role="status">Đang tải điều khoản…</p>}
      {detail.isError && <Failure message={detail.error.message} retry={() => void detail.refetch()} />}
      {editable.map(item => <NumberInput key={item.requirement_id}
        label={categories[item.requirement_type].label + ' · ngưỡng nguồn ' + item.threshold + ' · trang ' + item.page_number}
        value={values.find(value => value.requirement_id === item.requirement_id)?.threshold ?? null}
        onChange={threshold => {
          const remaining = values.filter(value => value.requirement_id !== item.requirement_id)
          onChange(threshold === null ? remaining : [...remaining, {
            tender_id: item.tender_id, requirement_id: item.requirement_id, threshold,
          }])
        }} />)}
      {values.some(value => !editable.some(item => item.requirement_id === value.requirement_id)) && !detail.isFetching &&
        <button type="button" className="secondary" onClick={() => onChange([])}>Xóa giả định của gói</button>}
    </div>
  </details>
}

const planFields = [
  ['weeks', 'Số tuần', 1, 12],
  ['workload_units', 'Khối lượng toàn kỳ', 1, 10_000_000],
  ['revenue_vnd', 'Doanh thu toàn gói (₫)', 1, undefined],
  ['hours_per_week', 'Giờ vận hành/tuần', 1, 168],
  ['units_per_person_hour', 'Đơn vị việc/người/giờ', 1, 10_000],
  ['units_per_equipment_hour', 'Đơn vị việc/máy/giờ', 0, 10_000],
  ['cost_adjustment_vnd', 'Điều chỉnh chi phí nội bộ (₫)', -1_000_000_000, 1_000_000_000],
] as const

function ConsortiumEditor({ plan, partnerIds, anchorId, update }: {
  plan: TenderPlan; partnerIds: string[]; anchorId: string; update: (plan: TenderPlan) => void
}) {
  const unused = partnerIds.filter(id => !plan.consortia.some(option => option.id === id))
  const [partner, setPartner] = useState('')
  const selectedPartner = unused.includes(partner) ? partner : unused[0]
  return <details className="workflow-disclosure">
    <summary>Phương án liên danh{plan.consortia.length ? ' (' + plan.consortia.length + ')' : ''}</summary>
    <div className="stack workflow-rule-form">
      {plan.consortia.map(option => {
        const anchor = option.members.find(member => member.company_id === anchorId)
        const other = option.members.find(member => member.company_id !== anchorId)
        if (!anchor || !other) return null
        function changeShares(field: 'workload_bps' | 'revenue_bps', value: number | null) {
          const bps = Math.round((value ?? 50) * 100)
          update({ ...plan, consortia: plan.consortia.map(item => item.id === option.id ? {
            ...item, members: item.members.map(member => ({ ...member, [field]: member.company_id === anchorId ? bps : 10_000 - bps })),
          } : item) })
        }
        return <section className="workflow-inset stack" key={option.id}>
          <h3>{anchorId} + {other.company_id}</h3>
          <div className="workflow-fields">
            <NumberInput label={'Khối lượng của ' + anchorId + ' (%)'} value={anchor.workload_bps / 100}
              min={0.01} max={99.99} step={0.01} onChange={value => changeShares('workload_bps', value)} />
            <NumberInput label={'Doanh thu của ' + anchorId + ' (%)'} value={anchor.revenue_bps / 100}
              min={0.01} max={99.99} step={0.01} onChange={value => changeShares('revenue_bps', value)} />
            {option.members.map(member => <label key={member.company_id} className="field">Mã phần việc {member.company_id}
              <input maxLength={80} value={member.work_share ?? ''} onChange={event => update({
                ...plan, consortia: plan.consortia.map(item => item.id === option.id ? {
                  ...item, members: item.members.map(current => current.company_id === member.company_id ?
                    { ...current, work_share: event.target.value || null } : current),
                } : item),
              })} /></label>)}
          </div>
          <div><button type="button" className="secondary" onClick={() =>
            update({ ...plan, consortia: plan.consortia.filter(item => item.id !== option.id) })}>Bỏ phương án</button></div>
        </section>
      })}
      {unused.length > 0 && plan.consortia.length < 3 ? <div className="workflow-actions">
        <label className="field">Đối tác
          <select value={selectedPartner ?? ''} onChange={e => setPartner(e.target.value)}>
            {unused.map(id => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <button type="button" className="secondary" onClick={() => {
          if (!selectedPartner) return
          update({ ...plan, consortia: [...plan.consortia, {
            id: selectedPartner, members: [anchorId, selectedPartner].map(company_id => ({
              company_id, workload_bps: 5000, revenue_bps: 5000,
            })),
          }] })
        }}>Thêm phương án liên danh</button>
      </div> : plan.consortia.length === 0 && <p className="muted">Thêm đối tác ở phần năng lực để lập liên danh.</p>}
    </div>
  </details>
}

function PlanWorkspace({ input, tenders, assumptions, save, setInput, setAssumptions, pending, canSave, error }: {
  input: DecisionInput
  tenders: TenderSummary[]
  assumptions: WhatIf[]
  save: () => void
  setInput: (input: DecisionInput) => void
  setAssumptions: (items: WhatIf[]) => void
  pending: boolean
  canSave: boolean
  error: string | null
}) {
  const [picker, setPicker] = useState('')
  const available = tenders.filter(tender => !input.tenders.some(plan => plan.tender_id === tender.id))
  const selected = available.find(item => item.id === picker) ?? available[0]
  const partnerIds = input.companies.filter(company => company.id !== input.anchor_id).map(company => company.id)
  const weeks = [...new Set(input.tenders.flatMap(weeksFor))].sort()
  const updatePlan = (plan: TenderPlan) => setInput({
    ...input, tenders: input.tenders.map(item => item.tender_id === plan.tender_id ? plan : item),
  })
  const removeCompany = (company: CompanyPlan) => setInput({
    ...input, companies: input.companies.filter(item => item.id !== company.id),
    withdrawn_ids: input.withdrawn_ids.filter(id => id !== company.id),
    tenders: input.tenders.map(plan => ({
      ...plan, consortia: plan.consortia.filter(option => !option.members.some(member => member.company_id === company.id)),
    })),
  })
  function includeSample(plan: TenderPlan) {
    const samplePlan = {
      ...plan, weeks: 2, workload_units: 240, revenue_vnd: 450_000_000,
      hours_per_week: 40, units_per_person_hour: 1, units_per_equipment_hour: 1,
    }
    setInput({
      ...input, tenders: input.tenders.map(item => item.tender_id === plan.tender_id ? samplePlan : item),
      companies: input.companies.map(company => company.id === input.anchor_id ? {
        ...company, labor_rate_vnd: 500_000, equipment_rate_vnd: 100_000, material_rate_vnd: 125_000,
        fixed_overhead_vnd: 21_000_000, similar_contracts: 1,
        weeks: [...company.weeks, ...weeksFor(samplePlan).filter(week =>
          !company.weeks.some(item => item.week === week)).map(week => ({ week, staff: 8, equipment: 4 }))],
      } : company),
    })
  }

  return <form className="stack" onSubmit={e => { e.preventDefault(); save() }}>
    <fieldset className="workflow-fieldset stack" disabled={pending}>
      <Panel title="Gói cần tính">
        <div className="panel-body stack">
          {available.length > 0 && input.tenders.length < 12 && <div className="workflow-actions">
            <label className="field">Thêm gói vào danh mục
              <select value={selected?.id ?? ''} onChange={e => setPicker(e.target.value)}>
                {available.map(tender => <option key={tender.id} value={tender.id}>{tender.title}</option>)}
              </select>
            </label>
            <button type="button" className="secondary" onClick={() => {
              if (!selected) return
              setInput({ ...input, tenders: [...input.tenders, newPlan(selected.id, input.tenders[0]?.start_week ?? nextMonday())] })
            }}>Thêm gói</button>
          </div>}
          {input.tenders.length === 0 && <p className="muted">Chọn hồ sơ để nhập khối lượng, chi phí và lịch thực hiện.</p>}
          {input.tenders.map(plan => {
            const tender = tenders.find(item => item.id === plan.tender_id)
            const choice = input.forced_ids.includes(plan.tender_id) ? 'force' :
              input.excluded_ids.includes(plan.tender_id) ? 'exclude' :
              input.locked_ids.includes(plan.tender_id) ? 'lock' : 'auto'
            return <details className="workflow-disclosure" key={plan.tender_id} open={input.tenders.length === 1 || undefined}>
              <summary><span>{tender?.title ?? plan.tender_id}</span>{tender && <WorkflowStatus status={tender.status} />}</summary>
              <div className="stack workflow-rule-form">
                <div className="workflow-fields">
                  <label className="field">Ngày bắt đầu (thứ Hai)
                    <input type="date" required value={plan.start_week} onChange={e => updatePlan({ ...plan, start_week: e.target.value })} />
                  </label>
                  {planFields.map(([field, label, min, max]) => <NumberInput key={field} label={label}
                    value={plan[field]} min={min} max={max} onChange={value => updatePlan({ ...plan, [field]: value ?? 0 })} />)}
                  <label className="field">Chế độ chọn gói
                    <select value={choice} onChange={e => {
                      const next = e.target.value
                      const list = (ids: string[], match: string) =>
                        [...ids.filter(id => id !== plan.tender_id), ...(next === match ? [plan.tender_id] : [])]
                      setInput({
                        ...input, forced_ids: list(input.forced_ids, 'force'), excluded_ids: list(input.excluded_ids, 'exclude'),
                        locked_ids: list(input.locked_ids, 'lock'),
                      })
                    }}>
                      <option value="auto">Tự động</option><option value="lock">Giữ lựa chọn cơ sở</option>
                      <option value="force">Ép chọn</option><option value="exclude">Loại khỏi bài toán</option>
                    </select>
                  </label>
                </div>
                <ConsortiumEditor plan={plan} partnerIds={partnerIds} anchorId={input.anchor_id} update={updatePlan} />
                <WhatIfEditor tenderId={plan.tender_id} values={assumptions.filter(value => value.tender_id === plan.tender_id)}
                  onChange={values => setAssumptions([...assumptions.filter(value => value.tender_id !== plan.tender_id), ...values])} />
                <div className="workflow-actions">
                  {tender?.synthetic && input.tenders.every(item => tenders.find(row => row.id === item.tender_id)?.synthetic) &&
                    <button type="button" className="secondary" onClick={() => includeSample(plan)}>
                      Dùng định mức giả lập
                    </button>}
                  <button type="button" className="secondary" onClick={() => {
                    const keep = (id: string) => id !== plan.tender_id
                    setInput({
                      ...input, tenders: input.tenders.filter(item => keep(item.tender_id)),
                      forced_ids: input.forced_ids.filter(keep), excluded_ids: input.excluded_ids.filter(keep),
                      locked_ids: input.locked_ids.filter(keep),
                    })
                    setAssumptions(assumptions.filter(item => keep(item.tender_id)))
                  }}>Bỏ gói khỏi danh mục</button>
                </div>
              </div>
            </details>
          })}
        </div>
      </Panel>
      <Panel title="Lịch năng lực và chi phí" action={<button type="button" className="secondary"
        disabled={input.companies.length >= 10} onClick={() => {
          const id = ['Y', 'Z', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9', 'P10'].find(candidate => !partnerIds.includes(candidate))
          if (id) setInput({ ...input, companies: [...input.companies, createCompany(id)] })
        }}>Thêm đối tác</button>}>
        <div className="panel-body">
          {input.companies.map(company => <CompanyEditor key={company.id} company={company}
            weeks={[...new Set([...weeks, ...company.weeks.map(item => item.week)])].sort()}
            anchorId={input.anchor_id} withdrawn={input.withdrawn_ids.includes(company.id)}
            onChange={changed => setInput({ ...input, companies: input.companies.map(item => item.id === changed.id ? changed : item) })}
            withdraw={next => setInput({ ...input, withdrawn_ids: [
              ...input.withdrawn_ids.filter(id => id !== company.id), ...(next ? [company.id] : []),
            ] })}
            remove={() => removeCompany(company)} />)}
        </div>
      </Panel>
      <Panel title="Giới hạn danh mục">
        <div className="panel-body workflow-fields">
          <NumberInput label="Biên lợi nhuận tối thiểu (%)" min={0} max={99.99} step={0.01}
            value={input.minimum_margin_bps / 100}
            onChange={value => setInput({ ...input, minimum_margin_bps: Math.round((value ?? 0) * 100) })} />
          <NumberInput label="Ngân sách nội bộ (₫), để trống nếu không giới hạn" value={input.budget_vnd}
            onChange={budget_vnd => setInput({ ...input, budget_vnd })} />
        </div>
      </Panel>
    </fieldset>
    {error && <Failure message={error} />}
    <div className="dock">
      <GlassSurface />
      <p><strong>{input.tenders.length} gói, {input.companies.length} doanh nghiệp</strong>
        <span>{input.tenders.length === 0 ? 'Thêm ít nhất một gói để tính.' :
          !canSave ? 'Nhập tên người thao tác để lưu phiên bản.' :
          weeks.length + ' tuần thực hiện, bắt đầu ' + formatDay(weeks[0] ?? '')}</span></p>
      <button type="submit" disabled={pending || !canSave || input.tenders.length === 0}>
        {pending ? 'Đang tính kịch bản…' : 'Tính danh mục'}
      </button>
    </div>
  </form>
}

const reasons: Record<string, string> = {
  minimum_not_met: 'Chưa đạt ngưỡng', minimum_met: 'Đạt ngưỡng',
  rule_unverified: 'Điều khoản chưa xác minh', unsupported_requirement: 'Chưa hỗ trợ điều khoản',
  capacity_unconfirmed: 'Chưa xác nhận năng lực', no_mandatory_requirements: 'Chưa có điều khoản bắt buộc',
  needs_ocr: 'Hồ sơ cần OCR', review_incomplete: 'Chưa rà đủ điều khoản', staff_capacity: 'Thiếu nhân sự theo lịch',
  equipment_capacity: 'Thiếu thiết bị theo lịch', hard_constraints: 'Xung đột ràng buộc bắt buộc',
  minimum_margin: 'Chưa đạt biên lợi nhuận tối thiểu', member_withdrawn: 'Đối tác đã rút',
  consent_missing_or_inactive: 'Đồng ý chia sẻ thiếu hoặc hết hiệu lực',
  consent_fields_missing: 'Phạm vi đồng ý chưa đủ cho liên danh',
  weekly_capacity_shortage: 'Thiếu nguồn lực theo tuần', sla_not_met: 'Chưa đạt mức dịch vụ (SLA)',
  operational_throughput_shortfall: 'Năng suất theo tuần chưa đủ để đạt SLA',
  existing_contracts_overallocated: 'Phân bổ hiện hữu vượt tổng nguồn lực',
  selected: 'Được chọn vào danh mục', excluded: 'Đã loại khỏi bài toán',
  eligibility_not_pass: 'Chưa có phương án đạt điều kiện', no_feasible_decision: 'Không có danh mục khả thi',
  portfolio_tradeoff: 'Bộ giải ưu tiên tổ hợp khác theo lợi nhuận và nguồn lực chung',
  cost_outside_solver_range: 'Chi phí ngoài phạm vi tính toán',
  no_bids_selected: 'Danh mục chưa chọn gói', bid_conflict: 'Xung đột phương án',
}

const costs = [
  ['labor_vnd', 'Lao động · theo giờ'],
  ['equipment_vnd', 'Thiết bị · theo giờ sử dụng'],
  ['materials_vnd', 'Vật tư · theo khối lượng'],
  ['fixed_overhead_vnd', 'Chi phí cố định'],
  ['transportation_vnd', 'Vận chuyển · theo tuần'],
  ['contingency_vnd', 'Dự phòng'],
  ['cost_adjustment_vnd', 'Điều chỉnh'],
] as const

function AlternativeResult({ alt, selected, source, assumptions }: {
  alt: Alternative
  selected: boolean
  source: ScenarioVersion['requirements'][number] | undefined
  assumptions: WhatIf[]
}) {
  const risk = alt.cost_risk
  return <article className="workflow-inset stack">
    <div className="workflow-actions"><h3>{alt.member_ids.length === 1 ? 'Dự độc lập: ' : 'Liên danh: '}
      {alt.member_ids.join(' + ')}</h3>
      <WorkflowStatus status={alt.eligibility} />{selected && <span className="badge badge-good">Đã chọn</span>}</div>
    {alt.reasons.length > 0 && <ul className="workflow-reasons">
      {alt.reasons.map(reason => <li key={reason}>{reasons[reason] ?? reason}</li>)}
    </ul>}
    {alt.warnings.length > 0 && <p className="notice">
      {alt.warnings.map(code => reasons[code] ?? code).join(' · ')}
    </p>}
    <dl className="figures">
      <div><dt>Doanh thu nội bộ</dt><dd>{formatMoney(alt.revenue_vnd)}</dd></div>
      <div><dt>Chi phí nội bộ</dt><dd>{formatMoney(alt.cost_vnd)}</dd></div>
      <div><dt>Giá sàn nội bộ</dt><dd>{formatMoney(alt.floor_price_vnd)}</dd></div>
      <div><dt>Lợi nhuận dự kiến</dt><dd>{formatMoney(alt.profit_vnd)}</dd></div>
      <div><dt>Biên lợi nhuận</dt><dd>{formatBps(alt.margin_bps ?? (alt.profit_vnd !== null && alt.revenue_vnd ?
        Math.floor(alt.profit_vnd * 10_000 / alt.revenue_vnd) : null))}</dd></div>
    </dl>
    {alt.cost_breakdown && <details className="workflow-disclosure">
      <summary>Chi tiết dự toán</summary>
      <dl className="metrics">{costs.map(([field, label]) => <div key={field}>
        <dt>{label}</dt><dd>{formatMoney(alt.cost_breakdown?.[field] ?? null)}</dd>
      </div>)}</dl>
    </details>}
    {alt.shares.length > 1 && <details className="workflow-disclosure">
      <summary>Phân công và chia doanh thu</summary>
      <ul className="workflow-reasons">{alt.shares.map(share => <li key={share.company_id}>
        {share.company_id}{share.work_share ? ' · ' + share.work_share : ''} · {formatBps(share.workload_bps)} khối lượng
        · {formatBps(share.revenue_bps)} doanh thu
      </li>)}</ul>
    </details>}
    {risk && <details className="workflow-disclosure">
      <summary>Rủi ro chi phí</summary>
      <dl className="metrics">
        <div><dt>P10</dt><dd>{formatMoney(risk.p10_vnd)}</dd></div>
        <div><dt>P50</dt><dd>{formatMoney(risk.p50_vnd)}</dd></div>
        <div><dt>P90</dt><dd>{formatMoney(risk.p90_vnd)}</dd></div>
      </dl>
      <p className="muted">{risk.samples} lượt, seed {risk.seed}.
        {risk.distribution === 'fixed_cost' ? ' Chi phí cố định.' : ' Phân phối đều ±' + formatBps(risk.cost_variation_bps) + '.'}
        {' '}Bộ giải sử dụng dự toán cơ sở.</p>
    </details>}
    {alt.conditions.length > 0 && <details className="workflow-disclosure">
      <summary>Đối chiếu điều khoản</summary>
      <ul className="evidence-list">{alt.conditions.map((condition, index) => {
        const clause = source?.requirements.find(item => item.requirement_id === condition.requirement_id)
        const assumption = assumptions.find(item => item.requirement_id === condition.requirement_id)
        return <li key={condition.requirement_id + '-' + index}>
          <div className="workflow-actions"><WorkflowStatus status={condition.status} />
            <span>{reasons[condition.code] ?? condition.code}{condition.mandatory ? ' · Bắt buộc' : ''}</span></div>
          {clause && <>
            <p>Trang {clause.page_number} · {clause.evidence_text}</p>
            <p className="muted">
              {clause.threshold !== null && 'Ngưỡng nguồn ' + formatNumber(clause.threshold) + '. '}
              {assumption && 'Ngưỡng giả định ' + formatNumber(assumption.threshold) + '. '}
              {condition.actual_minimum != null && 'Thực tế đối chiếu ' + formatNumber(condition.actual_minimum) + '. '}
              <a className="text-link" href={pdfUrl(clause.tender_id, clause.document_version)} download>
                Tải PDF v{clause.document_version}
              </a>
            </p>
          </>}
        </li>
      })}</ul>
    </details>}
    {alt.weeks.length > 0 && <details className="workflow-disclosure">
      <summary>Lịch thực hiện và SLA</summary>
      <div className="table-wrap"><table><thead><tr>
        <th>Công ty / Tuần</th><th>Người cần / còn</th><th>Thiết bị cần / còn</th><th>Giờ dự kiến / SLA</th><th>Thiếu và xung đột</th>
      </tr></thead><tbody>{alt.weeks.map(row => <tr key={row.company_id + row.week}>
        <td>{row.company_id}, {formatDay(row.week)}</td><td>{row.required_staff} / {formatNumber(row.available_staff)}</td>
        <td>{row.required_equipment} / {formatNumber(row.available_equipment)}</td>
        <td>{formatNumber(row.estimated_hours)} / {row.sla_hours}
          {row.available_hours_estimate != null &&
            <small> · với nguồn lực còn lại {formatNumber(row.available_hours_estimate)} giờ</small>}
        </td>
        <td>{row.staff_shortage || row.equipment_shortage ? 'Thiếu ' + row.staff_shortage + ' người, ' + row.equipment_shortage + ' thiết bị. ' : ''}
          {row.conflicts.length > 0 && row.conflicts.join(', ') + '. '}
          {row.shortage_units ? 'Thiếu ' + formatNumber(row.shortage_units) + ' đơn vị theo SLA. ' : ''}
          {row.available_throughput_units_per_hour != null &&
            'Năng suất còn ' + formatNumber(row.available_throughput_units_per_hour) + ' đơn vị/giờ. '}
          {row.available_staff === null || row.available_equipment === null ? 'Chưa nhập năng lực' :
            row.meets_sla ? 'Đạt SLA' : 'Chưa đạt SLA'}</td>
      </tr>)}</tbody></table></div>
    </details>}
  </article>
}

const changedInputLabels: Record<string, string> = {
  companies: 'Lịch năng lực và định mức', tenders: 'Khối lượng, lịch hoặc phương án dự thầu',
  minimum_margin_bps: 'Biên lợi nhuận', budget_vnd: 'Ngân sách', withdrawn_ids: 'Đối tác rút',
  forced_ids: 'Gói ép chọn', excluded_ids: 'Gói bị loại', locked_ids: 'Gói giữ lựa chọn cơ sở',
  requirements: 'Hồ sơ và điều khoản', what_if: 'Giả định điều khoản',
}

const resourceColumns = [
  ['required_staff', 'Người cần'], ['available_staff', 'Người còn'], ['staff_shortage', 'Người thiếu'],
  ['required_equipment', 'Thiết bị cần'], ['available_equipment', 'Thiết bị còn'],
  ['equipment_shortage', 'Thiết bị thiếu'],
] as const

function WeeklyComparison({ before, after, members }: {
  before: Allocation[]; after: Allocation[]; members: string
}) {
  const keyFor = (row: Allocation) => `${row.week} ${row.company_id}`
  const baseline = new Map(before.map(row => [keyFor(row), row]))
  const current = new Map(after.map(row => [keyFor(row), row]))
  const changedWeeks = [...new Set([...baseline.keys(), ...current.keys()])].sort().filter(key =>
    resourceColumns.some(([field]) => baseline.get(key)?.[field] !== current.get(key)?.[field]),
  )
  if (changedWeeks.length === 0) return null
  return <details className="workflow-disclosure">
    <summary>Nguồn lực trước → sau · {members}</summary>
    <div className="table-wrap"><table><thead><tr>
      <th scope="col">Tuần / Công ty</th>{resourceColumns.map(([field, label]) => <th scope="col" key={field}>{label}</th>)}
    </tr></thead><tbody>{changedWeeks.map(key => <tr key={key}>
      <th scope="row">{formatDay(key.slice(0, 10))}, {key.slice(11)}</th>{resourceColumns.map(([field]) => <td key={field}>
        {formatNumber(baseline.get(key)?.[field] ?? null)} → {formatNumber(current.get(key)?.[field] ?? null)}
      </td>)}
    </tr>)}</tbody></table></div>
  </details>
}

type TenderChange = ScenarioVersion['comparison']['changes'][number]

function TenderComparison({ change, title }: { change: TenderChange; title: string }) {
  const baseline = new Map(change.before?.alternatives.map(item => [item.id, item]))
  const current = new Map(change.after?.alternatives.map(item => [item.id, item]))
  const alternatives = [...new Set([...baseline.keys(), ...current.keys()])].map(id => {
    const before = baseline.get(id)
    const after = current.get(id)
    return { id, before, after, members: (after ?? before)?.member_ids.join(' + ') ?? id }
  })
  return <details className="workflow-disclosure">
    <summary>{title}</summary>
    <div className="workflow-actions">
      {change.before ? <WorkflowStatus status={change.before.eligibility} /> : <span>Chưa có</span>}
      <span aria-hidden="true">→</span>
      {change.after ? <WorkflowStatus status={change.after.eligibility} /> : <span>Đã bỏ</span>}
    </div>
    <div className="table-wrap"><table><thead><tr>
      <th>Phương án</th><th>Chi phí trước → sau</th><th>Giá sàn trước → sau</th><th>Lợi nhuận trước → sau</th>
    </tr></thead><tbody>{alternatives.map(({ id, before, after, members }) => <tr key={id}>
      <td>{members}</td>
      <td>{formatMoney(before?.cost_vnd ?? null)} → {formatMoney(after?.cost_vnd ?? null)}</td>
      <td>{formatMoney(before?.floor_price_vnd ?? null)} → {formatMoney(after?.floor_price_vnd ?? null)}</td>
      <td>{formatMoney(before?.profit_vnd ?? null)} → {formatMoney(after?.profit_vnd ?? null)}</td>
    </tr>)}</tbody></table></div>
    {alternatives.map(({ id, before, after, members }) => <WeeklyComparison key={id}
      before={before?.weeks ?? []} after={after?.weeks ?? []} members={members} />)}
  </details>
}

function CapacityBar({ total, allocated, unit }: { total: number; allocated: number; unit: string }) {
  const available = Math.max(0, total - allocated)
  return <div className="capacity-bar">
    <span><strong>Còn {formatNumber(available)}</strong> / {formatNumber(total)} {unit}</span>
    <i aria-hidden="true"><b style={{ width: (total > 0 ? Math.min(100, allocated / total * 100) : 0) + '%' }} /></i>
    <small>{allocated > 0 ? 'Đã dùng ' + formatNumber(allocated) : 'Chưa phân bổ'}</small>
  </div>
}

function ScenarioResult({ scenario, approval }: { scenario: ScenarioVersion; approval: ReactNode }) {
  const [eligibleOnly, setEligibleOnly] = useState(false)
  const { result, comparison } = scenario
  const visibleTenders = eligibleOnly ? result.tenders.filter(tender => tender.eligibility === 'PASS') : result.tenders
  const tenderLabel = (id: string) => scenario.requirements.find(item => item.tender_id === id)?.title ?? id
  const profitDelta = comparison.current.profit_vnd !== null && comparison.baseline.profit_vnd !== null ?
    comparison.current.profit_vnd - comparison.baseline.profit_vnd : null
  return <div className="stack">
    <div className="decision">
      <section className="decision-main" aria-label={'Danh mục v' + scenario.version}>
        <div className="decision-top"><h2>Lợi nhuận dự kiến</h2><WorkflowStatus status={result.status} /></div>
        <p className="amount">{result.profit_vnd === null ? '—' : result.profit_vnd % 10_000 === 0 ?
          <>{formatNumber(result.profit_vnd / 1e6)} <small>triệu ₫</small></> : formatMoney(result.profit_vnd)}</p>
        {scenario.version !== comparison.baseline_version && profitDelta !== null &&
          <p className="decision-delta">{profitDelta > 0 ? '+' : ''}{formatMoney(profitDelta)} so với v{comparison.baseline_version}</p>}
        <div className="decision-picks">
          <span>Gói được chọn ({formatNumber(result.selected.length)})</span>
          {result.selected_tender_ids.length > 0 ? <ul>{result.selected_tender_ids.map(id => <li key={id}>{tenderLabel(id)}</li>)}</ul> :
            <p>Chưa chọn gói nào.</p>}
          {result.reasons && result.reasons.length > 0 && <p>{result.reasons.map(reason => reasons[reason] ?? reason).join('. ')}</p>}
        </div>
        <p className="decision-meta">Phiên bản {scenario.version}, tính trong {formatNumber(scenario.processing_ms)} ms (CP-SAT {formatNumber(result.optimisation_ms)} ms)
          {scenario.restored_from_version !== undefined && '. Khôi phục từ v' + scenario.restored_from_version}</p>
      </section>
      {approval}
    </div>
    {scenario.version !== comparison.baseline_version && <Panel title={'So với cơ sở v' + comparison.baseline_version}>
      <div className="panel-body stack">
        <dl className="metrics">
          <div><dt>Danh mục cơ sở</dt><dd>{comparison.baseline.selected_tender_ids.map(tenderLabel).join(' · ') || 'Chưa chọn gói'}</dd></div>
          <div><dt>Chênh lệch lợi nhuận</dt><dd>{formatMoney(profitDelta)}</dd></div>
          <div><dt>Đầu vào thay đổi</dt><dd>{comparison.changed_inputs.map(key => changedInputLabels[key] ?? key).join(' · ') || 'Giữ nguyên'}</dd></div>
        </dl>
        {comparison.changes.map(change => <TenderComparison key={change.tender_id} change={change}
          title={change.after?.title ?? change.before?.title ?? tenderLabel(change.tender_id)} />)}
      </div>
    </Panel>}
    <Panel title="Năng lực còn lại trước danh mục">
      <div className="panel-body table-wrap"><table><thead><tr>
        <th>Công ty</th><th>Tuần bắt đầu</th><th>Nhân sự</th><th>Thiết bị</th><th>Hợp đồng hiện hữu</th>
      </tr></thead><tbody>{result.capacity.map(week => <tr key={week.company_id + week.week}>
        <td>{week.company_id}</td><td>{formatDay(week.week)}</td>
        <td><CapacityBar total={week.total_staff} allocated={week.allocated_staff} unit="người" /></td>
        <td><CapacityBar total={week.total_equipment} allocated={week.allocated_equipment} unit="thiết bị" /></td>
        <td>{week.conflicts.join(', ') || '—'}
          {(week.overallocated_staff > 0 || week.overallocated_equipment > 0) &&
            ' · Phân bổ vượt ' + week.overallocated_staff + ' người, ' + week.overallocated_equipment + ' thiết bị'}</td>
      </tr>)}</tbody></table></div>
    </Panel>
    <label className="check-field"><input type="checkbox" checked={eligibleOnly}
      onChange={event => setEligibleOnly(event.target.checked)} /> Chỉ hiện gói đạt điều kiện</label>
    {visibleTenders.length === 0 && <p className="muted">Chưa có gói đạt điều kiện.</p>}
    {visibleTenders.map(tender => {
      const source = scenario.requirements.find(item => item.tender_id === tender.tender_id)
      return <Panel key={tender.tender_id} title={source?.title ?? tender.title ?? tender.tender_id}
        action={<WorkflowStatus status={tender.eligibility} />}>
        <div className="stack panel-body">
          {source && <p className="muted">{source.synthetic ? 'Giả lập · ' : ''}PDF v{source.document_version}
            {scenario.what_if.some(item => item.tender_id === tender.tender_id) ? ' · Có giả định điều khoản' : ''}</p>}
          <p>{reasons[tender.selection_reason] ?? tender.selection_reason}</p>
          {tender.alternatives.map(alt => <AlternativeResult key={alt.id} alt={alt} source={source}
            selected={result.selected.includes(alt.id)}
            assumptions={scenario.what_if.filter(item => item.tender_id === tender.tender_id)} />)}
        </div>
      </Panel>
    })}
  </div>
}

export function Workflow() {
  const client = useQueryClient()
  const [step, setStep] = useState<'documents' | 'plan' | 'results'>('documents')
  const [actor, setActor] = useState('')
  const [reason, setReason] = useState('')
  const [input, setInput] = useState<DecisionInput>(initialInput)
  const [assumptions, setAssumptions] = useState<WhatIf[]>([])
  const [parent, setParent] = useState<ScenarioVersion | null>(null)
  const [view, setView] = useState<Pick<ScenarioVersion, 'scenario_id' | 'version'> | null>(null)
  const [formError, setFormError] = useState<string | null>(null)

  const session = useQuery({ queryKey: ['workspace-session'], queryFn: ({ signal }) => openWorkspace(signal), retry: false, staleTime: Infinity })
  const tenders = useQuery({
    enabled: session.isSuccess, queryKey: ['workspace-tenders'], queryFn: ({ signal }) => listTenders(signal),
  })
  const cases = useQuery({
    enabled: session.isSuccess && step === 'results', queryKey: ['workspace-scenarios'],
    queryFn: ({ signal }) => listScenarios(signal),
  })
  const scenarioId = view?.scenario_id ?? cases.data?.[0]?.scenario_id
  const history = useQuery({
    enabled: session.isSuccess && step === 'results' && !!scenarioId,
    queryKey: ['workspace-scenario-history', scenarioId],
    queryFn: ({ signal }) => scenarioHistory(scenarioId!, signal),
  })
  const head = history.data?.[0]
  const version = view?.version ?? head?.version
  const resultQuery = useQuery({
    enabled: session.isSuccess && step === 'results' && !!scenarioId && version !== undefined,
    queryKey: ['workspace-version', scenarioId, version],
    queryFn: ({ signal }) => readScenario(scenarioId!, version!, signal),
  })
  const result = resultQuery.data

  const mutation = useMutation({
    mutationFn: (action: () => Promise<ScenarioVersion>) => action(),
    onSuccess: next => {
      client.setQueryData(versionKey(next), next)
      void client.invalidateQueries({ queryKey: ['workspace-scenarios'] })
      void client.invalidateQueries({ queryKey: ['workspace-scenario-history', next.scenario_id] })
      setReason('')
      setStep('results')
      setView({ scenario_id: next.scenario_id, version: next.version })
    },
  })

  function selectStep(next: typeof step) {
    setStep(next)
    setFormError(null)
    mutation.reset()
  }

  function edit(scenario: ScenarioVersion) {
    setParent(scenario)
    setInput(scenario.input)
    setAssumptions(scenario.what_if)
    selectStep('plan')
  }

  function startOver() {
    setParent(null)
    setInput(initialInput())
    setAssumptions([])
    selectStep('plan')
  }

  function calculate() {
    if (!actor.trim()) return
    const missing = input.companies.filter(company => company.weeks.length === 0)
    if (missing.length > 0) {
      setFormError('Nhập năng lực ít nhất một tuần cho ' + missing.map(company => company.id).join(', ') + '.')
      return
    }
    if (input.tenders.some(plan => new Date(plan.start_week + 'T00:00:00Z').getUTCDay() !== 1)) {
      setFormError('Chọn ngày thứ Hai cho từng gói thầu.')
      return
    }
    setFormError(null)
    const companies = input.companies.map(company => ({
      ...company,
      weeks: [...company.weeks].sort((a, b) => a.week.localeCompare(b.week)),
    }))
    mutation.mutate(() => calculateScenario(actor.trim(), { ...input, companies }, assumptions, parent))
  }

  if (session.isPending) return <LoadingState label="Đang mở không gian làm việc…" />
  if (session.isError && session.error instanceof WorkflowError && session.error.status === 404) {
    return <Panel title="Không gian làm việc nội bộ">
      <div className="panel-body stack">
        <p>Chạy BidNexus trên máy để nhập hồ sơ, lưu kịch bản và xuất kết quả.</p>
        <a className="text-link" href="#overview">Mở dữ liệu mẫu</a>
      </div>
    </Panel>
  }
  if (session.isError) return <Failure message={session.error.message} retry={() => void session.refetch()} />
  if (tenders.isError) return <Failure message={tenders.error.message} retry={() => void tenders.refetch()} />
  if (!tenders.data) return <LoadingState label="Đang tải danh sách hồ sơ…" />

  const ready = tenders.data.filter(tender => tender.status === 'READY_FOR_EVALUATION').length
  const nav = [
    ['documents', 'Hồ sơ và bằng chứng', tenders.data.length === 0 ? 'Chưa có hồ sơ' : ready + '/' + tenders.data.length + ' hồ sơ sẵn sàng', ready > 0],
    ['plan', 'Lập phương án', input.tenders.length === 0 ? 'Chưa chọn gói' : input.tenders.length + ' gói trong danh mục', !!result],
    ['results', 'Kết quả và duyệt', result ? 'v' + result.version + ', ' + (labels[result.status] ?? result.status).toLowerCase() : 'Duyệt và xuất DOCX',
      result?.status === 'APPROVED'],
  ] as const
  return <div className="stack workflow">
    <section className="workflow-bar" aria-label="Các bước xử lý">
      <ol className="workflow-steps">{nav.map(([id, label, note, done], index) => <li key={id}><button
        type="button" className="workflow-step" aria-current={step === id ? 'step' : undefined} data-done={done}
        disabled={mutation.isPending} onClick={() => selectStep(id)}>
        <b aria-hidden="true">{done ? <NavIcon name="check" /> : index + 1}</b><span>{label}<small>{note}</small></span></button></li>)}</ol>
      <label className="field actor" data-empty={!actor.trim()}>Người thao tác<input value={actor} maxLength={80} autoComplete="name"
        placeholder="Nhập tên của bạn" onChange={e => setActor(e.target.value)} /></label>
    </section>

    {mutation.isError && <Failure message={mutation.error.message} />}
    {step === 'documents' && <TenderWorkspace tenders={tenders.data} actor={actor} onPlan={id => {
      if (!input.tenders.some(plan => plan.tender_id === id) && input.tenders.length < 12) setInput({
        ...input, tenders: [...input.tenders, newPlan(id, input.tenders[0]?.start_week ?? nextMonday())],
      })
      selectStep('plan')
    }} />}
    {step === 'plan' && <>
      {parent && <div className="workflow-actions"><span className="badge badge-good">Chỉnh từ v{parent.version}</span>
        <button type="button" className="secondary" onClick={startOver} disabled={mutation.isPending}>Kịch bản riêng</button>
      </div>}
      <PlanWorkspace input={input} setInput={setInput} assumptions={assumptions} setAssumptions={setAssumptions}
        tenders={tenders.data} save={calculate} pending={mutation.isPending} canSave={!!actor.trim()} error={formError} />
    </>}
    {step === 'results' && <>
      {cases.isError && <Failure message={cases.error.message} retry={() => void cases.refetch()} />}
      {history.isError && <Failure message={history.error.message} retry={() => void history.refetch()} />}
      {resultQuery.isError && <Failure message={resultQuery.error.message} retry={() => void resultQuery.refetch()} />}
      {!result && (cases.isFetching || history.isFetching || resultQuery.isFetching) &&
        <LoadingState label="Đang lấy kết quả kịch bản…" />}
      {cases.data?.length === 0 && !result && <Panel title="Kết quả và phê duyệt">
        <p className="panel-note">Chưa có kịch bản đã tính.</p>
        <div className="panel-body"><button type="button" onClick={() => selectStep('plan')}>Lập phương án</button></div>
      </Panel>}
      {(cases.data?.length ?? 0) > 0 && <Panel title="Phiên bản kịch bản" action={
        <button type="button" className="secondary" disabled={mutation.isPending} onClick={startOver}>Kịch bản mới</button>
      }>
        <div className="panel-body workflow-fields">
          <label className="field">Kịch bản<select value={scenarioId ?? ''} disabled={mutation.isPending} onChange={e => {
            const item = cases.data?.find(row => row.scenario_id === e.target.value)
            if (item) { mutation.reset(); setReason(''); setView(item) }
          }}>
            {cases.data?.map(item => <option key={item.scenario_id} value={item.scenario_id}>
              {item.scenario_id.slice(0, 8)} · {formatDate(item.created_at)}
            </option>)}
          </select></label>
          <label className="field">Phiên bản<select value={version ?? ''} disabled={!head || mutation.isPending} onChange={e => {
            if (scenarioId) { mutation.reset(); setReason(''); setView({ scenario_id: scenarioId, version: Number(e.target.value) }) }
          }}>
            {history.data?.map(item => <option key={item.version} value={item.version}>
              v{item.version} · {labels[item.status] ?? item.status} · {item.actor}
            </option>)}
          </select></label>
        </div>
      </Panel>}
      {result && <ScenarioResult scenario={result} approval={<Panel title={'Phê duyệt v' + result.version} className="approval" action={<WorkflowStatus status={result.status} />}>
        <div className="panel-body stack">
          {result.status === 'APPROVED' && result.approval ? <div className="stamp">
            <strong>Đã duyệt</strong><span>{result.approval.actor}</span><span>{formatDate(result.approval.occurred_at)}</span>
          </div> : result.approval && <p className="muted">{result.approval.actor}, {formatDate(result.approval.occurred_at)}</p>}
          {result.approval?.reason && <p className="approval-note">{result.approval.reason}</p>}
          {!actor.trim() && <p className="notice">Nhập tên ở ô Người thao tác để gửi duyệt hoặc phê duyệt.</p>}
          {['CALCULATED', 'DRAFT', 'PENDING_APPROVAL'].includes(result.status) && ['OPTIMAL', 'FEASIBLE'].includes(result.result.status) &&
            <label className="field">Ghi chú xét duyệt
              <textarea maxLength={500} rows={2} value={reason} onChange={e => setReason(e.target.value)} />
            </label>}
          <div className="workflow-actions">
            {head?.version === result.version && <button type="button" className="secondary" disabled={mutation.isPending}
              onClick={() => edit(result)}>Chỉnh và tính lại</button>}
            {head && head.version > result.version && <button type="button" className="secondary"
              disabled={mutation.isPending || !actor.trim()}
              onClick={() => mutation.mutate(() => undoScenario(result, actor.trim(), head.version))}>Khôi phục thành bản mới</button>}
            {['OPTIMAL', 'FEASIBLE'].includes(result.result.status) && ['CALCULATED', 'DRAFT'].includes(result.status) &&
              <button type="button" disabled={mutation.isPending || !actor.trim()}
                onClick={() => mutation.mutate(() => decideScenario(result, actor.trim(), 'SUBMIT', reason))}>Gửi duyệt</button>}
            {result.status === 'PENDING_APPROVAL' && <>
              <button type="button" disabled={mutation.isPending || !actor.trim()}
                onClick={() => mutation.mutate(() => decideScenario(result, actor.trim(), 'APPROVE', reason))}>Phê duyệt</button>
              <button type="button" className="secondary" disabled={mutation.isPending || !actor.trim()}
                onClick={() => mutation.mutate(() => decideScenario(result, actor.trim(), 'REJECT', reason))}>Từ chối</button>
            </>}
            {result.status === 'APPROVED' && <a className="button" href={exportUrl(result)} download>Xuất DOCX</a>}
          </div>
        </div>
      </Panel>} />}
    </>}
  </div>
}
