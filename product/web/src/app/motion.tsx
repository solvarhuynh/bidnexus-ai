import { useEffect, useId } from 'react'
import { useReducedMotion, useSpring, useTransform } from 'motion/react'
import * as m from 'motion/react-m'
import { formatNumber } from './ui'

export const spring = { type: 'spring', stiffness: 420, damping: 34 } as const

export function AnimatedNumber({ value, decimals = 0 }: { value: number; decimals?: number }) {
  const reduced = useReducedMotion()
  const current = useSpring(reduced ? value : 0, { stiffness: 125, damping: 25 })
  const display = useTransform(current, number => formatNumber(Number(number.toFixed(Number.isInteger(value) ? 0 : decimals))))
  useEffect(() => {
    if (reduced) current.jump(value)
    else current.set(value)
  }, [value, reduced, current])
  return <span className="animated-number"><span className="sr-only">{formatNumber(value)}</span>
    <m.span aria-hidden="true">{display}</m.span>
  </span>
}

export function SegmentedControl({ label, options, value, onChange }: {
  label: string
  options: readonly string[]
  value: number
  onChange: (value: number) => void
}) {
  const id = useId()
  return <div className="switcher" role="group" aria-label={label}>
    {options.map((option, index) => <button key={option} type="button" aria-pressed={value === index}
      onClick={() => onChange(index)}>
      {value === index && <m.span className="switcher-thumb" layoutId={id} transition={spring} />}
      <span>{option}</span>
    </button>)}
  </div>
}
