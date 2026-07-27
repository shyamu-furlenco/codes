# Tables used in this investigation

Eight Databricks tables appear across all three passes. Catalogs are
**`furlenco_silver`** and **`furlenco_gold`** — *not* `silver`/`gold`. All reads;
nothing here writes.

---

## The spine

### `furlenco_gold.analytics.rental_churn_query`
The churn engine's output and the backbone of every pass. Used by 8 of 9 phase-1 SQL
files, 13 of 15 phase-2 files, and **exclusively** by phase 3.

- **Contains churned items only** — returns and TTO buyouts. There is **no row for a
  retained or still-active item**, so no churn *rate*, survival curve, or
  active-base cut can come from it alone.
- **Grain: one row per churned item per billing cycle.**

| To get | Use | Why |
|---|---|---|
| Per-item attributes | `WHERE rnk = 1` | `rnk = 1` is the latest cycle |
| Item **counts** | `COUNT(DISTINCT item_ids)` | An item with an attachment can have >1 `rnk = 1` row (~0.3% fan-out) |
| Months on rent | `MAX(rnk)` per item | Billing cycles completed ≈ months |
| A stable total | closed month range + `COUNT(DISTINCT item_ids)` | See [`RECONCILIATION.md`](RECONCILIATION.md) §1 — four different totals exist |

**Key columns:** `item_ids` · `user_id` · `Transaction_type`
(`return_item` \| `rent_to_purchase_item`) · `churn_flag` (`FULL` \| `PARTIAL`) ·
`pickup_date` · `activation_date` · `rnk` · `revenue_loss_month` ·
`total_taxable_amount_value` (monthly rent) · `per_day_revenue` ·
`post_ctd_pickup_days` (>0 = picked up after the paid period → leaked rent) ·
`charged_till_date_from_item` · `base_price` · `item_name` · `TTO_amount` ·
`discount_coupon` · `tenures` (Care Plan months) · `is_autopay_enabled` ·
`monthly_item_taxable_vas` · `monthly_attachment_taxable_vas` · `vas_item_end_date` ·
`start_date` · `recognised_at`.

> ⚠️ `post_ctd_pickup_days` disagrees with `charged_till_date_from_item` on **17.7%
> of rows** (phase 2 anomaly A1). Any late-pickup or leakage figure built on it is
> provisional — see [`RECONCILIATION.md`](RECONCILIATION.md) #1.

> ℹ️ `base_price` **is** usable for price banding straight off this table — phase 2
> `sql/05` did exactly that. Phase 3 §10 wrongly lists it as needing a join.

---

## The other seven

| Table | Used by | What it is for |
|---|---|---|
| `furlenco_gold.analytics.delivered_revenue_base_query` | phase 2 `sql/12`, `sql/13` | The **acquisition** side — new customers, delivered orders/items, delivery-cycle revenue. The only route to growth-vs-churn analysis. |
| `furlenco_silver.order_management_systems_evolve.items` | phase 1 (6 files), phase 2 `sql/10`,`11`, `01_current/sql/multi_table_model.sql` | The **active base** — the denominator no single-table pass can compute. Also contract term (`tenure_in_months`), `activation_date`, pricing, NPA flags. |
| `furlenco_silver.furbooks_evolve.revenue_recognitions` | phase 1 `sql/01`,`03`,`08` | Billing cycles; used to derive the active billed base and MRR. |
| `furlenco_silver.order_management_systems_evolve.plans` | phase 1 `sql/06` | Autopay and NPA state. |
| `furlenco_silver.config_master_evolve.cities` | phase 1 `sql/03` | `city_id` → city name. The only geography source. |
| `furlenco_silver.order_management_systems_evolve.swap_items` | `01_current/sql/multi_table_model.sql` | SWAP_OUT exits, which the churn engine does **not** carry. |
| `furlenco_silver.order_management_systems_evolve.snapshotted_addresses` | `01_current/sql/multi_table_model.sql` | Delivery city/state snapshotted at order time. |

**Join keys:** `rental_churn_query.item_ids` = `items.id`. `user_id` is the customer.

---

## Platform gotchas

**MCP `run_sql` (read-only)**
- **Rejects `Decimal` in output** → wrap ratios/percentages in `CAST(... AS DOUBLE)`.
- **Rejects DATE/TIMESTAMP in output** → `CAST(col AS STRING)`.
- `SELECT *` is blocked; a `LIMIT` is auto-appended.
- ~30s timeout → aggregate and filter in the **first** CTE; split by month range if it times out.

**Databricks SQL**
- `QUALIFY` works natively with window functions — no subquery wrapper needed.
- Catalogs are `furlenco_silver` / `furlenco_gold`. `silver` and `gold` are wrong and blocked.
- Gold object names differ from what repo notebooks suggest — it is `rental_churn_query`, **not** `churn_unified_analytics`. Browse the catalog before assuming.

**Mandatory filters**
- `revenue_recognitions`: **always** `deleted_at IS NULL`; `state IN ('PROCESSED','FUTURE')` for revenue; `vertical = 'FURLENCO_RENTAL'`; push `start_date` early.
- `items`: `is_migrated_for_evolve <> 'true'` — migrated rows create a fake >5-year tenure tail (phase 2 anomaly A5).
- Booleans are stored as VARCHAR: `WHERE is_active = 'true'`.
- UTC → IST: `CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', ts)`.
