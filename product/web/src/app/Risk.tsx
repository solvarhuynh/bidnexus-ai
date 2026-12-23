import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { fetchRiskDefaults, planRisk } from '../lib/risk'
import type { RiskControls, RiskMetrics, RiskPlan } from '../lib/risk'
import { Slider } from './Portfolio'
import { Failure, formatBps, formatDay, formatMoney, formatNumber, LoadingState, Panel } from './ui'

const reasonLabels: Record<string, string> = {
  capacity_risk: 'Thêm gói này sẽ vượt giới hạn rủi ro hoặc lãi kỳ vọng giảm',
  non_positive_expected_profit: 'Lãi kỳ vọng không dương',
  minimum_margin: 'Không mức giá nào đạt biên tối thiểu',
  eligibility_not_pass: 'Chưa đủ điều kiện tham dự',
}

// Expected values carry spurious single-dong digits; the decision needs 0.1 million.
function formatExpected(value: number) {
  return formatMoney(Math.round(value / 100_000) * 100_000)
}

function PlanColumn({ title, note, count, metrics, showBackup }: {
  title: string
  note: string
  count: number
  metrics: RiskMetrics
  showBackup: boolean
}) {
  return <div className="result-card">
    <h3>{title}</h3>
    <p className="muted">{note}</p>
    <div className="money-metric"><span>Lãi kỳ vọng</span><strong>{formatExpected(metrics.expected_profit_vnd)}</strong></div>
    <dl className="metrics">
      <div><dt>Số gói nộp</dt><dd>{count}</dd></div>
      <div><dt>Số gói trúng trung bình</dt><dd>{formatNumber(Math.round(metrics.expected_wins_milli / 100) / 10)}</dd></div>
      <div><dt>Xác suất thiếu người</dt><dd>{formatBps(metrics.overflow_probability_bps)}</dd></div>
      <div><dt>Lãi khi kém may (P10)</dt><dd>{formatExpected(metrics.profit_p10_vnd)}</dd></div>
      <div><dt>Lãi khi thuận lợi (P90)</dt><dd>{formatExpected(metrics.profit_p90_vnd)}</dd></div>
      {showBackup && <div><dt>Chi phí dự phòng trung bình</dt><dd>{formatExpected(metrics.expected_backup_cost_vnd)}</dd></div>}
    </dl>
  </div>
}

function TenderPrices({ plan }: { plan: RiskPlan }) {
  const levels = plan.tenders[0]?.prices ?? []
  return <Panel title="Mức giá theo từng gói">
    <div className="table-wrap"><table className="risk-table">
      <thead><tr>
        <th scope="col">Gói</th><th scope="col" className="num">Giá gói</th><th scope="col" className="num">Người/tuần</th>
        {levels.map(level => <th scope="col" className="num" key={level.option_id}>Giá {formatBps(level.price_ratio_bps)}<br />
          trúng {formatBps(level.win_probability_bps)}</th>)}
        <th scope="col">Quyết định</th>
      </tr></thead>
      <tbody>{plan.tenders.map(tender => {
        const chosen = tender.prices.find(price => price.option_id === tender.chosen_option)
        return <tr key={tender.id}>
          <th scope="row">{tender.id}</th>
          <td className="num">{formatMoney(tender.budget_vnd)}</td>
          <td className="num">{tender.staff}</td>
          {tender.prices.map(price => <td className="num" key={price.option_id} data-chosen={price === chosen}>
            {formatExpected(price.expected_profit_vnd)}{price === chosen && <span className="sr-only"> (được chọn)</span>}</td>)}
          <td className="risk-reason">{chosen ? 'Nộp giá ' + formatMoney(chosen.price_vnd) :
            reasonLabels[tender.excluded_reason ?? ''] ?? 'Không nộp'}</td>
        </tr>
      })}</tbody>
    </table></div>
    <p className="panel-note">Ô số là lãi kỳ vọng nếu nộp ở mức giá đó, đã trừ chi phí làm hồ sơ. Ô tô màu là mức giá được chọn.</p>
  </Panel>
}

function RiskResult({ plan }: { plan: RiskPlan }) {
  const { cautious, chosen, input } = plan
  const gain = chosen.expected_profit_vnd - cautious.expected_profit_vnd
  const submitted = (field: 'cautious_option' | 'chosen_option') => plan.tenders.filter(tender => tender[field]).length
  return <>
    <section className="comparison-section stack">
      <div className="delta-banner" role="status">
        <h2>Cùng {input.staff_capacity} người, hai cách nộp thầu</h2>
        <p data-tone={gain > 0 ? 'up' : gain < 0 ? 'down' : 'flat'}>Chênh lệch lãi kỳ vọng{' '}
          <strong>{gain > 0 ? '+' : ''}{formatExpected(gain)}</strong></p>
      </div>
      {!plan.within_limit && <p className="notice" role="alert">
        Kiểm lại trên kịch bản mới, xác suất thiếu người là {formatBps(chosen.overflow_probability_bps)}, cao hơn giới hạn{' '}
        {formatBps(input.alpha_bps)}. Giảm giới hạn hoặc thêm người dự phòng trước khi dùng phương án này.</p>}
      <div className="comparison">
        <PlanColumn title="Nộp vừa sức" note="Trúng hết vẫn đủ người" count={submitted('cautious_option')}
          metrics={cautious} showBackup={input.backup_staff > 0} />
        <PlanColumn title="Nộp theo xác suất" note={'Chấp nhận tối đa ' + formatBps(input.alpha_bps) + ' khả năng thiếu người'}
          count={submitted('chosen_option')} metrics={chosen} showBackup={input.backup_staff > 0} />
      </div>
    </section>
    <TenderPrices plan={plan} />
    <Panel title="Khả năng thiếu người theo tuần">
      <div className="table-wrap"><table>
        <thead><tr><th scope="col">Tuần bắt đầu</th><th scope="col" className="num">Nộp vừa sức</th>
          <th scope="col" className="num">Nộp theo xác suất</th></tr></thead>
        <tbody>{plan.weeks.map(week => <tr key={week.week}><th scope="row">{formatDay(week.week)}</th>
          <td className="num">{formatBps(week.cautious_overflow_bps)}</td>
          <td className="num">{formatBps(week.chosen_overflow_bps)}</td></tr>)}</tbody>
      </table></div>
    </Panel>
    <p className="muted">Xác suất trúng ở mỗi mức giá là giả định, chưa ước lượng từ dữ liệu đấu thầu Việt Nam. Các gói được coi là
      trúng hay trượt độc lập với nhau. Kết quả đo trên {formatNumber(chosen.scenarios)} kịch bản mới, khác với kịch bản dùng để chọn gói.
      Mỗi lần thiếu người bị trừ {formatMoney(plan.overflow_penalty_vnd)}; người dự phòng tính{' '}
      {formatMoney(plan.backup_cost_per_person_week_vnd)}/người/tuần khi phải dùng.</p>
  </>
}

export function Risk() {
  const defaults = useQuery({
    queryKey: ['risk-defaults'], queryFn: ({ signal }) => fetchRiskDefaults(signal), staleTime: Infinity,
  })
  const [draft, setDraft] = useState<RiskControls | null>(null)
  const [submitted, setSubmitted] = useState<RiskControls | null>(null)
  const controls = submitted ?? defaults.data
  const plan = useQuery({
    enabled: !!controls, queryKey: ['risk-plan', controls],
    queryFn: ({ signal }) => planRisk(controls!, signal),
    staleTime: Infinity, placeholderData: keepPreviousData,
  })
  if (defaults.isError) return <Failure message={defaults.error.message} retry={() => void defaults.refetch()} />
  if (!defaults.data) return <LoadingState label="Đang tải giả định…" />
  const form = draft ?? defaults.data
  const change = (next: Partial<RiskControls>) => setDraft({ ...form, ...next })

  return <div className="workspace">
    <Panel title="Thông số" className="control-panel">
      <form className="scenario-form" aria-busy={plan.isFetching} onSubmit={event => {
        event.preventDefault()
        setSubmitted(form)
      }}>
        <fieldset disabled={plan.isFetching}>
          <Slider label="Nhân sự mỗi tuần" id="risk-staff" value={form.staff_capacity} max={40}
            display={form.staff_capacity + ' người'} change={staff_capacity => change({ staff_capacity })} />
          <Slider label="Giới hạn khả năng thiếu người" id="risk-alpha" value={form.alpha_bps} max={2000} step={100}
            display={formatBps(form.alpha_bps)} change={alpha_bps => change({ alpha_bps })} />
          <Slider label="Người dự phòng từ đối tác" id="risk-backup" value={form.backup_staff} max={12}
            display={form.backup_staff + ' người'} change={backup_staff => change({ backup_staff })} />
          <Slider label="Chỉnh xác suất trúng" id="risk-shift" value={form.win_shift_bps} min={-1500} max={1500} step={100}
            display={(form.win_shift_bps > 0 ? '+' : '') + formatNumber(form.win_shift_bps / 100) + ' điểm %'}
            change={win_shift_bps => change({ win_shift_bps })} />
        </fieldset>
        <div className="form-actions">
          <button type="submit" disabled={plan.isFetching}>{plan.isFetching ? 'Đang tính…' : 'Tính lại danh mục'}</button>
          <button type="button" className="secondary" disabled={plan.isFetching} onClick={() => {
            setDraft(null)
            setSubmitted(null)
          }}>Đặt lại</button>
        </div>
      </form>
    </Panel>
    <div className="stack" aria-busy={plan.isFetching}>
      {plan.isError && <Failure message={plan.error.message} retry={() => void plan.refetch()} />}
      {!plan.data && plan.isFetching && <LoadingState label="Đang mô phỏng các kịch bản trúng thầu…" />}
      {plan.data && !plan.isError && <>
        {draft && JSON.stringify(draft) !== JSON.stringify(plan.data.input) &&
          <p className="muted" role="status">Kết quả đang hiển thị thuộc lần tính gần nhất.</p>}
        <RiskResult plan={plan.data} />
      </>}
    </div>
  </div>
}
