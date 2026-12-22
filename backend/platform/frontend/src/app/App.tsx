import { useMutation, useQuery } from '@tanstack/react-query'
import { useState, useSyncExternalStore } from 'react'
import { calculate, fetchCatalog } from '../lib/demo'
import type { Comparison, DemoCatalog, ScenarioInput } from '../lib/demo'
import { fetchHealth, fetchReadiness } from '../lib/status'
import { BidTable, Companies, Consortium, Reports, Simulation } from './DecisionViews'
import { Documents } from './Documents'
import { PortfolioComparison, ScenarioForm } from './Portfolio'
import { Failure, formatMoney, formatNumber, Panel } from './ui'
import { NavIcon } from './NavIcon'

const pages = [
  ['overview', 'Tổng quan', '⌂'],
  ['tenders', 'Hồ sơ thầu', '▤'],
  ['companies', 'Doanh nghiệp', '▥'],
  ['consortium', 'Liên danh', '◇'],
  ['simulation', 'Mô phỏng', '◷'],
  ['portfolio', 'Danh mục dự thầu', '▦'],
  ['live-control', 'Điều hành kịch bản', '⊞'],
  ['execution', 'Báo cáo', '▧'],
] as const

function subscribeToHash(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

function getHash() {
  return window.location.hash.slice(1)
}

function SystemStatus() {
  const health = useQuery({ queryKey: ['health'], queryFn: ({ signal }) => fetchHealth(signal) })
  const readiness = useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => fetchReadiness(signal),
  })
  const pending = health.isFetching || readiness.isFetching
  const backendStatus = health.isFetching ? 'Đang kiểm tra' :
    health.isError ? 'Không kết nối được backend' : 'Backend đang hoạt động'
  const databaseStatus = readiness.isFetching ? 'Đang kiểm tra' :
    readiness.isError ? 'Không đọc được trạng thái' :
    readiness.data?.database === 'ok' ? 'PostgreSQL sẵn sàng' :
    readiness.data?.database === 'not_configured' ? 'Chưa cấu hình PostgreSQL' :
    'PostgreSQL chưa sẵn sàng'

  return <Panel title="Trạng thái hệ thống" action={
    <button className="secondary" type="button" disabled={pending} onClick={() => {
      void health.refetch()
      void readiness.refetch()
    }}>Kiểm tra lại</button>
  }>
    <dl className="metrics panel-body" aria-live="polite">
      <div><dt>API <code>/health</code></dt><dd>{backendStatus}</dd></div>
      <div><dt>Cơ sở dữ liệu <code>/ready</code></dt><dd>{databaseStatus}</dd></div>
    </dl>
  </Panel>
}

function Overview({ catalog, result }: { catalog: DemoCatalog; result: Comparison | undefined }) {
  return <section className="overview-sheet">
    <div>
      <h2>Bộ dữ liệu đấu thầu giả lập</h2>
      <p>Thử thay đổi chi phí, nguồn lực và đối tác để xem phương án dự thầu được tính lại.</p>
      <a className="button" href="#live-control">Mở điều hành kịch bản</a>
    </div>
    <dl className="overview-metrics">
      <div><dt>Gói thầu sinh</dt><dd>{catalog.dataset.generated_tenders}</dd></div>
      <div><dt>Doanh nghiệp sinh</dt><dd>{catalog.dataset.generated_companies}</dd></div>
      <div><dt>Lợi nhuận danh mục cơ sở</dt><dd>{formatMoney(result?.baseline.profit_vnd ?? null)}</dd></div>
    </dl>
  </section>
}

export function App() {
  const hash = useSyncExternalStore(subscribeToHash, getHash)
  const [id, title] = pages.find(([key]) => key === hash) ?? pages[0]
  const [draft, setDraft] = useState<ScenarioInput | null>(null)
  const [formVersion, setFormVersion] = useState(0)
  const [history, setHistory] = useState<Comparison[]>([])
  const catalog = useQuery({
    queryKey: ['demo-catalog'], queryFn: ({ signal }) => fetchCatalog(signal), staleTime: Infinity,
  })
  const defaults = catalog.data?.defaults
  const baseline = useQuery({
    queryKey: ['demo-baseline', defaults, catalog.data?.dataset.version],
    enabled: !!defaults && id !== 'tenders' && id !== 'companies',
    queryFn: ({ signal }) => {
      if (!defaults) throw new Error('Chưa tải được giả định cơ sở.')
      return calculate(defaults, signal)
    },
    staleTime: Infinity,
  })
  const calculation = useMutation({
    mutationFn: (input: ScenarioInput) => calculate(input),
    onSuccess: (response) => {
      setHistory((previous) => [response, ...previous.filter((item) => item.scenario_id !== response.scenario_id)].slice(0, 20))
    },
  })
  const result = history[0] ?? baseline.data
  const data = catalog.data

  function resetScenario() {
    if (!defaults) return
    setDraft(defaults)
    setFormVersion((version) => version + 1)
    calculation.mutate(defaults)
  }

  let content
  if (id === 'tenders') {
    content = <Documents />
  } else if (catalog.isError || !data) {
    content = catalog.isError ? <Failure message={catalog.error.message} retry={() => { void catalog.refetch() }} /> :
      <p className="empty-state" role="status">Đang tải dữ liệu giả lập…</p>
  } else if (id === 'overview') {
    content = <>
      <Overview catalog={data} result={result} />
      {!result && baseline.isError && <Failure message={baseline.error.message} retry={() => { void baseline.refetch() }} />}
      {!result && baseline.isFetching && <p className="empty-state" role="status">Đang tính danh mục cơ sở…</p>}
    </>
  } else if (id === 'companies') {
    content = <Companies catalog={data} />
  } else if (id === 'live-control') {
    content = <div className="workspace">
      <ScenarioForm key={formVersion} catalog={data} draft={draft ?? data.defaults} change={setDraft}
        pending={calculation.isPending} onSubmit={calculation.mutate} onReset={resetScenario} />
      <div className="stack" aria-busy={calculation.isPending || baseline.isFetching}>
        {calculation.isError && <Failure message={calculation.error.message} />}
        {!result && baseline.isError && <Failure message={baseline.error.message} retry={() => { void baseline.refetch() }} />}
        {!result && baseline.isFetching && <p className="empty-state" role="status">Đang tính danh mục cơ sở…</p>}
        {result && <>
          {draft && JSON.stringify(draft) !== JSON.stringify(result.input) && <p className="muted" role="status">
            Kết quả đang hiển thị thuộc lần tính gần nhất.
          </p>}
          <PortfolioComparison catalog={data} result={result} />
          <Consortium result={result} compact />
          <p className="muted">Thời gian tính phía máy chủ {formatNumber(result.elapsed_ms)} ms</p>
        </>}
      </div>
    </div>
  } else if (!result) {
    content = baseline.isError ? <Failure message={baseline.error.message} retry={() => { void baseline.refetch() }} /> :
      <p className="empty-state" role="status">Đang tính danh mục cơ sở…</p>
  } else if (id === 'consortium') {
    content = <div className="stack"><Consortium result={result} sources={data.requirement_sources} />
      <a className="text-link" href="#live-control">Thử kịch bản đối tác rút lui</a></div>
  } else if (id === 'simulation') {
    content = <Simulation result={result} />
  } else if (id === 'portfolio') {
    content = <div className="stack">
      <PortfolioComparison result={result} catalog={data} />
      <BidTable catalog={data} result={result} />
    </div>
  } else {
    content = <Reports result={result} catalog={data} history={history} />
  }

  return (
    <div className="layout">
      <a className="skip-link" href="#main-content" onClick={(event) => {
        event.preventDefault()
        document.getElementById('main-content')?.focus()
      }}>Chuyển đến nội dung</a>
      <aside className="sidebar">
        <a className="brand" href="#overview"><span aria-hidden="true" className="brand-mark" /><span>BidNexus<span className="brand-ai">AI</span></span></a>
        <div className="workspace-label">Không gian đấu thầu</div>
        <nav aria-label="Các phân hệ">
          {pages.map(([key, label]) => (
            <a key={key} href={'#' + key} aria-current={id === key ? 'page' : undefined}>
              <NavIcon name={key} />{label}
            </a>
          ))}
        </nav>
        <div className="sidebar-foot"><span className="workspace-avatar" aria-hidden="true">B</span><div><strong>BidNexus Workspace</strong><span>Phiên trải nghiệm</span></div></div>
      </aside>
      <div className="workspace-shell">
        <header className="topbar">
          <span className="breadcrumb">Workspace <span aria-hidden="true">/</span> <strong>{title}</strong></span>
          <span className="data-badge"><span aria-hidden="true" />Dữ liệu giả lập</span>
        </header>
        <main id="main-content" tabIndex={-1}>
          <div className="page-heading"><h1>{title}</h1></div>
          <div className="stack">
            {content}
            {id === 'overview' && <SystemStatus />}
          </div>
        </main>
      </div>
    </div>
  )
}
