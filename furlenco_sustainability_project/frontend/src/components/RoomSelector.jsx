import React, { useState } from 'react'
import { ROOMS } from '../data/skus.js'

export default function RoomSelector({ selectedItems, setSelectedItems }) {
  const [activeRoom, setActiveRoom] = useState('living')

  const room = ROOMS.find(r => r.id === activeRoom)

  const updateQty = (itemId, delta) => {
    setSelectedItems(prev => {
      const cur = prev[itemId] || 0
      const next = Math.max(0, cur + delta)
      const updated = { ...prev }
      if (next === 0) delete updated[itemId]
      else updated[itemId] = next
      return updated
    })
  }

  return (
    <div style={{ marginTop: 60 }}>
      <h2 style={{ fontSize: 28, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>
        What are you renting?
      </h2>
      <p style={{ color: '#666', marginBottom: 32, fontSize: 16 }}>
        Select items from your rental — we'll calculate the environmental savings.
      </p>

      {/* Room tabs */}
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 32 }}>
        {ROOMS.map(r => (
          <button
            key={r.id}
            onClick={() => setActiveRoom(r.id)}
            style={{
              padding: '10px 20px', borderRadius: 50,
              border: activeRoom === r.id ? 'none' : '2px solid #e0e0e0',
              background: activeRoom === r.id ? '#069BAA' : '#fff',
              color: activeRoom === r.id ? '#fff' : '#666',
              fontFamily: 'Poppins', fontWeight: 600, fontSize: 14,
              cursor: 'pointer', transition: 'all 0.2s',
              display: 'flex', alignItems: 'center', gap: 6,
            }}
          >
            {r.icon} {r.label}
          </button>
        ))}
      </div>

      {/* Product grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
        gap: 16,
      }}>
        {room.items.map(item => {
          const qty = selectedItems[item.id] || 0
          const selected = qty > 0
          return (
            <div
              key={item.id}
              style={{
                background: '#fff',
                borderRadius: 16,
                padding: 20,
                border: selected ? '2px solid #069BAA' : '2px solid transparent',
                boxShadow: selected
                  ? '0 4px 20px rgba(6,155,170,0.15)'
                  : '0 2px 12px rgba(0,0,0,0.06)',
                transition: 'all 0.2s',
                position: 'relative',
                cursor: 'default',
              }}
            >
              {selected && (
                <div style={{
                  position: 'absolute', top: 12, right: 12,
                  background: '#069BAA', color: '#fff',
                  width: 22, height: 22, borderRadius: '50%',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 12, fontWeight: 700,
                }}>✓</div>
              )}
              <div style={{ fontSize: 36, marginBottom: 12 }}>{item.icon}</div>
              <div style={{ fontWeight: 600, fontSize: 14, color: '#1a1a2e', marginBottom: 4 }}>
                {item.name}
              </div>
              <div style={{ fontSize: 12, color: '#999', marginBottom: 16 }}>
                ~{item.co2e} kg CO₂e
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <button
                  onClick={() => updateQty(item.id, -1)}
                  disabled={qty === 0}
                  style={{
                    width: 32, height: 32, borderRadius: '50%',
                    border: '2px solid #e0e0e0', background: qty === 0 ? '#f5f5f5' : '#fff',
                    cursor: qty === 0 ? 'not-allowed' : 'pointer',
                    fontFamily: 'Poppins', fontSize: 18, fontWeight: 600,
                    color: qty === 0 ? '#ccc' : '#1a1a2e',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                  }}
                >−</button>
                <span style={{ fontWeight: 700, fontSize: 18, minWidth: 24, textAlign: 'center', color: '#1a1a2e' }}>
                  {qty}
                </span>
                <button
                  onClick={() => updateQty(item.id, 1)}
                  style={{
                    width: 32, height: 32, borderRadius: '50%',
                    border: 'none', background: '#069BAA',
                    cursor: 'pointer', fontFamily: 'Poppins', fontSize: 18, fontWeight: 600,
                    color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  }}
                >+</button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
