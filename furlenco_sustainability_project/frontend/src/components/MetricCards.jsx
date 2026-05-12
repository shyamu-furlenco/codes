import React, { useEffect, useRef, useState } from 'react'

function AnimatedNumber({ value, decimals = 0 }) {
  const [display, setDisplay] = useState(0)
  const ref = useRef(null)

  useEffect(() => {
    const start = display
    const end = value
    const duration = 800
    const startTime = performance.now()

    const tick = (now) => {
      const elapsed = now - startTime
      const progress = Math.min(elapsed / duration, 1)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplay(start + (end - start) * eased)
      if (progress < 1) ref.current = requestAnimationFrame(tick)
    }

    ref.current = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(ref.current)
  }, [value])

  return <span>{display.toFixed(decimals)}</span>
}

const METRICS = [
  {
    key: 'co2_avoided_kg',
    icon: '🌍',
    label: 'CO₂ Avoided',
    unit: 'kg',
    color: '#069BAA',
    bg: '#e8f7f8',
    equiv: (v) => `≈ ${Math.round(v * 4.5)} km not driven`,
    decimals: 1,
  },
  {
    key: 'water_saved_liters',
    icon: '💧',
    label: 'Water Saved',
    unit: 'L',
    color: '#2196F3',
    bg: '#e3f2fd',
    equiv: (v) => `≈ ${Math.round(v / 200)} bathtubs`,
    decimals: 0,
  },
  {
    key: 'trees_saved',
    icon: '🌳',
    label: 'Trees Saved',
    unit: '',
    color: '#4CAF50',
    bg: '#e8f5e9',
    equiv: (v) => `${v >= 1 ? Math.floor(v) + ' full trees' : Math.round(v * 100) + '% of a tree'}`,
    decimals: 2,
  },
  {
    key: 'waste_diverted_kg',
    icon: '♻️',
    label: 'Waste Diverted',
    unit: 'kg',
    color: '#6c2eb9',
    bg: '#f3e5f5',
    equiv: (v) => `≈ ${Math.round(v / 0.5)} trash bags`,
    decimals: 1,
  },
]

export default function MetricCards({ result }) {
  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
      gap: 20,
      margin: '40px 0',
    }}>
      {METRICS.map(m => {
        const value = result[m.key] || 0
        return (
          <div key={m.key} style={{
            background: '#fff', borderRadius: 16, padding: 28,
            boxShadow: '0 4px 20px rgba(0,0,0,0.07)',
            borderTop: `4px solid ${m.color}`,
          }}>
            <div style={{ fontSize: 36, marginBottom: 12 }}>{m.icon}</div>
            <div style={{ fontSize: 13, color: '#999', fontWeight: 500, marginBottom: 4, textTransform: 'uppercase', letterSpacing: 0.5 }}>
              {m.label}
            </div>
            <div style={{ fontSize: 36, fontWeight: 800, color: m.color, lineHeight: 1.1 }}>
              <AnimatedNumber value={value} decimals={m.decimals} />{m.unit && <span style={{ fontSize: 20, marginLeft: 4 }}>{m.unit}</span>}
            </div>
            <div style={{ marginTop: 10, fontSize: 13, color: '#888', background: m.bg, borderRadius: 8, padding: '6px 12px', display: 'inline-block' }}>
              {m.equiv(value)}
            </div>
          </div>
        )
      })}
    </div>
  )
}
