import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { checkRestrictive, pdfUrl } from '../lib/workflow'
import type { TenderDetail } from '../lib/workflow'
import { Failure, formatMoney } from './ui'

const severities: Record<string, { label: string; tone: string }> = {
  high: { label: 'Nên hỏi lại', tone: 'bad' },
  medium: { label: 'Cần xem', tone: 'warn' },
  low: { label: 'Lưu ý', tone: 'good' },
}

const fields = [
  ['budget_vnd', 'Giá gói thầu (₫)', true],
  ['duration_weeks', 'Thời gian thực hiện (tuần)', true],
  ['estimated_headcount', 'Số người bạn ước tính cần', false],
  ['estimated_equipment_units', 'Số thiết bị bạn ước tính cần', false],
] as const

export function RestrictiveCheck({ tender }: { tender: TenderDetail }) {
  const [values, setValues] = useState<Record<string, number | null>>({})
  const [copied, setCopied] = useState(false)
  const check = useMutation({
    mutationFn: () => checkRestrictive(tender.id, {
      budget_vnd: values.budget_vnd ?? 0,
      duration_weeks: values.duration_weeks ?? 1,
      estimated_headcount: values.estimated_headcount ?? null,
      estimated_equipment_units: values.estimated_equipment_units ?? null,
    }),
    onSuccess: () => setCopied(false),
  })
  const result = check.data
  return <details className="workflow-disclosure">
    <summary>Tìm điều khoản có thể hạn chế cạnh tranh</summary>
    <form className="stack workflow-rule-form" onSubmit={event => {
      event.preventDefault()
      check.mutate()
    }}>
      <p className="muted">So yêu cầu trong hồ sơ với quy mô gói. Kết quả là gợi ý để bạn đọc lại, không phải kết luận pháp lý.</p>
      <div className="workflow-fields">
        {fields.map(([key, label, required]) => <label className="field" key={key}>{label}
          <input type="number" min={1} step={1} required={required} value={values[key] ?? ''} onChange={event => {
            const next = event.target.valueAsNumber
            setValues({ ...values, [key]: Number.isFinite(next) ? next : null })
          }} />
          {key === 'budget_vnd' && (values.budget_vnd ?? 0) >= 1_000_000 &&
            <small className="field-hint" aria-hidden="true">{formatMoney(values.budget_vnd ?? 0)}</small>}
        </label>)}
      </div>
      <div><button type="submit" className="secondary" disabled={check.isPending}>
        {check.isPending ? 'Đang kiểm…' : 'Kiểm điều khoản'}</button></div>
      {check.isError && <Failure message={check.error.message} />}
      {result && <div className="stack" role="status">
        {result.flags.length === 0 && <p>Đã kiểm {result.checked_requirements} điều khoản, chưa thấy dấu hiệu nào theo bộ luật hiện có.</p>}
        {result.flags.length > 0 && <ul className="restrictive-list">
          {result.flags.map(flag => {
            const severity = severities[flag.severity]
            return <li key={flag.rule_id + flag.requirement_id}>
              <div className="workflow-actions"><span className={'badge badge-' + severity.tone}>{severity.label}</span>
                <a className="text-link" target="_blank" rel="noreferrer"
                  href={pdfUrl(tender.id, tender.document_version, flag.page_number)}>Trang {flag.page_number}</a></div>
              <p>{flag.explanation}</p>
              <p className="muted">{flag.legal_basis}</p>
            </li>
          })}
        </ul>}
        {result.draft && <>
          <label className="field">Bản nháp đề nghị làm rõ
            <textarea readOnly rows={12} value={result.draft} /></label>
          <div><button type="button" className="secondary" onClick={() => {
            void navigator.clipboard.writeText(result.draft ?? '').then(() => setCopied(true), () => setCopied(false))
          }}>{copied ? 'Đã sao chép' : 'Sao chép bản nháp'}</button></div>
        </>}
      </div>}
    </form>
  </details>
}
