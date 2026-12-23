import { useEffect, useRef, useState } from 'react'
import * as m from 'motion/react-m'
import { GlassSurface } from './glass'
import { spring } from './motion'
import { NavIcon } from './NavIcon'

const pinKey = 'bidnexus-sidebar-pinned'

function readPin() {
  try { return localStorage.getItem(pinKey) === '1' } catch { return false }
}

export type NavGroup = { title: string; items: readonly (readonly [string, string])[] }

// The rail widens over the page on hover or keyboard focus (CSS); pinning reserves its full width.
export function Sidebar({ groups, current }: { groups: readonly NavGroup[]; current: string }) {
  const [pinned, setPinned] = useState(readPin)
  const [menu, setMenu] = useState(false)
  const root = useRef<HTMLElement>(null)
  const menuButton = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!menu) return
    function onKey(event: KeyboardEvent) {
      if (event.key !== 'Escape') return
      setMenu(false)
      menuButton.current?.focus()
    }
    function onPointer(event: PointerEvent) {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setMenu(false)
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('pointerdown', onPointer)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('pointerdown', onPointer)
    }
  }, [menu])

  function togglePin() {
    const next = !pinned
    setPinned(next)
    try { localStorage.setItem(pinKey, next ? '1' : '0') } catch { /* Preference lasts for this visit only. */ }
  }

  return <div className="sidebar-slot" data-pinned={pinned}>
    <aside ref={root} className="sidebar" data-menu={menu}>
      <GlassSurface />
      <div className="brand-row">
        <a className="brand" href="#workspace" aria-label="BidNexus AI" onClick={() => setMenu(false)}>
          <img src="/favicon.svg" alt="" width="34" height="34" />
          <span className="rail-label">BidNexus AI</span>
        </a>
        <button ref={menuButton} type="button" className="icon-button mobile-menu" aria-label="Menu" aria-expanded={menu}
          aria-controls="module-navigation" onClick={() => setMenu(!menu)}><NavIcon name={menu ? 'close' : 'menu'} /></button>
      </div>
      <nav id="module-navigation" aria-label="Các phân hệ">
        {groups.map(group => <div className="nav-group" key={group.title}>
          <p className="nav-title"><span className="rail-label">{group.title}</span></p>
          {group.items.map(([key, label]) => <a key={key} href={'#' + key} aria-label={label}
            onClick={() => setMenu(false)} aria-current={current === key ? 'page' : undefined}>
            {current === key && <m.i className="nav-selection" layoutId="navigation" transition={spring} />}
            <NavIcon name={key} /><span className="rail-label">{label}</span>
          </a>)}
        </div>)}
      </nav>
      <button type="button" className="icon-button fold" aria-label="Ghim menu" aria-pressed={pinned} onClick={togglePin}>
        <NavIcon name="fold" /><span className="rail-label">{pinned ? 'Bỏ ghim' : 'Ghim menu'}</span>
      </button>
    </aside>
  </div>
}
