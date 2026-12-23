const paths: Record<string, string> = {
  fold: 'M3 4h18v16H3z M10 4v16 M16 9l-3 3 3 3',
  menu: 'M3 6h18M3 12h18M3 18h18',
  close: 'M5 5l14 14M5 19 19 5',
  arrow: 'M5 19 19 5M5 5h14v14',
  workspace: 'M4 7a2 2 0 0 1 2-2h4l2 2.5h6a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z M9 14l2.2 2.2L15.5 12',
  upload: 'M12 16V4 M7 9l5-5 5 5 M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  overview: 'M3 10 12 3l9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z',
  tenders: 'M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6',
  companies: 'M3 21h18 M5 21V7h9v14 M14 12h5v9 M8 10h3 M8 14h3 M8 18h3',
  consortium: 'M9 7h6 M9 17h6 M5 10v4 M19 10v4 M3 3h4v6H3z M17 3h4v6h-4z M3 15h4v6H3z M17 15h4v6h-4z',
  simulation: 'M3 12h4l3-8 4 16 3-8h4',
  portfolio: 'M3 8h18v13H3z M8 8V4h8v4 M3 13h18 M10 13v3h4v-3',
  risk: 'M4 20V10 M10 20V4 M16 20v-7 M3 20h18 M19 4v5 M19 12v.01',
  'live-control': 'M4 6h16 M4 12h16 M4 18h16 M8 3v6 M16 9v6 M10 15v6',
  execution: 'M5 3h14v18H5z M8 8h8 M8 12h8 M8 16h5',
}

export function NavIcon({ name }: { name: string }) {
  return <svg className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={paths[name] ?? paths.overview} />
  </svg>
}
