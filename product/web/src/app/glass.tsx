import { useEffect, useId, useRef } from 'react'
import type { PointerEvent, ReactNode } from 'react'
import { useMotionValue, useReducedMotion, useSpring, useTransform } from 'motion/react'
import type { MotionValue } from 'motion/react'
import * as m from 'motion/react-m'

// Motion values keep pointer feedback outside React's render loop.
export function useGlassPointer(distance = 12) {
  const reduced = useReducedMotion()
  const bounds = useRef<DOMRect | null>(null)
  const targetX = useMotionValue(0)
  const targetY = useMotionValue(0)
  const x = useSpring(targetX, { stiffness: 220, damping: 30 })
  const y = useSpring(targetY, { stiffness: 220, damping: 30 })

  useEffect(() => {
    if (reduced) {
      targetX.jump(0)
      targetY.jump(0)
      x.jump(0)
      y.jump(0)
    }
  }, [reduced, targetX, targetY, x, y])

  function reset() {
    bounds.current = null
    targetX.set(0)
    targetY.set(0)
  }

  return {
    x, y,
    pointer: {
      onPointerEnter(event: PointerEvent<HTMLElement>) {
        if (!reduced && event.pointerType === 'mouse') bounds.current = event.currentTarget.getBoundingClientRect()
      },
      onPointerMove(event: PointerEvent<HTMLElement>) {
        if (reduced || event.pointerType !== 'mouse' || !bounds.current) return
        const rect = bounds.current
        targetX.set(Math.max(-1, Math.min(1, (event.clientX - rect.left) / rect.width * 2 - 1)) * distance)
        targetY.set(Math.max(-1, Math.min(1, (event.clientY - rect.top) / rect.height * 2 - 1)) * distance)
      },
      onPointerLeave: reset,
      onPointerCancel: reset,
      onBlur: reset,
    },
  }
}

export function GlassLink({ href, children, className = '', label, title }: {
  href: string
  children: ReactNode
  className?: string
  label?: string
  title?: string
}) {
  const { x, y, pointer } = useGlassPointer(20)
  return <a href={href} className={'glass-link ' + className} aria-label={label} title={title} {...pointer}>
    <m.span className="glass-glint" aria-hidden="true" style={{ x, y }} />
    {children}
  </a>
}

// One shared displacement map bends whatever scrolls beneath a glass surface.
export function GlassFilter() {
  return <svg className="glass-defs" width="0" height="0" aria-hidden="true">
    <filter id="liquid-glass" x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency=".008 .012" numOctaves="1" seed="7" result="noise" />
      <feGaussianBlur in="noise" stdDeviation="3" result="map" />
      <feDisplacementMap in="SourceGraphic" in2="map" scale="46" xChannelSelector="R" yChannelSelector="G" />
    </filter>
  </svg>
}

// Place as the first child of a positioned, isolated element: refraction, tint, then a lit rim.
export function GlassSurface() {
  return <span className="glass-surface" aria-hidden="true">
    <i className="glass-refraction" /><i className="glass-tint" /><i className="glass-rim" />
  </span>
}

// Original vector artwork: a thick lens, its rim and caustics. No stock render or canvas loop.
export function LiquidArtwork({ x, y }: { x: MotionValue<number>; y: MotionValue<number> }) {
  const id = useId().replaceAll(':', '')
  const ref = (name: string) => `url(#${id}-${name})`
  const rotate = useTransform(x, [-10, 10], [-4, 4])
  return <div className="liquid-artwork" aria-hidden="true">
    <m.svg viewBox="0 0 400 400" fill="none" style={{ x, y, rotate }}>
      <defs>
        <linearGradient id={id + '-body'} x1="115" y1="55" x2="310" y2="345" gradientUnits="userSpaceOnUse">
          <stop stopColor="#f0fffc" stopOpacity=".8" /><stop offset=".14" stopColor="#d7fff4" stopOpacity=".08" />
          <stop offset=".48" stopColor="#91dad9" stopOpacity=".04" /><stop offset=".72" stopColor="#d4f5ed" stopOpacity=".16" />
          <stop offset=".9" stopColor="#d2ffe2" stopOpacity=".03" /><stop offset="1" stopColor="#e3fff4" stopOpacity=".8" />
        </linearGradient>
        <linearGradient id={id + '-rim'} x1="80" y1="80" x2="302" y2="350" gradientUnits="userSpaceOnUse">
          <stop stopColor="white" /><stop offset=".3" stopColor="#c8fff4" stopOpacity=".12" />
          <stop offset=".6" stopColor="#bfe4ef" stopOpacity=".7" /><stop offset=".78" stopColor="white" stopOpacity=".05" />
          <stop offset="1" stopColor="#f2ffdb" />
        </linearGradient>
        <radialGradient id={id + '-core'} cx="0" cy="0" r="1" gradientTransform="translate(250 230) rotate(125) scale(143 117)" gradientUnits="userSpaceOnUse">
          <stop stopColor="#8ac4b9" stopOpacity="0" /><stop offset=".65" stopColor="#071f23" stopOpacity=".25" />
          <stop offset=".88" stopColor="#c3f0e5" stopOpacity=".28" /><stop offset="1" stopColor="#e5ffdd" stopOpacity=".05" />
        </radialGradient>
        <linearGradient id={id + '-shine'} x1="119" y1="91" x2="270" y2="260" gradientUnits="userSpaceOnUse">
          <stop stopColor="white" stopOpacity=".94" /><stop offset="1" stopColor="#e4ffeb" stopOpacity="0" />
        </linearGradient>
        <filter id={id + '-soft'} x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" /></filter>
      </defs>
      <ellipse cx="230" cy="348" rx="110" ry="15" fill="#031d1b" opacity=".4" filter={ref('soft')} />
      <path d="M230 48C269 34 294 70 307 104C327 155 352 189 341 244C330 302 282 346 224 345C166 343 99 310 83 258C67 204 103 171 126 132C153 87 183 65 230 48Z"
        fill={ref('body')} stroke={ref('rim')} strokeWidth="2" />
      <path d="M234 64C271 53 286 89 298 120C316 165 339 195 327 244C315 295 275 332 225 330C173 329 115 300 100 252C85 207 121 176 141 140C164 101 195 77 234 64Z"
        fill={ref('core')} stroke={ref('rim')} strokeOpacity=".5" />
      <path d="M103 220C117 171 156 116 208 89C227 79 246 75 258 84" stroke={ref('shine')} strokeWidth="10" strokeLinecap="round" filter={ref('soft')} />
      <path d="M105 212C120 169 156 116 206 91C224 82 241 78 252 81" stroke={ref('shine')} strokeWidth="3" strokeLinecap="round" />
      <path d="M135 281C173 328 259 350 306 282" stroke={ref('rim')} strokeWidth="2" strokeLinecap="round" />
      <path d="M159 283C202 308 261 298 286 248" stroke="#d0f8f1" strokeOpacity=".24" strokeWidth="4" strokeLinecap="round" filter={ref('soft')} />
      <path d="M294 125C310 168 335 205 322 246" stroke="#d2efff" strokeOpacity=".55" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M301 132C317 175 338 210 324 247" stroke="#e2ccff" strokeOpacity=".3" strokeWidth="1" strokeLinecap="round" />
      <ellipse cx="245" cy="80" rx="8" ry="2" transform="rotate(-7 245 80)" fill="white" opacity=".95" />
      <ellipse cx="319" cy="74" rx="18" ry="23" transform="rotate(-28 319 74)" fill={ref('body')} stroke={ref('rim')} />
      <ellipse cx="81" cy="309" rx="10" ry="13" transform="rotate(30 81 309)" fill={ref('body')} stroke={ref('rim')} />
    </m.svg>
  </div>
}
