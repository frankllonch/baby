import { motion } from 'framer-motion'

interface Props {
  value: number
  max?: number
  label: string
  unit?: string
  size?: number
}

export default function AnalogGauge({ value, max = 100, label, unit = '%', size = 156 }: Props) {
  const pct = Math.min(1, Math.max(0, value / max))
  const START = -220
  const SWEEP = 260
  const r = size / 2
  const trackR = r * 0.72

  const toRad = (d: number) => (d * Math.PI) / 180
  const pt = (angle: number, radius: number) => ({
    x: r + radius * Math.cos(toRad(angle)),
    y: r + radius * Math.sin(toRad(angle)),
  })

  const arc = (from: number, to: number, large: boolean) => {
    const s = pt(from, trackR)
    const e = pt(to, trackR)
    return `M ${s.x} ${s.y} A ${trackR} ${trackR} 0 ${large ? 1 : 0} 1 ${e.x} ${e.y}`
  }

  const filled = pct * SWEEP
  const filledLarge = filled > 180
  const needleAngle = START + filled
  const needle = pt(needleAngle, trackR * 0.88)

  const strokeColor = pct > 0.85 ? '#ef4444' : pct > 0.65 ? '#f59e0b' : '#ffffff'
  const displayVal = value >= 10 ? value.toFixed(0) : value.toFixed(1)

  return (
    <div className="flex flex-col items-center gap-2">
      <svg width={size} height={size} className="overflow-visible">
        {/* Background track */}
        <path
          d={arc(START, START + SWEEP, true)}
          fill="none" stroke="#1c1c1c" strokeWidth={5} strokeLinecap="round"
        />

        {/* Filled track */}
        {pct > 0 && (
          <motion.path
            d={arc(START, START + filled, filledLarge)}
            fill="none"
            strokeWidth={5}
            strokeLinecap="round"
            initial={false}
            animate={{ stroke: strokeColor }}
            transition={{ duration: 0.4 }}
            style={{ stroke: strokeColor }}
          />
        )}

        {/* Tick marks */}
        {Array.from({ length: 11 }, (_, i) => {
          const a = START + (i / 10) * SWEEP
          const outer = r * 0.88
          const inner = r * (i % 5 === 0 ? 0.78 : 0.82)
          const p1 = pt(a, outer)
          const p2 = pt(a, inner)
          return (
            <line key={i} x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y}
              stroke="#2a2a2a" strokeWidth={i % 5 === 0 ? 2 : 1} />
          )
        })}

        {/* Needle */}
        <motion.line
          x1={r} y1={r}
          x2={needle.x} y2={needle.y}
          strokeWidth={1.5} strokeLinecap="round"
          initial={false}
          animate={{ x2: needle.x, y2: needle.y, stroke: strokeColor }}
          transition={{ type: 'spring', stiffness: 100, damping: 18 }}
          style={{ stroke: strokeColor }}
        />

        {/* Hub */}
        <circle cx={r} cy={r} r={4} fill="#141414" stroke={strokeColor} strokeWidth={1} />

        {/* Value */}
        <text
          x={r} y={r + r * 0.38}
          textAnchor="middle"
          fontSize={size * 0.115}
          fill="#ffffff"
          fontWeight={300}
          fontFamily="Inter, system-ui, sans-serif"
        >
          {displayVal}{unit}
        </text>
      </svg>
      <div className="baby-label">{label}</div>
    </div>
  )
}
