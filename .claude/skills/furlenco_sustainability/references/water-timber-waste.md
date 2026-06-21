# Water, Timber & Waste Diversion Reference
## Source: WWF, FAO, WRI Aqueduct, FIRA (Furniture Industry Research Association), Rainforest Alliance

---

## 💧 Water Embedded in Furniture Production (Litres per Unit)

### By Material — Water Intensity

| Material | Litres / kg | Source |
|---|---|---|
| Cotton fabric (upholstery) | 10,000 | WWF / Textile Exchange (incl. growing + dyeing) |
| Polyester fabric | 70 | Textile Exchange 2022 |
| Blended fabric (60/40) | 6,070 | Weighted average |
| Solid wood (dried, finished) | 80 | FAO 2021 |
| MDF / particle board | 110 | FIRA 2020 |
| Polyurethane foam | 25 | PlasticsEurope |
| Steel (virgin) | 28 | World Steel Assoc |
| Tempered glass | 4 | Glass Alliance |
| Lacquer/paint | 120 | Ecoinvent |

### By SKU — Total Embedded Water (Litres per Unit)

| SKU | Litres embedded | Key driver |
|---|---|---|
| 3-seater sofa | 68,500 | Cotton upholstery (~5 kg) dominates |
| 2-seater sofa | 47,300 | Same |
| 1-seater / armchair | 25,000 | Same |
| King bed frame | 9,200 | Wood + MDF |
| Queen bed frame | 7,100 | Same |
| Mattress (king) | 12,000 | Foam + fabric ticking |
| Wardrobe (3-door) | 11,500 | MDF + some fabric lining |
| Study/work desk | 4,800 | Engineered wood dominant |
| Dining table (6-seater) | 5,100 | Solid wood + glass |
| Dining chair | 3,600 | Wood + fabric seat |
| Bookshelf | 5,200 | MDF |
| TV unit | 5,800 | MDF |

**Key Principle:** Every rental cycle that extends a unit's life = 1 full unit's embedded water saved  
**Formula:** `Water Saved (L) = Embedded Water (L/unit) × (N rental cycles − 1) / N`

---

## 🌳 Timber & Forest Impact

### Wood Volume per Furniture Category

| SKU | Solid Wood Used (kg) | Board Feet Equiv. | Trees Equiv. (pine/rubber) |
|---|---|---|---|
| 3-seater sofa frame | 22 | 37 | 0.12 |
| 2-seater sofa frame | 15 | 25 | 0.08 |
| King bed frame | 56 | 94 | 0.31 |
| Queen bed frame | 44 | 74 | 0.24 |
| Dining table (6-seater) | 31 | 52 | 0.17 |
| Wardrobe (3-door MDF equiv.) | 65 kg MDF | 109 | 0.22 (pulpwood equiv.) |
| Bookshelf | 28 | 47 | 0.15 |
| TV unit | 32 | 54 | 0.17 |
| Study desk | 24 | 40 | 0.13 |
| Coffee table | 11 | 18 | 0.06 |

### Tree Equivalents — Reference

| Wood Type | kg per Average Tree | Notes |
|---|---|---|
| Teak | 180 | Slow growth, 25-year cycle |
| Rubberwood | 90 | 25-30 year productive life |
| Pine | 80 | Fast growth, 15-year cycle |
| MDF (pulpwood equivalent) | 120 | Mixed species, plantation |
| Engineered wood / plywood | 100 | Plantation mix |

**Formula:**  
`Trees Saved = (Solid Wood kg / Tree Weight kg) × (Rental Cycles − 1)`

**Fleet-Level Formula:**  
`Total Trees Saved = Σ (units_in_fleet_by_SKU × trees_per_SKU × avg_rental_cycles)`

---

## ♻️ Waste Diversion from Landfill

### Furniture End-of-Life Weight — India Context

In India, furniture that reaches end-of-life is typically:
- 30% recycled (metal scrapped, wood re-milled)
- 20% donated / resold
- 50% sent to landfill or informally disposed

**Furlenco circular model target:**
- 60% refurbished back into fleet
- 20% donated (NGO partnerships)
- 15% components recycled
- 5% disposal (true end-of-life)

### Waste Diverted per Rental Cycle Extension

| Activity | kg Waste Diverted | Notes |
|---|---|---|
| 1 refurbishment (sofa) | 55 | Full unit weight kept out of landfill |
| 1 refurbishment (bed) | 70 | Full unit |
| 1 refurbishment (wardrobe) | 90 | Full unit |
| Fabric reuse (sofa) | 5 | Reusing existing cover instead of new |
| Metal component reuse | 3 | Legs, frames, hardware |
| NGO donation (sofa) | 55 | 100% landfill diversion |

### Packaging Waste Avoided (vs. Retail)

Retail furniture delivery uses ~3× more packaging than Furlenco's reusable blanket-wrap system:

| Packaging Type | Retail (kg/unit) | Furlenco (kg/unit) | Saved |
|---|---|---|---|
| Cardboard boxes | 2.5 | 0.3 | 2.2 kg |
| Foam wrap | 0.8 | 0 | 0.8 kg |
| Plastic stretch wrap | 0.4 | 0.1 | 0.3 kg |
| **Total per delivery** | **3.7** | **0.4** | **3.3 kg** |

---

## 🔁 Lifecycle Extension Impact Model

### Rental Cycles vs. Single Purchase

A key metric: each additional rental cycle on the same unit **avoids 100% of new manufacturing emissions**.

| Rental Cycles | CO₂ Avoided vs. Buy-New | Water Avoided | Waste Avoided |
|---|---|---|---|
| 1 (baseline — buy new equivalent) | 0% | 0% | 0% |
| 2 cycles | 50% of mfg CO₂ | 50% water | 50% waste |
| 3 cycles | 67% | 67% | 67% |
| 4 cycles | 75% | 75% | 75% |
| 5 cycles | 80% | 80% | 80% |

**Formula:**  
`% Impact Avoided = (N − 1) / N × 100`  
where N = number of rental cycles the unit completes

### Average Furlenco Fleet Assumptions (use unless actual data available)
- Average rental tenure per customer: 18 months
- Average items per subscription: 8 SKUs
- Average rental cycles per unit before retirement: 2.8
- Average refurbishments per unit lifetime: 1.4
- Fleet size: 150,000+ active subscriptions
