import { useMutation, useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import * as m from 'motion/react-m'
import { spring } from './motion'
import { calculate, fetchCatalog } from '../lib/demo'
import type { Comparison, ScenarioInput } from '../lib/demo'
import { fetchHealth, fetchReadiness } from '../lib/status'
import { BidTable, Companies, Consortium, Reports, Simulation } from './DecisionViews'
import { Documents } from './Documents'
import { PortfolioComparison, ScenarioForm } from './Portfolio'
import { Failure, LoadingState, Panel } from './ui'
import { NavIcon } from './NavIcon'
import { Overview } from './Overview'
import { GlassLink } from './glass'
import { Workflow } from './Workflow'

const pages = [
  ['workspace', 'Không gian đấu thầu'],
  ['overview', 'Dữ liệu mẫu'],
  ['tenders', 'Đọc PDF mẫu'],
  ['companies', 'Doanh nghiệp'],
  ['consortium', 'Liên danh'],
  ['simulation', 'Mô phỏng'],
  ['portfolio', 'Danh mục'],
  ['live-control', 'Kịch bản'],
  ['execution', 'Báo cáo'],
] as const

function subscribeToHash(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

function getHash() {
  return window.location.hash.slice(1)
}

function SystemStatus() {
  const [open, setOpen] = useState(false)
  const health = useQuery({ enabled: open, queryKey: ['health'], queryFn: ({ signal }) => fetchHealth(signal) })
  const readiness = useQuery({
    enabled: open, queryKey: ['readiness'],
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

  return <details className="system-status" onToggle={event => setOpen(event.currentTarget.open)}><summary>Kết nối hệ thống</summary><Panel title="Trạng thái kết nối" action={
    <button className="secondary" type="button" disabled={pending} onClick={() => {
      void health.refetch()
      void readiness.refetch()
    }}>Kiểm tra lại</button>
  }>
    <dl className="metrics panel-body" aria-live="polite">
      <div><dt>API <code>/health</code></dt><dd>{backendStatus}</dd></div>
      <div><dt>Cơ sở dữ liệu <code>/ready</code></dt><dd>{databaseStatus}</dd></div>
    </dl>
  </Panel></details>
}

export function App() {
  const hash = useSyncExternalStore(subscribeToHash, getHash)
  const [id, title] = pages.find(([key]) => key === hash) ?? pages[0]
  const workspace = id === 'workspace'
  const navigation = workspace ? pages.slice(0, 2) : pages
  const [collapsed, setCollapsed] = useState(false)
  const [menu, setMenu] = useState(false)
  const menuButton = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [id])
  const [draft, setDraft] = useState<ScenarioInput | null>(null)
  const [formVersion, setFormVersion] = useState(0)
  const [history, setHistory] = useState<Comparison[]>([])
  const catalog = useQuery({
    enabled: !workspace, queryKey: ['demo-catalog'], queryFn: ({ signal }) => fetchCatalog(signal), staleTime: Infinity,
  })
  const defaults = catalog.data?.defaults
  const baseline = useQuery({
    queryKey: ['demo-baseline', defaults, catalog.data?.dataset.version],
    enabled: !workspace && !!defaults && id !== 'tenders' && id !== 'companies',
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
  if (workspace) {
    content = <Workflow />
  } else if (id === 'tenders') {
    content = <Documents />
  } else if (catalog.isError || !data) {
    content = catalog.isError ? <Failure message={catalog.error.message} retry={() => { void catalog.refetch() }} /> :
      <LoadingState label="Đang tải dữ liệu giả lập…" />
  } else if (id === 'overview') {
    content = <>
      <Overview catalog={data} result={result} />
      {!result && baseline.isError && <Failure message={baseline.error.message} retry={() => { void baseline.refetch() }} />}
      {!result && baseline.isFetching && <LoadingState label="Đang tính danh mục cơ sở…" />}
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
        {!result && baseline.isFetching && <LoadingState label="Đang tính danh mục cơ sở…" />}
        {result && <>
          {draft && JSON.stringify(draft) !== JSON.stringify(result.input) && <p className="muted" role="status">
            Kết quả đang hiển thị thuộc lần tính gần nhất.
          </p>}
          <PortfolioComparison catalog={data} result={result} />
          <Consortium result={result} compact />
        </>}
      </div>
    </div>
  } else if (!result) {
    content = baseline.isError ? <Failure message={baseline.error.message} retry={() => { void baseline.refetch() }} /> :
      <LoadingState label="Đang tính danh mục cơ sở…" />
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
    <div className="layout" data-compact={collapsed} data-menu={menu}
      onKeyDown={event => {
        if (event.key === 'Escape' && menu) {
          setMenu(false)
          menuButton.current?.focus()
        }
      }}>
      <a className="skip-link" href="#main-content" onClick={event => {
        event.preventDefault()
        document.getElementById('main-content')?.focus()
      }}>Chuyển đến nội dung</a>
      <aside className="sidebar">
        <div className="brand-row">
          <a className="brand" href="#workspace" aria-label="BidNexus AI" onClick={() => setMenu(false)}>
            <img src="/favicon.svg" alt="" width="32" height="32" />
            <span>BidNexus AI</span>
          </a>
          <button ref={menuButton} className="icon-button mobile-menu" aria-label="Menu" aria-expanded={menu}
            aria-controls="module-navigation"
            onClick={() => setMenu(!menu)}><NavIcon name={menu ? 'close' : 'menu'} /></button>
        </div>
        <nav id="module-navigation" aria-label="Các phân hệ">
          {navigation.map(([key, label]) => (
            <a key={key} href={'#' + key} aria-label={label} title={label}
              onClick={() => setMenu(false)} aria-current={id === key ? 'page' : undefined}>
              {id === key && <m.i className="nav-selection" layoutId="navigation" transition={spring} />}
              <NavIcon name={key} /><span>{label}</span>
            </a>
          ))}
        </nav>
        <button className="icon-button fold" aria-label={collapsed ? 'Mở rộng menu' : 'Thu gọn menu'}
          aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>
          <NavIcon name="fold" /><span>Thu gọn</span>
        </button>
      </aside>
      <main id="main-content" tabIndex={-1}>
        <div className="page-heading">
          <div>{!workspace && <span className="demo-label">Dữ liệu giả lập</span>}<h1>{title}</h1></div>
          {!workspace && <GlassLink className="button" href={id === 'live-control' ? '#portfolio' : '#live-control'}>
            <NavIcon name={id === 'live-control' ? 'portfolio' : 'live-control'} />
            {id === 'live-control' ? 'Danh mục' : 'Thử kịch bản'}
          </GlassLink>}
        </div>
        <m.div key={id} className="stack page-view" initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }}
          transition={{ duration: .22, ease: [.23, 1, .32, 1] }}>
          {content}
          {id === 'overview' && <SystemStatus />}
        </m.div>
      </main>
    </div>
  )
}
