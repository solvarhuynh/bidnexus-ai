import type { CSSProperties } from 'react'
import type { Comparison, DemoCatalog } from '../lib/demo'
import { formatBps, formatMoney, formatNumber, Panel, StatusBadge } from './ui'

export function Overview({ catalog, result }: { catalog: DemoCatalog; result: Comparison | undefined }) {
  const decision = result?.scenario
  const capacity = result?.input.staff_capacity ?? catalog.defaults.staff_capacity
  const used = decision?.peak_staff
  const utilization = used == null || capacity === 0 ? 0 : Math.min(100, used / capacity * 100)
  const maxRevenue = Math.max(1, ...catalog.bids.map((bid) => bid.revenue_vnd))
  return <div className="stack overview">
    <section className="overview-summary" aria-label="Kết quả hiện tại">
      <div className="selected-summary">
        <div className="summary-label">Danh mục được chọn {decision && <StatusBadge status={decision.status} />}</div>
        <strong>{decision ? decision.selected.join(' + ') || 'Chưa có' : 'Đang tính…'}</strong>
        <a href="#live-control">Điều chỉnh kịch bản <span aria-hidden="true">↗</span></a>
      </div>
      <div className="summary-stat"><span>Lợi nhuận có điều kiện</span>
        <strong>{formatMoney(decision?.profit_vnd ?? null)}</strong>
        <span>Biên lợi nhuận <b>{formatBps(decision?.margin_bps ?? null)}</b></span>
      </div>
      <div className="summary-stat"><span>Nhân sự được bố trí</span>
        <strong>{used == null ? '—' : formatNumber(used)}<small> / {capacity} người</small></strong>
        <span>{used == null ? 'Chưa có phương án' : `${Math.max(0, capacity - used)} người còn khả dụng`}</span>
      </div>
    </section>

    <div className="overview-grid">
      <Panel title="Hiệu quả từng gói" action={<span className="chart-unit">Triệu đồng · cơ sở</span>}>
        <div className="economics-chart">
          <div className="chart-legend"><span><i className="revenue-key" />Doanh thu</span><span><i className="cost-key" />Chi phí</span></div>
          <div className="bar-chart" role="img" aria-label={catalog.bids.map((bid) =>
            `Gói ${bid.id}: doanh thu ${formatMoney(bid.revenue_vnd)}, chi phí ${formatMoney(bid.cost_vnd)}`).join('; ')}>
            {catalog.bids.map((bid) => <div className="chart-group" key={bid.id}>
              <div className="chart-bars" aria-hidden="true">
                <div className="chart-bar revenue-bar" style={{ height: `${bid.revenue_vnd / maxRevenue * 100}%` }}><span>{formatNumber(bid.revenue_vnd / 1_000_000)}</span></div>
                <div className="chart-bar cost-bar" style={{ height: `${bid.cost_vnd / maxRevenue * 100}%` }}><span>{formatNumber(bid.cost_vnd / 1_000_000)}</span></div>
              </div>
              <span>Gói {bid.id}</span>
            </div>)}
          </div>
        </div>
      </Panel>
      <Panel title="Nguồn lực hiện tại">
        <div className="capacity-summary">
          <div className="capacity-ring" style={{ '--usage': `${utilization}%` } as CSSProperties}>
            <div><strong>{used == null ? '—' : formatNumber(utilization) + '%'}</strong><span>Nhân sự</span></div>
          </div>
          <dl className="capacity-legend">
            <div><dt><i className="revenue-key" />Đã bố trí</dt><dd>{used == null ? '—' : used} người</dd></div>
            <div><dt><i className="available-key" />Khả dụng</dt><dd>{used == null ? '—' : Math.max(0, capacity - used)} người</dd></div>
          </dl>
          <a className="text-link" href="#simulation">Xem mô phỏng vận hành</a>
        </div>
      </Panel>
    </div>

    <div className="overview-grid">
      <Panel title="Gói thầu trong kịch bản" action={<a className="text-link" href="#portfolio">Xem danh mục</a>}>
        <div className="table-wrap"><table>
          <thead><tr><th>Gói thầu</th><th>Lợi nhuận cơ sở</th><th>Nhân sự</th><th>Lựa chọn hiện tại</th></tr></thead>
          <tbody>{catalog.bids.map((bid) => <tr key={bid.id}>
            <th scope="row"><span className="bid-avatar" aria-hidden="true">{bid.id}</span>Gói {bid.id}</th>
            <td>{formatMoney(bid.revenue_vnd - bid.cost_vnd)}</td><td>{bid.staff} người</td>
            <td>{decision ? <span className={decision.selected.includes(bid.id) ? 'selection-tag' : 'muted'}>
              {decision.selected.includes(bid.id) ? 'Được chọn' : 'Chưa chọn'}</span> : '—'}</td>
          </tr>)}</tbody>
        </table></div>
      </Panel>
      <Panel title="Liên danh" action={<a className="text-link" href="#consortium">Chi tiết</a>}>
        <div className="overview-partners">
          <div className="partner-avatars" aria-hidden="true">{catalog.companies.map((company) => <span key={company.id}>{company.id}</span>)}</div>
          <strong>{result ? result.consortium.options.length : '—'} phương án khả thi</strong>
          <p className="muted">{result?.consortium.options.map((option) => option.member_ids.join(' + ')).join(' hoặc ') || 'Chờ kết quả đánh giá'}</p>
          <p className="dataset-note">Bộ sinh: {catalog.dataset.generated_tenders} gói, {catalog.dataset.generated_companies} doanh nghiệp.<br />Màn hình dùng fixture A/B/C và X/Y/Z.</p>
        </div>
      </Panel>
    </div>
    <p className="overview-disclaimer">Lợi nhuận giả định các gói được chọn đều trúng thầu và thực hiện đúng dự toán.</p>
  </div>
}
