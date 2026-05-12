export const ROOMS = [
  {
    id: 'living',
    label: 'Living Room',
    icon: '🛋️',
    items: [
      { id: 'sofa_3seater', name: '3-Seater Sofa', icon: '🛋️', co2e: 197.4, water: 1250, trees: 0.8, weight: 45 },
      { id: 'sofa_2seater', name: '2-Seater Sofa', icon: '🪑', co2e: 148.0, water: 940, trees: 0.6, weight: 35 },
      { id: 'coffee_table', name: 'Coffee Table', icon: '☕', co2e: 42.5, water: 320, trees: 0.3, weight: 18 },
      { id: 'tv_unit', name: 'TV Unit', icon: '📺', co2e: 68.0, water: 480, trees: 0.4, weight: 28 },
      { id: 'bookshelf', name: 'Bookshelf', icon: '📚', co2e: 55.0, water: 400, trees: 0.5, weight: 22 },
    ]
  },
  {
    id: 'bedroom',
    label: 'Bedroom',
    icon: '🛏️',
    items: [
      { id: 'bed_queen', name: 'Queen Bed', icon: '🛏️', co2e: 213.0, water: 1680, trees: 1.1, weight: 80 },
      { id: 'bed_king', name: 'King Bed', icon: '🛏️', co2e: 256.0, water: 1950, trees: 1.3, weight: 95 },
      { id: 'wardrobe_2door', name: '2-Door Wardrobe', icon: '🚪', co2e: 168.0, water: 1100, trees: 0.9, weight: 60 },
      { id: 'wardrobe_3door', name: '3-Door Wardrobe', icon: '🚪', co2e: 210.0, water: 1400, trees: 1.1, weight: 75 },
      { id: 'dresser', name: 'Dresser', icon: '🪞', co2e: 85.0, water: 620, trees: 0.5, weight: 32 },
      { id: 'bedside_table', name: 'Bedside Table', icon: '🕯️', co2e: 35.0, water: 260, trees: 0.2, weight: 14 },
    ]
  },
  {
    id: 'dining',
    label: 'Dining',
    icon: '🍽️',
    items: [
      { id: 'dining_table_4', name: '4-Seater Dining Table', icon: '🍽️', co2e: 128.0, water: 900, trees: 0.7, weight: 48 },
      { id: 'dining_table_6', name: '6-Seater Dining Table', icon: '🍽️', co2e: 172.0, water: 1200, trees: 0.9, weight: 64 },
      { id: 'dining_chair', name: 'Dining Chair', icon: '🪑', co2e: 38.0, water: 280, trees: 0.2, weight: 12 },
    ]
  },
  {
    id: 'work',
    label: 'Work',
    icon: '💼',
    items: [
      { id: 'study_desk', name: 'Study Desk', icon: '🖥️', co2e: 72.0, water: 530, trees: 0.4, weight: 26 },
      { id: 'office_chair', name: 'Office Chair', icon: '💺', co2e: 62.0, water: 450, trees: 0.3, weight: 20 },
    ]
  },
  {
    id: 'kids',
    label: 'Kids',
    icon: '🧒',
    items: [
      { id: 'kids_bed', name: "Kid's Bed", icon: '🛏️', co2e: 120.0, water: 850, trees: 0.6, weight: 40 },
      { id: 'kids_desk', name: "Kid's Desk", icon: '✏️', co2e: 55.0, water: 400, trees: 0.3, weight: 18 },
    ]
  },
  {
    id: 'appliances',
    label: 'Appliances',
    icon: '⚡',
    items: [
      { id: 'washing_machine', name: 'Washing Machine', icon: '🫧', co2e: 310.0, water: 800, trees: 0.0, weight: 65 },
      { id: 'refrigerator', name: 'Refrigerator', icon: '🧊', co2e: 420.0, water: 600, trees: 0.0, weight: 70 },
      { id: 'air_conditioner', name: 'Air Conditioner', icon: '❄️', co2e: 520.0, water: 400, trees: 0.0, weight: 35 },
      { id: 'microwave', name: 'Microwave', icon: '📡', co2e: 95.0, water: 200, trees: 0.0, weight: 14 },
    ]
  },
]

export const ALL_SKUS = ROOMS.flatMap(r => r.items).reduce((acc, item) => {
  acc[item.id] = item
  return acc
}, {})

export const DELIVERY_CO2 = 8.5

export function calculateImpact(selectedItems, reuseRate) {
  const amortFactor = 1 - (1 / reuseRate)
  let totalCo2 = 0, totalWater = 0, totalTrees = 0, totalWaste = 0
  const perItem = []

  for (const [skuId, qty] of Object.entries(selectedItems)) {
    if (qty <= 0) continue
    const sku = ALL_SKUS[skuId]
    if (!sku) continue
    const co2 = sku.co2e * qty * amortFactor
    const water = sku.water * qty * amortFactor
    const trees = sku.trees * qty * amortFactor
    const waste = sku.weight * qty * 0.45
    perItem.push({ ...sku, qty, co2_avoided_kg: Math.round(co2 * 10) / 10, water_saved_liters: Math.round(water), trees_saved: Math.round(trees * 100) / 100, waste_diverted_kg: Math.round(waste * 10) / 10 })
    totalCo2 += co2
    totalWater += water
    totalTrees += trees
    totalWaste += waste
  }

  totalCo2 -= DELIVERY_CO2

  return {
    co2_avoided_kg: Math.round(totalCo2 * 10) / 10,
    water_saved_liters: Math.round(totalWater),
    trees_saved: Math.round(totalTrees * 100) / 100,
    waste_diverted_kg: Math.round(totalWaste * 10) / 10,
    per_item: perItem,
    amort_factor: Math.round(amortFactor * 10000) / 10000,
  }
}
