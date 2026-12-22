import type { ReactNode } from 'react'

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
