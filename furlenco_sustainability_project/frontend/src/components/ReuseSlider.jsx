import React from 'react'

export default function ReuseSlider({ reuseRate, setReuseRate, compact = false }) {
  return (
    <div style={{
      background: '#fff', borderRadius: 16, padding: compact ? 24 : 32,
      boxShadow: '0 2px 16px rgba(0,0,0,0.07)', marginTop: compact ? 0 : 40,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 20, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h3 style={{ fontSize: compact ? 18 : 22, fontWeight: 700, color: '#1a1a2e', marginBottom: 4 }}>
            Furlenco Fleet Reuse Rate
          </h3>
          <p style={{ color: '#888', fontSize: 14 }}>
            How many customers share each piece of furniture over its lifetime
          </p>
        </div>
        <div style={{
          background: 'linear-gradient(135deg, #069BAA, #6c2eb9)',
          borderRadius: 12, padding: '8px 20px', color: '#fff',
          fontWeight: 800, fontSize: compact ? 28 : 36,
        }}>
          {reuseRate.toFixed(1)}×
        </div>
      </div>

      <input
        type="range"
        min={1.5} max={5.0} step={0.1}
        value={reuseRate}
        onChange={e => setReuseRate(parseFloat(e.target.value))}
        style={{
          width: '100%', height: 8, appearance: 'none',
          background: `linear-gradient(to right, #069BAA ${((reuseRate - 1.5) / 3.5) * 100}%, #e0e0e0 ${((reuseRate - 1.5) / 3.5) * 100}%)`,
          borderRadius: 4, outline: 'none', cursor: 'pointer',
        }}
      />
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8, color: '#aaa', fontSize: 13 }}>
        <span>1.5× (low reuse)</span>
        <span>3.0× (average)</span>
        <span>5.0× (high reuse)</span>
      </div>
    </div>
  )
}
