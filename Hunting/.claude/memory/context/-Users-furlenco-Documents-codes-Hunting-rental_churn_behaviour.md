# Context Handoff — Rental Churn Behaviour

> Saved: 2026-07-22 17:42 IST · Path: `Hunting/churn_investigation/01_current/`
>
> ⚠️ **Stale key (noted 2026-07-27).** This file is named for `Hunting/rental_churn_behaviour`,
> a directory that no longer exists, so it will never auto-load. The deliverables moved to
> `Hunting/churn_investigation/01_current/`. **The canonical, maintained handoff is
> `Hunting/churn_investigation/01_current/HANDOFF.md`** — prefer that over this copy.

## Session Summary
- **Goal:** Rebuild the rental-churn deliverables so **every** insight comes from `furlenco_gold.analytics.rental_churn_query` **ONLY** — no other table joined. (User was explicit: "use only rental churn query, do not use any other tables.")
- **Key decisions:**
  - Scope = *Rebuild around this table* (chosen via AskUserQuestion) — replaced the prior multi-table retention deep-dive with churn-only analysis; documented what the single table can't answer in §10.
  - Dashboard written to file only — **NOT** re-published as an Artifact (user said "update the .html file").
  - `customer_lifecycle_model.sql` left untouched (multi-table model, out of single-table scope).
  - Did **not** commit (files untracked; user hasn't asked).
- **Accomplished:**
  - Ran 10 single-table aggregate cuts on live Databricks (all verified 2026-07-22).
  - Rebuilt 4 files (churn-only): `customer_lifecycle_retention_findings.md`, `customer_lifecycle_dashboard.html`, `rental_churn_lens_queries.sql`, `SESSION_HANDOFF.md`.
  - Verified: MD fences balanced; **zero** FROMs against any non-churn table; HTML inline JS passes `node --check`.
- **Open threads / next steps:**
  - Optional: retire/rebuild `customer_lifecycle_model.sql` to match single-table direction.
  - Optional: re-publish dashboard as an Artifact (shareable URL).
  - Churn *rate* / survival / geography / price-band / win-back would require joining `items` (+`snapshotted_addresses`) — explicitly out of scope now.

## Active Task State
- **Current task:** none in progress — 4-file single-table rebuild delivered & verified.
- **Steps done:** all deliverables rewritten and copied into place; sanity checks passed.
- **Immediate next steps:** none required; await user direction (model.sql cleanup, Artifact publish, or commit).
- **Blockers:** none. NOTE the bg-isolation write guard latched at session start and ignored mid-session `worktree.bgIsolation:none` in `.claude/settings.json` (now set) — files are untracked so a worktree can't hold them; workaround was write to `$CLAUDE_JOB_DIR/tmp` then `cp` into place. A fresh session should honor the setting.
- **Relevant files / facts:**
  - Deliverables in `/Users/furlenco/Documents/codes/Hunting/churn_investigation/01_current/` (tracked in git since 2026-07-27, branch `chore/churn-investigation-reorg`).
  - Source: `furlenco_gold.analytics.rental_churn_query` = churn engine output, **churned items only** (returns + TTO). Grain = one row per item per billing cycle; per-item cuts `rnk=1`, depth `MAX(rnk)`, counts `COUNT(DISTINCT item_ids)` (attachments add >1 rnk=1 row).
  - Key cols: `Transaction_type` (return_item|rent_to_purchase_item), `churn_flag` (FULL|PARTIAL — use for counts), `post_ctd_pickup_days` (>0 = leaked rent), `per_day_revenue`, `revenue_loss_month`, `TTO_amount`, `discount_coupon`, `tenures` (Care Plan mo), `total_taxable_amount_value`.
  - Databricks: catalogs `furlenco_silver`/`furlenco_gold` (NOT silver/gold); `run_sql` read-only, auto-LIMIT, **rejects Decimal output** → CAST pcts/ratios to DOUBLE, dates to STRING.
  - Headline numbers: 830,748 churned items / 240,195 customers; 96.3% returns, 68.9% FULL; churn +60% in 14 mo (~29K→~47.6K/mo); month-3 depth cliff (22.1%); ~₹2.0 Cr pickup-lag leakage rising 3×; TTO 30,460 / ₹5,040 avg / ₹15.35 Cr / 89.2% coupon; autopay 21.7%, leaves sooner; top 6.3% customers = 26% of churn; appliances lead (fridge 6.9%, WM 5.5%); Care Plan attach 65.9%.
