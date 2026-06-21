# Emission Factors Database
## Source: IPCC AR6, Ecoinvent 3.9, GHG Protocol, Bureau of Energy Efficiency (India), IEA 2023

---

## 🏭 Manufacturing — CO₂e per kg of Material Produced

| Material | kg CO₂e / kg | Source | Notes |
|---|---|---|---|
| Solid teak wood | 0.46 | Ecoinvent 3.9 | Includes forest ops, drying, transport |
| Solid pine / rubberwood | 0.31 | Ecoinvent 3.9 | Common sofa/bed frames |
| MDF (medium density fibreboard) | 0.55 | Ecoinvent 3.9 | High resin content |
| Engineered/plywood | 0.48 | Ecoinvent 3.9 | |
| Particle board | 0.39 | Ecoinvent 3.9 | Budget furniture |
| Steel (virgin) | 1.85 | World Steel Assoc 2023 | Legs, frames |
| Steel (recycled) | 0.43 | World Steel Assoc 2023 | |
| Aluminium (virgin) | 8.24 | IAI 2023 | |
| Aluminium (recycled) | 0.51 | IAI 2023 | |
| Cotton fabric (upholstery) | 5.50 | Textile Exchange 2022 | Includes dyeing |
| Polyester fabric | 3.80 | Textile Exchange 2022 | |
| Blended fabric (60/40 poly-cotton) | 4.40 | Textile Exchange 2022 | Weighted average |
| Polyurethane foam | 3.61 | PlasticsEurope 2022 | Sofa/mattress cushioning |
| Memory foam | 4.20 | PlasticsEurope 2022 | |
| Latex foam (natural) | 2.10 | Ecoinvent 3.9 | |
| Tempered glass | 1.35 | Glass Alliance Europe | Tabletops, cabinets |
| Polypropylene plastic | 1.85 | PlasticsEurope 2022 | Casters, hardware |
| Zinc alloy (die cast) | 3.86 | Ecoinvent 3.9 | Handles, fittings |
| Lacquer / paint coating | 3.20 | Ecoinvent 3.9 | Per kg of coating |
| Packaging (cardboard) | 0.94 | Ecoinvent 3.9 | Per kg |
| Packaging (foam wrap) | 2.80 | Ecoinvent 3.9 | Per kg |

---

## 🪑 Furniture SKU — Estimated Total Manufacturing CO₂e

These are Furlenco-calibrated estimates based on bill-of-materials (BOM) typical for each category.
Use as defaults. Override if actual BOM data is available.

| SKU Category | Typical Weight (kg) | Avg CO₂e (kg) | Material Mix Assumption |
|---|---|---|---|
| 3-seater sofa | 55 | 198 | 40% wood, 30% foam, 20% fabric, 10% steel/plastic |
| 2-seater sofa | 38 | 137 | Same mix |
| 1-seater / armchair | 20 | 72 | Same mix |
| King bed frame | 70 | 98 | 80% engineered wood, 15% steel, 5% misc |
| Queen bed frame | 55 | 77 | Same |
| Single bed frame | 35 | 49 | Same |
| Mattress (king) | 30 | 115 | 60% foam, 30% fabric, 10% steel spring |
| Mattress (queen) | 22 | 85 | Same |
| Wardrobe (3-door) | 90 | 110 | 85% MDF/plywood, 10% steel, 5% glass/plastic |
| Wardrobe (2-door) | 65 | 79 | Same |
| Study/work desk | 30 | 38 | 85% engineered wood, 15% steel |
| Dining table (6-seater) | 45 | 62 | 70% solid wood, 20% steel, 10% glass |
| Dining table (4-seater) | 30 | 41 | Same |
| Dining chair | 7 | 14 | 50% wood, 30% fabric, 20% steel |
| Bookshelf | 35 | 43 | 90% MDF, 10% steel |
| TV unit | 40 | 51 | 85% MDF/plywood, 15% hardware |
| Coffee table | 18 | 28 | 60% glass, 30% wood, 10% metal |
| Chest of drawers | 40 | 52 | 85% MDF, 15% hardware |
| Side table / nightstand | 12 | 15 | 85% wood, 15% hardware |
| Washing machine (appliance) | 60 | 285 | Steel, electronics, plastic |
| Refrigerator (appliance) | 55 | 320 | Steel, refrigerant, electronics |

---

## 🚚 Logistics & Delivery — CO₂e per tonne-km

| Transport Mode | kg CO₂e / tonne-km | Notes |
|---|---|---|
| Diesel truck (>3.5t) | 0.062 | Standard Furlenco delivery |
| Diesel van (<3.5t) | 0.089 | Last-mile urban delivery |
| Electric truck (grid avg India) | 0.038 | BEE 2023, India grid mix |
| Electric van (grid avg India) | 0.051 | India grid: ~0.82 kg CO₂e/kWh |
| Rail freight (diesel) | 0.022 | Long-haul warehouse transfer |
| Two-wheeler (petrol) | 0.103 | Small pickup/delivery |

**India grid electricity emission factor: 0.820 kg CO₂e/kWh** (CEA 2022-23)

**Typical Furlenco delivery assumptions (use unless actual data available):**
- Avg delivery distance: 18 km (urban metro, round trip)
- Avg load per truck trip: 500 kg of furniture
- Avg items per trip: 4–6 items
- Avg return/pickup trip: same distance, ~60% load

---

## 🔧 Refurbishment — CO₂e

| Activity | kg CO₂e | Notes |
|---|---|---|
| Full reupholstery (sofa) | 12 | Fabric + labor energy |
| Foam replacement (sofa) | 8 | New foam + disposal |
| Surface refinishing (wood) | 3 | Sandpaper, lacquer, electricity |
| Deep cleaning | 1.2 | Water + chemicals + electricity |
| Minor repairs (hardware, legs) | 0.8 | Small parts + labor |
| Full mattress refurb | 5 | Cleaning, fabric wrap, sanitization |
| Full wardrobe refurb | 6 | Surface + hardware |
| Appliance service (washing machine) | 4.5 | Electricity + parts |

---

## 🏢 Operational — Scope 1 & 2

| Source | Emission Factor |
|---|---|
| Warehouse electricity (India grid) | 0.820 kg CO₂e/kWh |
| Diesel generator (backup) | 2.68 kg CO₂e/litre |
| Diesel vehicle fleet | 2.68 kg CO₂e/litre |
| LPG (canteen/heating) | 1.51 kg CO₂e/litre |
| Air conditioning (R-410A refrigerant leak) | 2,088 kg CO₂e/kg refrigerant |

---

## 🌍 Scope Classification Quick Reference

| Activity | Scope |
|---|---|
| Furlenco-owned vehicle fuel | Scope 1 |
| Warehouse/office electricity | Scope 2 |
| 3PL delivery partner emissions | Scope 3 (Cat 4) |
| Supplier manufacturing emissions | Scope 3 (Cat 1) |
| Customer use-phase electricity | Scope 3 (Cat 11) |
| End-of-life disposal | Scope 3 (Cat 12) |
| Business travel | Scope 3 (Cat 6) |
| Employee commute | Scope 3 (Cat 7) |
