import React, { useState, useMemo } from 'react'
import HeroSection from './components/HeroSection.jsx'
import RoomSelector from './components/RoomSelector.jsx'
import ReuseSlider from './components/ReuseSlider.jsx'
import ImpactStory from './components/ImpactStory.jsx'

export default function App() {
  const [selectedItems, setSelectedItems] = useState({})
  const [reuseRate, setReuseRate] = useState(2.8)
  const [showResults, setShowResults] = useState(false)

  const totalSelected = Object.values(selectedItems).reduce((a, b) => a + b, 0)

  const handleCalculate = () => {
    if (totalSelected > 0) setShowResults(true)
  }

  return (
    <div style={{ minHeight: '100vh', background: '#f7f7f7' }}>
      <HeroSection />
      <div style={{ maxWidth: 1200, margin: '0 auto', padding: '0 24px 80px' }}>
        <RoomSelector selectedItems={selectedItems} setSelectedItems={setSelectedItems} />

        <ReuseSlider reuseRate={reuseRate} setReuseRate={setReuseRate} />

        {totalSelected > 0 && !showResults && (
          <div style={{ textAlign: 'center', margin: '40px 0' }}>
            <div style={{
              display: 'inline-flex', alignItems: 'center', gap: 12,
              background: '#e8f7f8', borderRadius: 12, padding: '12px 24px',
              marginBottom: 24, color: '#069BAA', fontWeight: 500
            }}>
              <span>🛋️</span>
              <span>{totalSelected} item{totalSelected > 1 ? 's' : ''} selected</span>
            </div>
            <br />
            <button
              onClick={handleCalculate}
              style={{
                background: '#069BAA', color: '#fff', border: 'none',
                borderRadius: 50, padding: '16px 48px', fontSize: 18,
                fontWeight: 700, cursor: 'pointer', fontFamily: 'Poppins',
                boxShadow: '0 4px 20px rgba(6,155,170,0.3)',
                transition: 'transform 0.2s, box-shadow 0.2s',
              }}
              onMouseOver={e => { e.target.style.transform = 'translateY(-2px)'; e.target.style.boxShadow = '0 8px 30px rgba(6,155,170,0.4)' }}
              onMouseOut={e => { e.target.style.transform = 'none'; e.target.style.boxShadow = '0 4px 20px rgba(6,155,170,0.3)' }}
            >
              Calculate My Impact ✨
            </button>
          </div>
        )}

        {showResults && (
          <ImpactStory
            selectedItems={selectedItems}
            reuseRate={reuseRate}
            setReuseRate={setReuseRate}
          />
        )}
      </div>
    </div>
  )
}
