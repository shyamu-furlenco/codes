import React, { useMemo } from 'react'
import { calculateImpact } from '../data/skus.js'
import MetricCards from './MetricCards.jsx'
import BreakdownTable from './BreakdownTable.jsx'
import TimelineChart from './TimelineChart.jsx'
import ReuseSlider from './ReuseSlider.jsx'

export default function ImpactStory({ selectedItems, reuseRate, setReuseRate }) {
  const result = useMemo(
    () => calculateImpact(selectedItems, reuseRate),
    [selectedItems, reuseRate]
  )

  const kmEquiv = Math.round(result.co2_avoided_kg * 4.5)

  return (
    <div style={{ marginTop: 60 }}>
      {/* Headline */}
      <div style={{
        background: 'linear-gradient(135deg, #1a1a2e, #0f3460)',
        borderRadius: 20, padding: '48px 40px', textAlign: 'center', marginBottom: 8,
        position: 'relative', overflow: 'hidden',
      }}>
        <div style={{ position: 'absolute', top: -40, right: -40, width: 200, height: 200, borderRadius: '50%', background: 'rgba(6,155,170,0.08)' }} />
        <div style={{ position: 'absolute', bottom: -60, left: -30, width: 180, height: 180, borderRadius: '50%', background: 'rgba(108,46,185,0.1)' }} />
        <p style={{ color: 'rgba(255,255,255,0.7)', fontSize: 16, marginBottom: 12 }}>
          By renting instead of buying, you've avoided the equivalent of driving
        </p>
        <div style={{ color: '#069BAA', fontSize: 'clamp(48px, 8vw, 80px)', fontWeight: 800, lineHeight: 1 }}>
          {kmEquiv.toLocaleString()} km
        </div>
        <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: 15, marginTop: 12 }}>
          That's {Math.round(kmEquiv / 2042)} trips Delhi → Mumbai 🚗
        </p>
      </div>

      {/* 4 metric cards */}
      <MetricCards result={result} />

      {/* Live reuse slider */}
      <div style={{ marginBottom: 8 }}>
        <h3 style={{ fontSize: 20, fontWeight: 700, color: '#1a1a2e', marginBottom: 16 }}>
          See how reuse rate changes your impact
        </h3>
        <ReuseSlider reuseRate={reuseRate} setReuseRate={setReuseRate} compact />
      </div>

      {/* Per-item table */}
      <BreakdownTable items={result.per_item} />

      {/* Timeline chart */}
      <TimelineChart result={result} />

      {/* Footer note */}
      <div style={{
        background: '#fff', borderRadius: 12, padding: '16px 24px',
        boxShadow: '0 2px 12px rgba(0,0,0,0.05)', textAlign: 'center',
        color: '#aaa', fontSize: 13, marginTop: 24,
      }}>
        💡 Calculations based on lifecycle analysis data. CO₂ equivalency uses India average car emissions (221g/km).
        Amortization factor = 1 − (1 ÷ reuse rate). Delivery offset: 8.5 kg CO₂.
      </div>
    </div>
  )
}
