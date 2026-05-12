from dataclasses import dataclass
from typing import Dict, List

SKU_DATA = {
    "sofa_3seater":    {"co2e": 197.4, "water": 1250, "trees": 0.8, "weight": 45},
    "sofa_2seater":    {"co2e": 148.0, "water":  940, "trees": 0.6, "weight": 35},
    "coffee_table":    {"co2e":  42.5, "water":  320, "trees": 0.3, "weight": 18},
    "tv_unit":         {"co2e":  68.0, "water":  480, "trees": 0.4, "weight": 28},
    "bookshelf":       {"co2e":  55.0, "water":  400, "trees": 0.5, "weight": 22},
    "bed_queen":       {"co2e": 213.0, "water": 1680, "trees": 1.1, "weight": 80},
    "bed_king":        {"co2e": 256.0, "water": 1950, "trees": 1.3, "weight": 95},
    "wardrobe_2door":  {"co2e": 168.0, "water": 1100, "trees": 0.9, "weight": 60},
    "wardrobe_3door":  {"co2e": 210.0, "water": 1400, "trees": 1.1, "weight": 75},
    "dresser":         {"co2e":  85.0, "water":  620, "trees": 0.5, "weight": 32},
    "bedside_table":   {"co2e":  35.0, "water":  260, "trees": 0.2, "weight": 14},
    "dining_table_4":  {"co2e": 128.0, "water":  900, "trees": 0.7, "weight": 48},
    "dining_table_6":  {"co2e": 172.0, "water": 1200, "trees": 0.9, "weight": 64},
    "dining_chair":    {"co2e":  38.0, "water":  280, "trees": 0.2, "weight": 12},
    "study_desk":      {"co2e":  72.0, "water":  530, "trees": 0.4, "weight": 26},
    "office_chair":    {"co2e":  62.0, "water":  450, "trees": 0.3, "weight": 20},
    "kids_bed":        {"co2e": 120.0, "water":  850, "trees": 0.6, "weight": 40},
    "kids_desk":       {"co2e":  55.0, "water":  400, "trees": 0.3, "weight": 18},
    "washing_machine": {"co2e": 310.0, "water":  800, "trees": 0.0, "weight": 65},
    "refrigerator":    {"co2e": 420.0, "water":  600, "trees": 0.0, "weight": 70},
    "air_conditioner": {"co2e": 520.0, "water":  400, "trees": 0.0, "weight": 35},
    "microwave":       {"co2e":  95.0, "water":  200, "trees": 0.0, "weight": 14},
}

DELIVERY_CO2_KG = 8.5

@dataclass
class ImpactResult:
    co2_avoided_kg: float
    water_saved_liters: float
    trees_saved: float
    waste_diverted_kg: float
    per_item: list
    reuse_rate: float
    amort_factor: float

def calculate(items: Dict[str, int], reuse_rate: float = 2.8) -> ImpactResult:
    amort_factor = 1 - (1 / reuse_rate)
    per_item = []
    total_co2 = total_water = total_trees = total_waste = 0

    for sku_id, qty in items.items():
        if qty <= 0 or sku_id not in SKU_DATA:
            continue
        sku = SKU_DATA[sku_id]
        co2 = sku["co2e"] * qty * amort_factor
        water = sku["water"] * qty * amort_factor
        trees = sku["trees"] * qty * amort_factor
        waste = sku["weight"] * qty * 0.45
        per_item.append({
            "sku_id": sku_id,
            "qty": qty,
            "co2_avoided_kg": round(co2, 1),
            "water_saved_liters": round(water, 0),
            "trees_saved": round(trees, 2),
            "waste_diverted_kg": round(waste, 1),
        })
        total_co2 += co2
        total_water += water
        total_trees += trees
        total_waste += waste

    total_co2 -= DELIVERY_CO2_KG

    return ImpactResult(
        co2_avoided_kg=round(total_co2, 1),
        water_saved_liters=round(total_water, 0),
        trees_saved=round(total_trees, 2),
        waste_diverted_kg=round(total_waste, 1),
        per_item=per_item,
        reuse_rate=reuse_rate,
        amort_factor=round(amort_factor, 4),
    )
