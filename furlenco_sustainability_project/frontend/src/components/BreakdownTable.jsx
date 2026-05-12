import React from 'react'

export default function BreakdownTable({ items }) {
  if (!items || items.length === 0) return null
  return (
    <div style={{ background: '#fff', borderRadius: 16, overflow: 'hidden', boxShadow: '0 2px 16px rgba(0,0,0,0.07)', margin: '40px 0' }}>
      <div style={{ padding: '24px 28px', borderBottom: '1px solid #f0f0f0' }}>
        <h3 style={{ fontSize: 20, fontWeight: 700, color: '#1a1a2e' }}>Per-Item Breakdown</h3>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ background: '#f7f7f7' }}>
              {['Item', 'Qty', 'CO₂ Avoided (kg)', 'Water Saved (L)', 'Trees Saved', 'Waste Diverted (kg)'].map(h => (
                <th key={h} style={{ padding: '14px 20px', textAlign: 'left', fontSize: 13, color: '#888', fontWeight: 600, whiteSpace: 'nowrap' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item, i) => (
              <tr key={item.sku_id || item.id} style={{ background: i % 2 === 0 ? '#fff' : '#fafafa', borderTop: '1px solid #f0f0f0' }}>
                <td style={{ padding: '14px 20px', fontWeight: 600, color: '#1a1a2e' }}>
                  {item.icon} {item.name}
                </td>
                <td style={{ padding: '14px 20px', color: '#666' }}>{item.qty}</td>
                <td style={{ padding: '14px 20px', color: '#069BAA', fontWeight: 600 }}>{item.co2_avoided_kg}</td>
                <td style={{ padding: '14px 20px', color: '#2196F3', fontWeight: 600 }}>{item.water_saved_liters}</td>
                <td style={{ padding: '14px 20px', color: '#4CAF50', fontWeight: 600 }}>{item.trees_saved}</td>
                <td style={{ padding: '14px 20px', color: '#6c2eb9', fontWeight: 600 }}>{item.waste_diverted_kg}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
