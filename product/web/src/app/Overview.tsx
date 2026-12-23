import { useState } from 'react'
import * as m from 'motion/react-m'
import type { Comparison, DemoCatalog } from '../lib/demo'
import { NavIcon } from './NavIcon'
import { formatBps, formatMoney, formatNumber, Panel, StatusBadge } from './ui'
import { AnimatedNumber, SegmentedControl } from './motion'
import { GlassLink, LiquidArtwork, useGlassPointer } from './glass'

function More({ page, label }: { page: string; label: string }) {
  return <GlassLink className="more" href={'#' + page} label={label} title={label}><NavIcon name="arrow" /></GlassLink>
}

function Capacity({ result }: { result: Comparison }) {
  const [staff, setStaff] = useState(true)
  const used = staff ? result.scenario.peak_staff : result.scenario.peak_equipment
  const capacity = staff ? result.input.staff_capacity : result.input.equipment_capacity
  const ratio = capacity && used !== null ? used / capacity : null
  return <Panel title="Nguồn lực" action={<SegmentedControl label="Loại nguồn lực"
    options={['Nhân sự', 'Thiết bị']} value={staff ? 0 : 1} onChange={value => setStaff(value === 0)} />}>
    <div className="gauge" aria-live="polite">
      <svg viewBox="0 0 240 130" aria-hidden="true">
        {Array.from({ length: 51 }, (_, i) =>
          <m.path key={i} d="M12 120h25" transform={'rotate(' + i * 3.6 + ' 120 120)'}
            initial={false} animate={{ stroke: ratio !== null && i < Math.round(ratio * 51) ? '#39735a' : '#e6ece8' }}
            transition={{ duration: .22, delay: i * .004 }} strokeWidth="3.7" strokeLinecap="round" />)}
      </svg>
      <div><strong>{ratio === null ? '—' : <><AnimatedNumber value={Math.round(ratio * 100)} />%</>}</strong>
        <span>{used ?? '—'} / {capacity} {staff ? 'người' : 'bộ'}</span>
      </div>
    </div>
    <div className="capacity-foot"><span>Chưa sử dụng</span><strong>{used === null ? '—' : Math.max(0, capacity - used)} {staff ? 'người' : 'bộ'}</strong></div>
  </Panel>
}

function Economics({ catalog }: { catalog: DemoCatalog }) {
  const [profit, setProfit] = useState(false)
  const rows = catalog.bids.map(bid => ({
    id: bid.id,
    values: [profit ? bid.revenue_vnd - bid.cost_vnd : bid.revenue_vnd, profit ? 0 : bid.cost_vnd],
  }))
  const max = Math.max(1, ...rows.flatMap(row => row.values.map(Math.abs)))
  return <Panel title="Tài chính cơ sở" action={<SegmentedControl label="Chỉ số tài chính"
    options={['Thu / chi', 'Lãi']} value={profit ? 1 : 0} onChange={value => setProfit(value === 1)} />}>
    <div className="legend">{profit ? <span>Lợi nhuận</span> : <><span>Doanh thu</span><span>Chi phí</span></>}<em>triệu ₫</em></div>
    <div className="chart">
      {rows.map(row => <div key={row.id} className="series">
        <div>{row.values.map((value, index) =>
          <div key={index ? 'cost' : 'revenue'} className="bar-column" role="img" aria-hidden={!value} aria-label={(index ? 'Chi phí ' : profit ? 'Lợi nhuận ' : 'Doanh thu ') + formatMoney(value)}>
            <m.div className={'bar ' + (index ? 'bar-cost' : '')} initial={{ scaleY: .04 }}
              animate={{ scaleY: Math.abs(value) / max, opacity: value ? 1 : 0 }}
              transition={{ type: 'spring', stiffness: 140, damping: 22 }} />
            <m.span className="bar-value" aria-hidden="true" initial={false}
              animate={{ y: -Math.abs(value) / max * 170 - 4, opacity: value ? 1 : 0 }}>{formatNumber(value / 1e6)}</m.span>
          </div>)}</div>
        Gói {row.id}
      </div>)}
    </div>
  </Panel>
}

function Profit({ result }: { result: Comparison }) {
  const decision = result.scenario
  const { x, y, pointer } = useGlassPointer(10)
  return <section className="profit" {...pointer}>
      <LiquidArtwork x={x} y={y} />
      <div className="profit-label">Lợi nhuận dự kiến <More page="portfolio" label="Xem danh mục" /></div>
      <div className="amount">{decision.profit_vnd === null ? <StatusBadge status={decision.status} /> :
        <><AnimatedNumber value={decision.profit_vnd / 1e6} decimals={2} /> <small>triệu ₫</small></>}</div>
      <dl>
        <div><dt>Danh mục</dt><dd>{decision.selected.join(' + ') || '—'}</dd></div>
        <div><dt>Biên lợi nhuận</dt><dd>{formatBps(decision.margin_bps)}</dd></div>
      </dl>
    </section>
}

export function Overview({ catalog, result }: { catalog: DemoCatalog; result?: Comparison }) {
  if (!result) return null
  const decision = result.scenario
  return <div className="dashboard">
    <Profit result={result} />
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
        <thead><tr><th>Gói</th><th className="num">Doanh thu</th><th className="num">Lãi cơ sở</th><th className="num">Nhân sự</th><th className="num">Thiết bị</th><th>Kịch bản</th></tr></thead>
        <tbody>{catalog.bids.map(bid => <tr key={bid.id}>
          <th scope="row">Gói {bid.id}</th><td className="num">{formatMoney(bid.revenue_vnd)}</td>
          <td className="num">{formatMoney(bid.revenue_vnd - bid.cost_vnd)}</td><td className="num">{bid.staff} người</td><td className="num">{bid.equipment} bộ</td>
          <td>{decision.selected.includes(bid.id) ? <span className="badge badge-good">Đã chọn</span> : '—'}</td>
        </tr>)}</tbody>
      </table></div>
    </Panel>
  </div>
}
