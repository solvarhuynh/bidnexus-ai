import { useId, useState } from 'react'
import type { ReactNode } from 'react'
import { NavIcon } from './NavIcon'

const numberFormat = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 })
const amountFormat = new Intl.NumberFormat('vi-VN')
const dateFormat = new Intl.DateTimeFormat('vi-VN', {
  dateStyle: 'short', timeStyle: 'medium', timeZone: 'Asia/Ho_Chi_Minh',
})

export function formatNumber(value: number | null) {
  return value === null ? '—' : numberFormat.format(value)
}

export function formatMoney(value: number | null) {
  if (value === null) return '—'
  return Math.abs(value) >= 1_000_000 && value % 10_000 === 0
    ? numberFormat.format(value / 1_000_000) + ' triệu ₫'
    : amountFormat.format(value) + ' ₫'
}

export function formatBps(value: number | null) {
  return value === null ? '—' : formatNumber(value / 100) + '%'
}

export function formatDate(value: string) {
  return dateFormat.format(new Date(value))
}

// Dates arrive as ISO calendar days; reorder them without a timezone conversion.
export function formatDay(value: string) {
  return value.split('-').reverse().join('/')
}

const statusLabels: Record<string, string> = {
  OPTIMAL: 'Tối ưu',
  FEASIBLE: 'Khả thi',
  INFEASIBLE: 'Không khả thi',
  UNKNOWN: 'Chưa xác định',
  MODEL_INVALID: 'Mô hình không hợp lệ',
  PASS: 'Đạt',
  FAIL: 'Không đạt',
  UNVERIFIED: 'Chưa xác minh',
}

export function StatusBadge({ status }: { status: string }) {
  const tone = ['OPTIMAL', 'FEASIBLE', 'PASS'].includes(status) ? 'good' :
    ['INFEASIBLE', 'FAIL', 'MODEL_INVALID'].includes(status) ? 'bad' : 'warn'
  return <span className={'badge badge-' + tone} title={status}>{statusLabels[status] ?? status}</span>
}

export function Panel({ title, children, action, className = '' }: {
  title: string
  children: ReactNode
  action?: ReactNode
  className?: string
}) {
  return (
    <section className={'panel ' + className}>
      <div className="panel-heading"><h2>{title}</h2>{action}</div>
      {children}
    </section>
  )
}

// The native input covers the zone, so clicking, dropping and keyboard use stay native.
export function FileDrop({ label, name, required, disabled, onFile }: {
  label: string
  name?: string
  required?: boolean
  disabled?: boolean
  onFile?: (file: File | null) => void
}) {
  const id = useId()
  const [file, setFile] = useState<File | null>(null)
  const [over, setOver] = useState(false)
  const [error, setError] = useState(false)
  return <div className="file-drop" data-over={over} data-filled={!!file}>
    <input id={id} name={name} type="file" accept=".pdf,application/pdf" required={required} disabled={disabled}
      aria-describedby={id + '-hint'}
      onDragEnter={() => setOver(true)} onDragLeave={() => setOver(false)} onDrop={() => setOver(false)}
      onChange={event => {
        const next = event.target.files?.[0] ?? null
        // Dropped files bypass the accept attribute.
        const rejected = !!next && next.type !== 'application/pdf' && !next.name.toLowerCase().endsWith('.pdf')
        if (rejected) event.target.value = ''
        setError(rejected)
        setFile(rejected ? null : next)
        onFile?.(rejected ? null : next)
      }} />
    <span className="file-drop-icon"><NavIcon name={file ? 'check' : 'upload'} /></span>
    <label htmlFor={id}>{label}</label>
    <span id={id + '-hint'} className="file-drop-hint" role={error ? 'alert' : undefined}>
      {error ? 'Chỉ nhận tệp PDF. Chọn tệp khác.' :
        file ? file.name + ' (' + formatNumber(file.size / 1_048_576) + ' MB)' : 'Kéo tệp vào đây hoặc bấm để chọn'}</span>
  </div>
}

export function Failure({ message, retry }: { message: string; retry?: () => void }) {
  return <div className="notice notice-error" role="alert">
    <p>{message}</p>
    {retry && <button type="button" className="secondary" onClick={retry}>Thử lại</button>}
  </div>
}

export function LoadingState({ label }: { label: string }) {
  return <div className="loading-state" role="status">
    <span className="sr-only">{label}</span>
    <div className="skeleton" /><div className="skeleton" />
    <div className="skeleton" /><div className="skeleton" />
  </div>
}
