import { useState } from 'react'
import type { Comparison, DemoCatalog, Estimate, Evaluation } from '../lib/demo'
import { PortfolioComparison } from './Portfolio'
import { formatDate, formatMoney, formatNumber, Panel, StatusBadge } from './ui'

const capabilities: Record<string, string> = {
  staff: 'Nhân sự',
  similar_contracts: 'Hợp đồng tương tự',
  equipment: 'Thiết bị',
  certificate: 'Chứng chỉ',
}

const conditionReasons: Record<string, string> = {
  member_withdrawn: 'Có đối tác đã rút lui.',
  bid_conflict: 'Trùng hoặc xung đột tư cách dự thầu.',
  consent_missing_or_inactive: 'Thiếu quyền chia sẻ hồ sơ hoặc quyền đã hết hiệu lực.',
  minimum_not_met: 'Chưa đạt một hay nhiều ngưỡng bắt buộc.',
  capacity_unconfirmed: 'Chưa có đủ bằng chứng về năng lực trong toàn bộ kỳ làm việc.',
  rule_unverified: 'Điều khoản chưa được xác minh.',
  work_share_unassigned: 'Chưa phân công phần việc tương ứng.',
  work_share_unconfirmed: 'Chưa xác minh phần việc.',
  no_verified_mandatory_rules: 'Chưa có quy tắc bắt buộc được xác minh.',
}

export function Companies({ catalog }: { catalog: DemoCatalog }) {
  return <Panel title="Hồ sơ năng lực">
    <div className="table-wrap">
      <table>
        <thead><tr><th>Doanh nghiệp</th><th>Nhân sự</th><th>Hợp đồng tương tự</th><th>Chia sẻ năng lực</th></tr></thead>
        <tbody>{catalog.companies.map((company) => <tr key={company.id}>
          <th scope="row">{company.id}</th><td>{company.staff} người</td><td>{company.similar_contracts}</td>
          <td>{company.consent ? 'Đã cấp quyền demo' : 'Chưa cấp quyền'}</td>
        </tr>)}</tbody>
      </table>
    </div>
    <p className="panel-note">
      Gói liên danh cần {catalog.requirements.minimum_staff} người và ít nhất {catalog.requirements.minimum_similar_contracts}
      {' '}hợp đồng tương tự theo giả định của hồ sơ mẫu.
    </p>
  </Panel>
}

function Conditions({ evaluation, sources }: {
  evaluation: Evaluation
  sources: DemoCatalog['requirement_sources']
}) {
  return <>{evaluation.conditions.length > 0 && <ul className="conditions">
    {evaluation.conditions.map((condition, index) => <li key={condition.rule_id + index}>
      <span>{capabilities[condition.key] ?? condition.key}</span>
      <span>Cần {formatNumber(condition.minimum)} / Có {formatNumber(condition.actual_minimum)}</span>
      <StatusBadge status={condition.status} />
      {sources.filter((source) => condition.evidence_ids.includes(source.evidence_id)).map((source) => (
        <a key={source.evidence_id} className="text-link" href={source.path}
          title={source.file_hash}>PDF mẫu, trang {source.page_number}</a>
      ))}
    </li>)}
  </ul>}
  {evaluation.reasons.length > 0 && <ul className="muted">
    {evaluation.reasons.map((reason) => <li key={reason}>{conditionReasons[reason] ?? reason}</li>)}
  </ul>}
  </>
}

export function Consortium({ result, compact = false, sources = [] }: {
  result: Comparison
  compact?: boolean
  sources?: DemoCatalog['requirement_sources']
}) {
  const { consortium, consortium_baseline, consortium_pairs, fair_share } = result
  const shareTitle = ['Đóng góp Shapley', fair_share.selected_members.join(' + ')].filter(Boolean).join(' · ')
  const baseline = consortium_baseline && <p className="muted">Cơ sở {consortium_baseline.options
    .map((option) => option.member_ids.join(' + ')).join(', ') || 'chưa có tổ hợp khả thi'}</p>
  const memberNames = consortium.options.map((option) => option.member_ids.join(' + '))
  const empty = <p className="notice">Không tìm thấy tổ hợp đủ điều kiện và còn quyền tham gia.</p>
  const shares = Object.keys(fair_share.selected_vnd).length > 0
    ? <dl className="metrics">{Object.entries(fair_share.selected_vnd).map(([company, share]) =>
      <div key={company}><dt>Doanh nghiệp {company}</dt><dd>{formatMoney(share)}</dd></div>)}</dl>
    : <p className="muted">Cần tổ hợp khả thi để tính lại đóng góp.</p>

  if (compact) return <Panel title="Liên danh khả thi" action={<StatusBadge status={consortium.status} />}>
    <div className="panel-body stack" data-testid="consortium-result">
      {baseline}
      {memberNames.length > 0 ? <p>{memberNames.join(' · ')}</p> : empty}
      <div className="fair-share">
        <h3>{shareTitle}</h3>
        {shares}
      </div>
    </div>
  </Panel>

  return <div className="stack" data-testid="consortium-result">
    <section className="stack">
      <div className="section-heading">
        <h2>Liên danh khả thi</h2><StatusBadge status={consortium.status} />
      </div>
      {baseline}
      {memberNames.length > 0 ? <ul className="consortium-options">
        {consortium.options.map((option) => <li className="result-card" key={option.member_ids.join('+')}>
          <h3>{option.member_ids.join(' + ')}</h3>
          <Conditions evaluation={option} sources={sources} />
        </li>)}
      </ul> : empty}
    </section>
    <Panel title={consortium_pairs.length > 0 ? 'Đối chiếu từng cặp' : 'Đối chiếu điều kiện'}>
      <ul className="panel-body pair-results">
        <li><details>
          <summary>Doanh nghiệp {consortium.anchor.member_ids.join(' + ')} dự thầu độc lập</summary>
          <Conditions evaluation={consortium.anchor} sources={sources} />
          <p className="muted">Bộ quy tắc {consortium.anchor.rule_version}</p>
        </details></li>
        {consortium_pairs.map((pair) => <li key={pair.member_ids.join('+')}>
          <details><summary>
            <span>{pair.member_ids.join(' + ')}</span><StatusBadge status={pair.status} />
          </summary>
            <Conditions evaluation={pair} sources={sources} />
          </details>
        </li>)}
      </ul>
    </Panel>
    <Panel title={shareTitle}>
      <div className="panel-body stack">
        {shares}
        <details><summary>Đóng góp trong tập ứng viên</summary>
          <dl className="metrics">{Object.entries(fair_share.candidates_vnd).map(([company, share]) =>
            <div key={company}><dt>Doanh nghiệp {company}</dt><dd>{formatMoney(share)}</dd></div>)}</dl>
        </details>
      </div>
    </Panel>
  </div>
}

function EstimateDetail({ title, value }: { title: string; value: Estimate | null }) {
  return <div className="result-card">
    <div className="comparison-label">
      <h3>{title}</h3>
      {value && <StatusBadge status={value.meets_sla ? 'PASS' : 'FAIL'} />}
    </div>
    {value ? <>
      <div className="money-metric"><span>Chi phí trung vị</span><strong>{formatMoney(value.median_cost_vnd)}</strong></div>
      <dl className="metrics">
        <div><dt>Khoảng chi phí</dt><dd>{formatMoney(value.min_cost_vnd)} – {formatMoney(value.max_cost_vnd)}</dd></div>
        <div><dt>Khối lượng</dt><dd>{formatNumber(value.assumptions.workload_units)} đơn vị</dd></div>
        <div><dt>Năng lực theo giờ</dt><dd>{formatNumber(value.capacity_units_per_hour)} đơn vị</dd></div>
        <div><dt>Thời gian ước tính</dt><dd>{formatNumber(value.estimated_hours)} giờ</dd></div>
        <div><dt>Thời hạn dịch vụ</dt><dd>{formatNumber(value.assumptions.sla_hours)} giờ</dd></div>
        <div><dt>Khối lượng thiếu</dt><dd>{formatNumber(value.shortage_units)} đơn vị</dd></div>
      </dl>
      <details>
        <summary>Giả định lấy mẫu</summary>
        <p className="muted">{value.cost_distribution}</p>
        <p className="muted">Seed {value.assumptions.seed} · {value.assumptions.samples} mẫu · {value.model_version}</p>
      </details>
    </> : <p className="muted">Không có danh mục khả thi để mô phỏng.</p>}
  </div>
}

export function Simulation({ result }: { result: Comparison }) {
  return <section className="comparison-section stack">
    <h2>Mô phỏng trước và sau</h2>
    <div className="comparison">
      <EstimateDetail title="Cơ sở" value={result.simulation.baseline} />
      <EstimateDetail title="Kịch bản" value={result.simulation.scenario} />
    </div>
    <p className="muted">Đơn vị công việc và thời hạn dịch vụ là giả định mô phỏng trên dữ liệu giả lập.</p>
  </section>
}

export function BidTable({ catalog, result }: { catalog: DemoCatalog; result: Comparison }) {
  return <Panel title="Chi phí và giá sàn nội bộ">
    <div className="table-wrap">
      <table>
        <thead><tr><th>Gói thầu</th><th className="num">Doanh thu</th><th className="num">Chi phí cơ sở</th><th className="num">Nhân sự cơ sở</th><th className="num">Giá sàn kịch bản</th></tr></thead>
        <tbody>{catalog.bids.map((bid) => <tr key={bid.id}>
          <th scope="row">{bid.id}</th><td className="num">{formatMoney(bid.revenue_vnd)}</td><td className="num">{formatMoney(bid.cost_vnd)}</td>
          <td className="num">{bid.staff} người</td><td className="num">{formatMoney(result.scenario.floor_prices_vnd[bid.id] ?? null)}</td>
        </tr>)}</tbody>
      </table>
    </div>
  </Panel>
}

export function Reports({ catalog, result, history }: { catalog: DemoCatalog; result: Comparison; history: Comparison[] }) {
  const [selectedId, setSelectedId] = useState('')
  const preview = history.find((entry) => entry.scenario_id === selectedId) ?? result
  return <div className="stack">
    <Panel title="Kịch bản trong phiên">
      {history.length === 0 ? <p className="panel-note">
        Hãy <a className="text-link" href="#live-control">tính một kịch bản</a> để tạo mốc so sánh trong phiên này.
      </p> : <div className="table-wrap">
        <table><thead><tr><th>Thời điểm (Việt Nam)</th><th>Danh mục</th><th>Trạng thái</th><th>Kết quả</th></tr></thead>
          <tbody>{history.map((entry) => <tr key={entry.scenario_id}>
            <th scope="row">{formatDate(entry.calculated_at)}</th>
            <td>{entry.scenario.selected.join(' + ') || '—'}</td>
            <td><StatusBadge status={entry.scenario.status} /></td>
            <td><button type="button" className="text-link" aria-pressed={preview.scenario_id === entry.scenario_id}
              onClick={() => setSelectedId(entry.scenario_id)}>Xem kết quả</button></td>
          </tr>)}</tbody>
        </table>
      </div>}
    </Panel>
    <section className="stack">
      <h2>Xem trước báo cáo</h2>
      <details className="result-card">
        <summary>Thông tin lần tính</summary>
        <dl className="metrics">
          <div><dt>Phiên bản dữ liệu</dt><dd>{preview.dataset_version}</dd></div>
          <div><dt>Mã lần tính</dt><dd className="break-value">{preview.scenario_id}</dd></div>
          <div><dt>Thời gian xử lý</dt><dd>{formatNumber(preview.elapsed_ms)} ms</dd></div>
        </dl>
      </details>
      <PortfolioComparison result={preview} catalog={catalog} />
      <Consortium result={preview} compact />
    </section>
  </div>
}
