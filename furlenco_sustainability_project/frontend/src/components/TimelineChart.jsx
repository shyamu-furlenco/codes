import React, { useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

const METRICS_LIST = [
  { key: 'co2', label: 'CO₂ Avoided (kg)', color: '#069BAA' },
  { key: 'water', label: 'Water Saved (L)', color: '#2196F3' },
  { key: 'trees', label: 'Trees Saved', color: '#4CAF50' },
  { key: 'waste', label: 'Waste Diverted (kg)', color: '#6c2eb9' },
]

export default function TimelineChart({ result }) {
  const [activeMetric, setActiveMetric] = useState('co2')

  const monthlyRates = {
    co2: result.co2_avoided_kg / 12,
    water: result.water_saved_liters / 12,
    trees: result.trees_saved / 12,
    waste: result.waste_diverted_kg / 12,
  }

  const months = Array.from({ length: 18 }, (_, i) => {
    const d = new Date()
    d.setMonth(d.getMonth() + i)
    return {
      month: d.toLocaleDateString('en-IN', { month: 'short', year: '2-digit' }),
      value: Math.round(monthlyRates[activeMetric] * (i + 1) * 10) / 10,
    }
  })

  const metric = METRICS_LIST.find(m => m.key === activeMetric)

  return (
    <div style={{ background: '#fff', borderRadius: 16, padding: 28, boxShadow: '0 2px 16px rgba(0,0,0,0.07)', margin: '40px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h3 style={{ fontSize: 20, fontWeight: 700, color: '#1a1a2e', marginBottom: 4 }}>Your Impact Grows Every Month</h3>
          <p style={{ color: '#888', fontSize: 14 }}>Cumulative savings over 18 months of renting</p>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {METRICS_LIST.map(m => (
            <button
              key={m.key}
              onClick={() => setActiveMetric(m.key)}
              style={{
                padding: '6px 14px', borderRadius: 50, border: 'none',
                background: activeMetric === m.key ? m.color : '#f0f0f0',
                color: activeMetric === m.key ? '#fff' : '#666',
                fontFamily: 'Poppins', fontWeight: 600, fontSize: 12,
                cursor: 'pointer',
              }}
            >
              {m.label.split(' (')[0]}
            </button>
          ))}
        </div>
      </div>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={months}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#aaa' }} />
          <YAxis tick={{ fontSize: 12, fill: '#aaa' }} />
          <Tooltip
            contentStyle={{ borderRadius: 12, border: 'none', boxShadow: '0 4px 20px rgba(0,0,0,0.1)', fontFamily: 'Poppins' }}
            labelStyle={{ fontWeight: 700, color: '#1a1a2e' }}
          />
          <Line
            type="monotone" dataKey="value" stroke={metric.color}
            strokeWidth={3} dot={{ fill: metric.color, r: 4 }}
            activeDot={{ r: 6, stroke: metric.color }}
            name={metric.label}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
