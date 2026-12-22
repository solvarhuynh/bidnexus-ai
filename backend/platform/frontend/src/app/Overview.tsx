import { useState } from 'react'
import type { Comparison, DemoCatalog } from '../lib/demo'
import { NavIcon } from './NavIcon'
import { formatBps, formatMoney, formatNumber, Panel, StatusBadge } from './ui'

function More({ page, label }: { page: string; label: string }) {
  return <a className="more" href={'#' + page} aria-label={label} title={label}><NavIcon name="arrow" /></a>
}

function Capacity({ result }: { result: Comparison }) {
  const [staff, setStaff] = useState(true)
  const used = staff ? result.scenario.peak_staff : result.scenario.peak_equipment
  const capacity = staff ? result.input.staff_capacity : result.input.equipment_capacity
  const ratio = capacity && used !== null ? used / capacity : null
  return <Panel title="Nguồn lực" action={<div className="switcher">
    <button aria-pressed={staff} onClick={() => setStaff(true)}>Nhân sự</button>
    <button aria-pressed={!staff} onClick={() => setStaff(false)}>Thiết bị</button>
  </div>}>
    <div className="gauge" aria-live="polite">
      <svg viewBox="0 0 240 130" aria-hidden="true">
        {Array.from({ length: 51 }, (_, i) =>
          <path key={i} d="M12 120h25" transform={'rotate(' + i * 3.6 + ' 120 120)'}
            stroke={ratio !== null && i < Math.round(ratio * 51) ? 'currentColor' : '#e8ebe9'}
            style={{ animationDelay: i * 8 + 'ms' }} strokeWidth="3.7" strokeLinecap="round" />)}
      </svg>
      <div key={String(staff)}><strong>{ratio === null ? '—' : Math.round(ratio * 100) + '%'}</strong>
        <span>{used ?? '—'} / {capacity} {staff ? 'người' : 'bộ'}</span>
      </div>
    </div>
  </Panel>
}

function Economics({ catalog }: { catalog: DemoCatalog }) {
  const [profit, setProfit] = useState(false)
  const rows = catalog.bids.map(bid => ({
    id: bid.id,
    values: profit ? [bid.revenue_vnd - bid.cost_vnd] : [bid.revenue_vnd, bid.cost_vnd],
  }))
  const max = Math.max(1, ...rows.flatMap(row => row.values.map(Math.abs)))
  return <Panel title="Tài chính cơ sở" action={<div className="switcher">
    <button aria-pressed={!profit} onClick={() => setProfit(false)}>Thu / chi</button>
    <button aria-pressed={profit} onClick={() => setProfit(true)}>Lãi</button>
  </div>}>
    <div className="legend">{profit ? 'Lợi nhuận' : <><span>Doanh thu</span><span>Chi phí</span></>} · Triệu ₫</div>
    <div className="chart" key={String(profit)}>
      {rows.map(row => <div key={row.id} className="series">
        <div>{row.values.map((value, index) =>
          <div key={index} className="bar" style={{ height: Math.abs(value) / max * 100 + '%' }}
            title={formatMoney(value)}><span>{formatNumber(value / 1e6)}</span></div>)}</div>
        Gói {row.id}
      </div>)}
    </div>
  </Panel>
}

export function Overview({ catalog, result }: { catalog: DemoCatalog; result?: Comparison }) {
  if (!result) return null
  const decision = result.scenario
  return <div className="dashboard">
    <section className="profit">
      <div>Lợi nhuận dự kiến <More page="portfolio" label="Xem danh mục" /></div>
      <div className="amount">{decision.profit_vnd === null ? <StatusBadge status={decision.status} /> :
        <>{formatNumber(decision.profit_vnd / 1e6)} <small>triệu ₫</small></>}</div>
      <dl>
        <div><dt>Danh mục</dt><dd>{decision.selected.join(' + ') || '—'}</dd></div>
        <div><dt>Biên lợi nhuận</dt><dd>{formatBps(decision.margin_bps)}</dd></div>
      </dl>
    </section>
    <Capacity result={result} />
    <Economics catalog={catalog} />
    <Panel title="Liên danh" action={<More page="consortium" label="Xem liên danh" />}>
      <div className="partners">
        {result.consortium.options.map(option => <a href="#consortium" key={option.member_ids.join()}>
          <div className="faces" aria-hidden="true">{option.member_ids.map(id => <i key={id}>{id}</i>)}</div>
          {option.member_ids.join(' + ')}<StatusBadge status={option.status} />
        </a>)}
        {!result.consortium.options.length && <p className="muted">Chưa có liên danh phù hợp.</p>}
        <a className="company-link" href="#companies">Hồ sơ doanh nghiệp <NavIcon name="companies" /></a>
      </div>
    </Panel>
    <Panel title="Gói thầu" className="bids" action={<More page="portfolio" label="Chi tiết các gói" />}>
      <div className="table-wrap"><table>
        <thead><tr><th>Gói</th><th>Doanh thu</th><th>Lãi cơ sở</th><th>Nhân sự</th><th>Thiết bị</th><th>Kịch bản</th></tr></thead>
        <tbody>{catalog.bids.map(bid => <tr key={bid.id}>
          <th scope="row">Gói {bid.id}</th><td>{formatMoney(bid.revenue_vnd)}</td>
          <td>{formatMoney(bid.revenue_vnd - bid.cost_vnd)}</td><td>{bid.staff} người</td><td>{bid.equipment} bộ</td>
          <td>{decision.selected.includes(bid.id) ? <span className="badge badge-good">Đã chọn</span> : '—'}</td>
        </tr>)}</tbody>
      </table></div>
    </Panel>
  </div>
}
