import type { CSSProperties, FormEvent } from 'react'
import type { Comparison, DemoCatalog, PortfolioDecision, ScenarioInput } from '../lib/demo'
import { formatBps, formatMoney, formatNumber, Panel, StatusBadge } from './ui'
import { AnimatedNumber } from './motion'

const reasonLabels: Record<string, string> = {
  staff_capacity: 'Vượt số nhân sự có thể bố trí',
  equipment_capacity: 'Vượt số thiết bị có thể bố trí',
  budget_capacity: 'Vượt ngân sách',
  minimum_margin: 'Không đạt biên lợi nhuận tối thiểu',
  eligibility_not_pass: 'Điều kiện tham dự chưa đạt hoặc chưa xác minh',
  bid_conflict: 'Xung đột tư cách dự thầu',
  excluded_bid: 'Gói bị loại theo lựa chọn cơ sở',
  hard_constraints: 'Các ràng buộc bắt buộc không thể thỏa đồng thời',
  no_bids_selected: 'Không có gói nào được chọn trong giới hạn hiện tại.',
}

function ResourceUse({ value, limit, unit }: { value: number | null; limit: number; unit: string }) {
  if (value === null) return <>—</>
  return <div className="usage">
    <span>{formatNumber(value)} / {formatNumber(limit)} {unit}</span>
    {limit > 0 && <meter min={0} max={limit} high={limit * 0.85} value={value}
      aria-label={unit + ' đã sử dụng'} />}
  </div>
}

function PortfolioColumn({ label, decision, staff, equipment, testId }: {
  label: string
  decision: PortfolioDecision
  staff: number
  equipment: number
  testId: string
}) {
  return <div className="result-card" data-testid={testId}>
    <div className="comparison-label"><h3>{label}</h3><StatusBadge status={decision.status} /></div>
    <div className="money-metric">
      <span>Lợi nhuận có điều kiện</span>
      <strong>{decision.profit_vnd !== null && Math.abs(decision.profit_vnd) >= 1e6 && decision.profit_vnd % 10_000 === 0
        ? <><AnimatedNumber value={decision.profit_vnd / 1e6} decimals={2} /> triệu ₫</>
        : formatMoney(decision.profit_vnd)}</strong>
    </div>
    <dl className="metrics">
      <div><dt>Gói được chọn</dt><dd>
        {decision.selected.join(' + ') || (decision.profit_vnd === null ? '—' : 'Không có')}
      </dd></div>
      <div><dt>Doanh thu</dt><dd>{formatMoney(decision.revenue_vnd)}</dd></div>
      <div><dt>Chi phí</dt><dd>{formatMoney(decision.cost_vnd)}</dd></div>
      <div><dt>Biên lợi nhuận</dt><dd>{formatBps(decision.margin_bps)}</dd></div>
      <div><dt>Nhân sự cao điểm</dt><dd><ResourceUse value={decision.peak_staff} limit={staff} unit="người" /></dd></div>
      <div><dt>Thiết bị cao điểm</dt><dd>
        <ResourceUse value={decision.peak_equipment} limit={equipment} unit="thiết bị" />
      </dd></div>
      <div><dt>Thời gian bộ giải</dt><dd>{formatNumber(decision.elapsed_ms)} ms</dd></div>
    </dl>
  </div>
}

export function PortfolioComparison({ result, catalog }: { result: Comparison; catalog: DemoCatalog }) {
  const { baseline, scenario, input } = result
  const difference = scenario.profit_vnd === null || baseline.profit_vnd === null ? null :
    scenario.profit_vnd - baseline.profit_vnd
  const diagnostics = scenario.diagnostics ?? []
  return <section className="comparison-section stack">
    <div className="delta-banner" role="status">
      <h2>So sánh danh mục</h2>
      {difference !== null && <p data-tone={difference > 0 ? 'up' : difference < 0 ? 'down' : 'flat'}>
        Chênh lệch lợi nhuận <strong>{difference > 0 ? '+' : ''}{formatMoney(difference)}</strong>
      </p>}
      {scenario.status === 'INFEASIBLE' && <p data-tone="down"><strong>Không tìm thấy danh mục thỏa mọi ràng buộc.</strong></p>}
    </div>
    <div className="comparison">
      <PortfolioColumn label="Cơ sở" decision={baseline} staff={catalog.defaults.staff_capacity}
        equipment={catalog.defaults.equipment_capacity} testId="portfolio-baseline" />
      <PortfolioColumn label="Kịch bản" decision={scenario} staff={input.staff_capacity}
        equipment={input.equipment_capacity} testId="portfolio-scenario" />
    </div>
    <div className="comparison-foot" role="status">
      {result.changes.length > 0 && <ul>{result.changes.map((change) => <li key={change}>{change}</li>)}</ul>}
      {diagnostics.length > 0 && <ul>{diagnostics.map((item, index) => <li key={item.code + index}>
        {reasonLabels[item.code] ?? item.code}
        {item.bid_ids.length > 0 && ' (' + item.bid_ids.join(' + ') + ')'}
        {item.required != null && item.available != null && ' — cần ' +
          (item.code === 'budget_capacity' ? formatMoney(item.required) : formatNumber(item.required)) +
          ', có ' + (item.code === 'budget_capacity' ? formatMoney(item.available) : formatNumber(item.available))}
      </li>)}</ul>}
      {diagnostics.length === 0 && scenario.reasons.length > 0 &&
        <ul>{scenario.reasons.map((reason) => <li key={reason}>{reasonLabels[reason] ?? reason}</li>)}</ul>}
      <p className="muted">Giả định trúng thầu và thực hiện đúng dự toán.</p>
    </div>
  </section>
}

export function Slider({ label, id, value, min = 0, max, step = 1, display, change }: {
  label: string
  id: string
  value: number
  min?: number
  max: number
  step?: number
  display: string
  change: (value: number) => void
}) {
  return <div className="slider">
    <div className="slider-heading"><label htmlFor={id}>{label}</label><output htmlFor={id}>{display}</output></div>
    <input id={id} aria-label={label} type="range" min={min} max={max} step={step}
      style={{ '--range-progress': ((value - min) / (max - min) * 100) + '%' } as CSSProperties}
      value={value} onChange={(event) => change(event.currentTarget.valueAsNumber)} />
  </div>
}

export function ScenarioForm({ catalog, draft, change, pending, onSubmit, onReset }: {
  catalog: DemoCatalog
  draft: ScenarioInput
  change: (input: ScenarioInput) => void
  pending: boolean
  onSubmit: (input: ScenarioInput) => void
  onReset: () => void
}) {
  function submit(event: FormEvent) {
    event.preventDefault()
    onSubmit(draft)
  }

  return <Panel title="Thông số" className="control-panel">
    <form className="scenario-form" aria-busy={pending} onSubmit={submit}>
      <fieldset disabled={pending}>
        <Slider label="Nhân sự khả dụng" id="staff-capacity" value={draft.staff_capacity}
          max={Math.max(30, catalog.defaults.staff_capacity * 2)} display={draft.staff_capacity + ' người'}
          change={(value) => change({ ...draft, staff_capacity: value })} />
        <Slider label="Thiết bị khả dụng" id="equipment-capacity" value={draft.equipment_capacity}
          max={Math.max(20, catalog.defaults.equipment_capacity * 2)} display={draft.equipment_capacity + ' bộ'}
          change={(value) => change({ ...draft, equipment_capacity: value })} />
        <Slider label="Khối lượng công việc" id="workload" value={draft.workload_bps} min={1000}
          max={20000} step={100} display={formatBps(draft.workload_bps)}
          change={(value) => change({ ...draft, workload_bps: value })} />
        <Slider label="Biên lợi nhuận tối thiểu" id="minimum-margin" value={draft.minimum_margin_bps}
          max={9999} display={formatBps(draft.minimum_margin_bps)}
          change={(value) => change({ ...draft, minimum_margin_bps: value })} />
        <label className="field" htmlFor="budget">Ngân sách (triệu ₫)
          <input id="budget" type="number" min="0" max="1000000" step="0.000001" placeholder="Không giới hạn"
            value={draft.budget_vnd === null ? '' : draft.budget_vnd / 1_000_000}
            onChange={(event) => change({
              ...draft, budget_vnd: Number.isNaN(event.currentTarget.valueAsNumber) ? null :
                Math.round(event.currentTarget.valueAsNumber * 1_000_000),
            })} />
        </label>
      </fieldset>

      <fieldset disabled={pending}>
        <legend>Chi phí và lựa chọn gói thầu</legend>
        {catalog.bids.map((bid) => <div key={bid.id} className="bid-controls">
          <strong>Gói {bid.id}</strong>
          <label className="field" htmlFor={'cost-' + bid.id}>Δ chi phí (triệu ₫)
            <input id={'cost-' + bid.id} type="number" step="0.000001" min={-bid.cost_vnd / 1_000_000} max="1000"
              defaultValue={(draft.cost_deltas_vnd[bid.id] ?? 0) / 1_000_000}
              onChange={(event) => change({
                ...draft,
                cost_deltas_vnd: {
                  ...draft.cost_deltas_vnd, [bid.id]: Math.round((event.currentTarget.valueAsNumber || 0) * 1_000_000),
                },
              })} />
          </label>
          <label className="field" htmlFor={'bid-' + bid.id}>Lựa chọn
            <select id={'bid-' + bid.id}
              value={draft.forced_ids.includes(bid.id) ? 'forced' : draft.locked_ids.includes(bid.id) ? 'locked' : 'auto'}
              onChange={(event) => {
                const mode = event.currentTarget.value
                const forced = draft.forced_ids.filter((id) => id !== bid.id)
                const locked = draft.locked_ids.filter((id) => id !== bid.id)
                if (mode === 'forced') forced.push(bid.id)
                if (mode === 'locked') locked.push(bid.id)
                change({ ...draft, forced_ids: forced, locked_ids: locked })
              }}>
              <option value="auto">Tự động</option>
              <option value="locked">Giữ lựa chọn cơ sở</option>
              <option value="forced">Ép chọn</option>
            </select>
          </label>
        </div>)}
      </fieldset>
      <fieldset disabled={pending}>
        <legend>Đối tác rút khỏi phương án</legend>
        {catalog.companies.filter((company) => company.id !== 'X').map((company) => (
          <label className="check-field" key={company.id} htmlFor={'withdraw-' + company.id}>
            <input type="checkbox" id={'withdraw-' + company.id} checked={draft.withdrawn_ids.includes(company.id)}
              onChange={(event) => change({
                ...draft, withdrawn_ids: event.currentTarget.checked ? [...draft.withdrawn_ids, company.id] :
                  draft.withdrawn_ids.filter((id) => id !== company.id),
              })} />
            Doanh nghiệp {company.id} rút lui
          </label>
        ))}
      </fieldset>
      <div className="form-actions">
        <button type="submit" disabled={pending}>{pending ? 'Đang tính…' : 'Tính lại kịch bản'}</button>
        <button type="button" className="secondary" disabled={pending} onClick={onReset}>Đặt lại</button>
      </div>
    </form>
  </Panel>
}
