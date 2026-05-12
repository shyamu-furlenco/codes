import React from 'react'

export default function HeroSection() {
  return (
    <div style={{
      background: 'linear-gradient(135deg, #1a1a2e 0%, #16213e 60%, #0f3460 100%)',
      padding: '80px 24px 60px',
      textAlign: 'center',
      position: 'relative',
      overflow: 'hidden',
    }}>
      {/* decorative circles */}
      <div style={{ position: 'absolute', top: -60, right: -60, width: 300, height: 300, borderRadius: '50%', background: 'rgba(6,155,170,0.08)' }} />
      <div style={{ position: 'absolute', bottom: -80, left: -40, width: 250, height: 250, borderRadius: '50%', background: 'rgba(108,46,185,0.08)' }} />

      <div style={{ position: 'relative', maxWidth: 800, margin: '0 auto' }}>
        <div style={{
          display: 'inline-block', background: 'rgba(6,155,170,0.15)', border: '1px solid rgba(6,155,170,0.3)',
          borderRadius: 50, padding: '6px 20px', marginBottom: 24,
          color: '#069BAA', fontSize: 13, fontWeight: 600, letterSpacing: 1,
        }}>
          🌿 SUSTAINABILITY IMPACT CALCULATOR
        </div>

        <h1 style={{
          color: '#fff', fontSize: 'clamp(32px, 5vw, 56px)', fontWeight: 800,
          lineHeight: 1.2, marginBottom: 20,
        }}>
          Renting is the <span style={{ color: '#069BAA' }}>sustainable</span> choice
        </h1>

        <p style={{
          color: 'rgba(255,255,255,0.7)', fontSize: 18, lineHeight: 1.7,
          maxWidth: 580, margin: '0 auto 40px',
        }}>
          See the real environmental impact of choosing Furlenco over buying new furniture.
          Every rental saves resources — calculate yours below.
        </p>

        <div style={{ display: 'flex', justifyContent: 'center', gap: 40, flexWrap: 'wrap' }}>
          {[
            { value: '150K+', label: 'Active Subscribers' },
            { value: '22+', label: 'Cities' },
            { value: '2.8×', label: 'Avg Fleet Reuse' },
          ].map(({ value, label }) => (
            <div key={label} style={{ textAlign: 'center' }}>
              <div style={{ color: '#069BAA', fontSize: 28, fontWeight: 800 }}>{value}</div>
              <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: 13 }}>{label}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
