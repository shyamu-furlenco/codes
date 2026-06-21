# Calculation Engine — Formulas, SQL, Python, PySpark
## Ready-to-use code for sustainability metric computation in Furlenco's stack

---

## 🧮 Core Formulas Reference

```
# Carbon savings per unit
co2_avoided_kg = mfg_co2e_kg × (1 − 1/rental_cycles)

# Per-subscription carbon avoided
subscription_co2_avoided = Σ(sku_co2e × qty) × (1 − 1/avg_rental_cycles) − delivery_co2e_delta

# Fleet-level annual impact
fleet_co2_avoided_tonnes = total_subscriptions × subscription_co2_avoided / 1000

# Water saved per subscription
water_saved_litres = Σ(sku_water_L × qty) × (1 − 1/avg_rental_cycles)

# Trees saved per unit
trees_saved = (solid_wood_kg / tree_weight_kg) × (rental_cycles − 1)

# Waste diverted per unit
waste_diverted_kg = unit_weight_kg × (1 − landfill_fraction)
```

---

## 🐍 Python — Sustainability Calculator Class

```python
"""
furlenco_sustainability.py
Core sustainability metric calculator for Furlenco's rental model.
Uses IPCC AR6, Ecoinvent 3.9, and FIRA emission/resource factors.
"""

from dataclasses import dataclass, field
from typing import Optional
import logging

logger = logging.getLogger(__name__)


# ── Emission & Resource Factor Databases ────────────────────────────────────

MATERIAL_CO2E: dict[str, float] = {
    "solid_teak": 0.46,        # kg CO₂e per kg material
    "solid_pine": 0.31,
    "mdf": 0.55,
    "engineered_wood": 0.48,
    "particle_board": 0.39,
    "steel_virgin": 1.85,
    "steel_recycled": 0.43,
    "cotton_fabric": 5.50,
    "polyester_fabric": 3.80,
    "blended_fabric": 4.40,
    "pu_foam": 3.61,
    "memory_foam": 4.20,
    "tempered_glass": 1.35,
    "polypropylene": 1.85,
}

SKU_CO2E: dict[str, float] = {
    "sofa_3seater": 198.0,
    "sofa_2seater": 137.0,
    "sofa_1seater": 72.0,
    "bed_king": 98.0,
    "bed_queen": 77.0,
    "bed_single": 49.0,
    "mattress_king": 115.0,
    "mattress_queen": 85.0,
    "wardrobe_3door": 110.0,
    "wardrobe_2door": 79.0,
    "desk_study": 38.0,
    "dining_table_6": 62.0,
    "dining_table_4": 41.0,
    "dining_chair": 14.0,
    "bookshelf": 43.0,
    "tv_unit": 51.0,
    "coffee_table": 28.0,
    "washing_machine": 285.0,
    "refrigerator": 320.0,
}

SKU_WATER_LITRES: dict[str, float] = {
    "sofa_3seater": 68500.0,
    "sofa_2seater": 47300.0,
    "sofa_1seater": 25000.0,
    "bed_king": 9200.0,
    "bed_queen": 7100.0,
    "mattress_king": 12000.0,
    "mattress_queen": 9500.0,
    "wardrobe_3door": 11500.0,
    "wardrobe_2door": 8800.0,
    "desk_study": 4800.0,
    "dining_table_6": 5100.0,
    "dining_table_4": 3800.0,
    "dining_chair": 3600.0,
    "bookshelf": 5200.0,
    "tv_unit": 5800.0,
}

SKU_TREES: dict[str, float] = {
    "sofa_3seater": 0.12,
    "sofa_2seater": 0.08,
    "bed_king": 0.31,
    "bed_queen": 0.24,
    "wardrobe_3door": 0.22,
    "wardrobe_2door": 0.18,
    "dining_table_6": 0.17,
    "dining_table_4": 0.13,
    "desk_study": 0.13,
    "bookshelf": 0.15,
    "tv_unit": 0.17,
    "coffee_table": 0.06,
}

DELIVERY_CO2E_PER_KM_VAN = 0.089  # kg CO₂e per tonne-km, diesel van
INDIA_GRID_FACTOR = 0.820          # kg CO₂e per kWh (CEA 2022-23)


# ── Dataclasses ─────────────────────────────────────────────────────────────

@dataclass
class SubscriptionImpact:
    """Sustainability impact of a single Furlenco subscription."""
    co2e_avoided_kg: float
    water_saved_litres: float
    trees_saved: float
    waste_diverted_kg: float
    packaging_saved_kg: float

    def to_dict(self) -> dict:
        return {
            "co2e_avoided_kg": round(self.co2e_avoided_kg, 2),
            "water_saved_litres": round(self.water_saved_litres, 0),
            "trees_saved": round(self.trees_saved, 3),
            "waste_diverted_kg": round(self.waste_diverted_kg, 1),
            "packaging_saved_kg": round(self.packaging_saved_kg, 1),
        }

    def equivalencies(self) -> dict[str, str]:
        """Convert metrics to human-readable equivalencies."""
        return {
            "co2e": f"{self.co2e_avoided_kg / 0.18:.0f} km not driven (petrol car)",
            "water": f"{self.water_saved_litres / 50:.0f} bathtubs of water",
            "trees": f"{self.trees_saved:.2f} trees not felled",
            "waste": f"{self.waste_diverted_kg:.0f} kg furniture kept from landfill",
        }


@dataclass
class SustainabilityCalculator:
    """
    Computes Furlenco sustainability metrics at subscription and fleet level.

    Args:
        avg_rental_cycles: Average number of rental cycles per unit (default 2.8)
        avg_delivery_km: Average delivery round-trip km (default 18 km)
        avg_load_kg: Average delivery load kg (default 300 kg)
        landfill_fraction: Fraction of retired units going to landfill (default 0.05)
    """
    avg_rental_cycles: float = 2.8
    avg_delivery_km: float = 18.0
    avg_load_kg: float = 300.0
    landfill_fraction: float = 0.05

    def _amortization_factor(self) -> float:
        """Fraction of manufacturing impact avoided via rental amortization."""
        return 1.0 - (1.0 / self.avg_rental_cycles)

    def _delivery_co2e(self) -> float:
        """CO₂e from 2 delivery trips (setup + pickup) in kg."""
        load_tonnes = self.avg_load_kg / 1000
        return 2 * self.avg_delivery_km * load_tonnes * DELIVERY_CO2E_PER_KM_VAN

    def subscription_impact(
        self,
        sku_basket: dict[str, int],
        unit_weights: Optional[dict[str, float]] = None,
    ) -> SubscriptionImpact:
        """
        Compute sustainability impact for a single subscription.

        Args:
            sku_basket: Dict of {sku_code: quantity}, e.g. {"sofa_3seater": 1, "bed_queen": 1}
            unit_weights: Optional override for unit weights in kg (for waste calc)

        Returns:
            SubscriptionImpact dataclass with all key metrics.
        """
        amort = self._amortization_factor()
        delivery_co2e = self._delivery_co2e()

        raw_co2e = sum(SKU_CO2E.get(sku, 0) * qty for sku, qty in sku_basket.items())
        raw_water = sum(SKU_WATER_LITRES.get(sku, 0) * qty for sku, qty in sku_basket.items())
        raw_trees = sum(SKU_TREES.get(sku, 0) * qty for sku, qty in sku_basket.items())

        co2e_avoided = raw_co2e * amort - delivery_co2e
        water_saved = raw_water * amort
        trees_saved = raw_trees * amort

        # Waste: approx 80 kg per avg SKU for standard mix
        total_weight_kg = len(sku_basket) * 80
        waste_diverted = total_weight_kg * (1 - self.landfill_fraction)

        # Packaging: 3.3 kg saved per item vs retail
        packaging_saved = sum(qty for qty in sku_basket.values()) * 3.3

        logger.info(f"Subscription impact computed: CO₂e avoided={co2e_avoided:.1f}kg")
        return SubscriptionImpact(
            co2e_avoided_kg=max(co2e_avoided, 0),
            water_saved_litres=water_saved,
            trees_saved=trees_saved,
            waste_diverted_kg=waste_diverted,
            packaging_saved_kg=packaging_saved,
        )

    def fleet_impact(
        self,
        total_subscriptions: int,
        sku_basket: Optional[dict[str, int]] = None,
    ) -> dict[str, float]:
        """
        Compute fleet-wide annual sustainability impact.

        Args:
            total_subscriptions: Total active subscriptions
            sku_basket: SKU mix to use (defaults to standard 8-item mix)

        Returns:
            Dict with fleet-level metrics.
        """
        if sku_basket is None:
            sku_basket = {
                "sofa_3seater": 1, "bed_queen": 1, "mattress_queen": 1,
                "wardrobe_2door": 1, "desk_study": 1, "dining_table_4": 1,
                "dining_chair": 2,
            }

        per_sub = self.subscription_impact(sku_basket)
        return {
            "total_co2e_avoided_tonnes": round(total_subscriptions * per_sub.co2e_avoided_kg / 1000, 1),
            "total_water_saved_billion_litres": round(total_subscriptions * per_sub.water_saved_litres / 1e9, 2),
            "total_trees_saved": round(total_subscriptions * per_sub.trees_saved, 0),
            "total_waste_diverted_mt": round(total_subscriptions * per_sub.waste_diverted_kg / 1000, 1),
            "total_packaging_saved_mt": round(total_subscriptions * per_sub.packaging_saved_kg / 1000, 1),
        }
```

---

## 🔵 SQL (Redshift) — Sustainability KPI Queries

### Subscription-Level CO₂e Impact

```sql
-- Furlenco Sustainability: CO₂e avoided per active subscription
-- Uses avg rental cycle = 2.8; emission factors from internal lookup table

WITH sku_factors AS (
    SELECT sku_code,
           co2e_kg,
           water_litres,
           trees_equiv
    FROM analytics.sustainability_sku_factors  -- seed this table from Python dict
),
subscription_items AS (
    SELECT
        o.subscription_id,
        o.customer_id,
        o.city,
        oi.sku_code,
        COUNT(oi.item_id) AS qty
    FROM order_management_systems_evolve.orders o
    JOIN order_management_systems_evolve.order_items oi
        ON o.order_id = oi.order_id
    WHERE o.status IN ('ACTIVE', 'RENEWAL_OVERDUE')
    GROUP BY 1, 2, 3, 4
),
raw_impact AS (
    SELECT
        si.subscription_id,
        si.customer_id,
        si.city,
        SUM(sf.co2e_kg * si.qty)      AS raw_co2e_kg,
        SUM(sf.water_litres * si.qty) AS raw_water_litres,
        SUM(sf.trees_equiv * si.qty)  AS raw_trees
    FROM subscription_items si
    LEFT JOIN sku_factors sf ON si.sku_code = sf.sku_code
    GROUP BY 1, 2, 3
)
SELECT
    subscription_id,
    customer_id,
    city,
    ROUND(raw_co2e_kg * (1 - 1.0/2.8), 2)      AS co2e_avoided_kg,
    ROUND(raw_water_litres * (1 - 1.0/2.8), 0)  AS water_saved_litres,
    ROUND(raw_trees * (1 - 1.0/2.8), 3)          AS trees_saved
FROM raw_impact
ORDER BY co2e_avoided_kg DESC;
```

### Fleet-Level Monthly Dashboard KPIs

```sql
-- Monthly fleet sustainability KPIs — for Metabase dashboard
SELECT
    DATE_TRUNC('month', CURRENT_DATE)::DATE        AS report_month,
    COUNT(DISTINCT subscription_id)                 AS active_subscriptions,
    ROUND(SUM(co2e_avoided_kg) / 1000.0, 1)        AS total_co2e_avoided_tonnes,
    ROUND(SUM(water_saved_litres) / 1e9, 3)        AS water_saved_billion_litres,
    ROUND(SUM(trees_saved), 0)                      AS total_trees_saved,
    ROUND(AVG(co2e_avoided_kg), 1)                  AS avg_co2e_per_subscription,
    -- Equivalencies
    ROUND(SUM(co2e_avoided_kg) / 180.0, 0)          AS cars_off_road_equivalent,
    ROUND(SUM(water_saved_litres) / 2500000.0, 0)   AS olympic_pools_equivalent
FROM analytics.subscription_sustainability_impact  -- output of above query
WHERE is_active = TRUE;
```

---

## ⚡ PySpark (Databricks) — Fleet Impact at Scale

```python
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType

spark = SparkSession.builder.appName("furlenco_sustainability").getOrCreate()

# Emission factor lookup (broadcast for performance)
sku_factors = spark.createDataFrame([
    ("sofa_3seater", 198.0, 68500.0, 0.12),
    ("sofa_2seater", 137.0, 47300.0, 0.08),
    ("bed_queen",     77.0,  7100.0, 0.24),
    ("mattress_queen",85.0,  9500.0, 0.00),
    ("wardrobe_2door",79.0,  8800.0, 0.18),
    ("desk_study",    38.0,  4800.0, 0.13),
    ("dining_table_4",41.0, 3800.0, 0.13),
    ("dining_chair",  14.0,  3600.0, 0.06),
], ["sku_code", "co2e_kg", "water_litres", "trees_equiv"])

sku_factors_bc = F.broadcast(sku_factors)

AVG_RENTAL_CYCLES = 2.8
AMORT_FACTOR = 1.0 - (1.0 / AVG_RENTAL_CYCLES)

# Load active subscription items
active_items = (
    spark.table("oms_evolve.order_items")
    .join(spark.table("oms_evolve.orders").filter(
        F.col("status").isin("ACTIVE", "RENEWAL_OVERDUE")
    ), "order_id")
    .join(sku_factors_bc, "sku_code", "left")
)

# Compute per-subscription impact
subscription_impact = (
    active_items
    .groupBy("subscription_id", "customer_id", "city")
    .agg(
        F.sum(F.col("co2e_kg")).alias("raw_co2e"),
        F.sum(F.col("water_litres")).alias("raw_water"),
        F.sum(F.col("trees_equiv")).alias("raw_trees"),
    )
    .withColumn("co2e_avoided_kg",    (F.col("raw_co2e")  * AMORT_FACTOR).cast(DoubleType()))
    .withColumn("water_saved_litres", (F.col("raw_water") * AMORT_FACTOR).cast(DoubleType()))
    .withColumn("trees_saved",        (F.col("raw_trees") * AMORT_FACTOR).cast(DoubleType()))
)

# Fleet-level rollup
fleet_kpis = subscription_impact.agg(
    F.count("subscription_id").alias("active_subscriptions"),
    F.round(F.sum("co2e_avoided_kg") / 1000, 1).alias("co2e_avoided_tonnes"),
    F.round(F.sum("water_saved_litres") / 1e9, 3).alias("water_saved_B_litres"),
    F.round(F.sum("trees_saved"), 0).alias("trees_saved"),
)

fleet_kpis.show()

# Write to Delta for Metabase / reporting
subscription_impact.write.format("delta").mode("overwrite").saveAsTable(
    "analytics.sustainability_subscription_impact"
)
```
