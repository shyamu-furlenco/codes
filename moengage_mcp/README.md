# MoEngage MCP connector: what it can and cannot do

What the **claude.ai MoEngage connector** (MCP) can do for Furlenco analytics. Everything below was tested against the live Furlenco workspace in Nov-2026. The connector also has campaign, catalog and content tools; this note covers the **analytics / user-event** side.

Last checked: 17-Nov-2026.

---

## TL;DR

| You want | Possible? | How |
|---|---|---|
| Event counts per day / week / month, all users | ✅ | `run_behavior_analysis`, `analysis_type: "events"` |
| Distinct users per day per event | ✅ | same, `analysis_type: "users"` |
| Counts for **specific users** (by `user_id` / `fur_id`) | ✅ | segmentation filter on the user attribute |
| Counts **per user** for many users in one query | ✅ | `user_attr_grouped_by` on `fur_id` (or `userid`) |
| Data from **16-Nov-2024** onward | ✅ | the rolling 2-year window |
| Data older than 2 years | ❌ | MoEngage keeps 2 years; the start date moves forward daily |
| Exact event timestamps / raw event rows | ❌ | per-user timeline API returns **403** for this connector |
| Event attributes (e.g. return reason text) per event | ⚠️ | only as a split or filter inside an aggregate query, not raw |
| "Every event a user did" in one call | ❌ | you must name the events (max 10 per query; workspace has 778) |
| Full user lists for a segment | ❌ | only a PII-masked **sample** (`get_recent_query_users`) |
| Filter by vertical (FURLENCO_RENTAL / UNLMTD) | ❌ | no vertical attribute in MoEngage; use event names (`UNLMTD ...`) instead |
| Historical bulk export to S3 / Databricks | ❌ | automated exports never backfill; ask MoEngage for a one-time export |

---

## What it CAN do

### 1. Aggregate event analytics (behavior analysis)
- **Tool:** `run_behavior_analysis`. Build the payload from `discover_analyze_schema("behavior")` → `minimum_example`.
- **Up to 10 events per query.** The response is one series per event, labelled only by step letter (A, B, C …), so keep your own letter → event-name map.
- **Measures:**
  - `analysis_type: "events"` gives event counts.
  - `"users"` gives distinct users per bucket. Don't add these up across days or events.
- **Granularity:**
  - `h` (hour), only if the range is 31 days or less.
  - `d` (day), works over the full 2 years (731 points).
  - `w`, `m` (week, month).
  - `e` (one total; use with `chart_type: "bar"`).
- **Time range:** `dt_label: "custom"` with `start` / `end` (`YYYY-MM-DD HH:MM:SS`). Days are **IST**. Checked: daily counts matched the raw MoEngage events in Databricks within about 1%.
- **Freshness:** same-day data appears within hours. Pass `use_cache: false` to force a recompute.
- Large results (for example 8 events × 731 days, about 1 MB) are saved to a file, not returned inline. Parse the JSON from the file.

### 2. Per-user numbers
- **Filter to specific users:** add a segmentation `user_attributes` filter with `operator: "in"` and a list `value`.
  - Working keys: **`fur_id`** (for example `FUR17293683455`), **`user_id`** (string, for example `"1243606"`), and **`userid`** (older numeric IDs, values up to about 758k only).
  - Use `filter_operator: "or"` across `user_id` and `userid` to catch both old and new profiles.
- **Break results out per user in one query:** `user_attr_grouped_by: [{"attr_type": "user", "column_name": "fur_id", "data_type": "string"}]`. `userid` also works. **100 users in one query** has been tested.
- **Several groups side by side:** up to 5 `segmentation` entries per query, returned as `cseq` 0–4.

### 3. Discovery helpers
- `find_events` / `find_event_attributes` / `find_user_attributes`: look up exact internal names. Always use the returned `name`, not `readable_name`.
- `get_value_suggestions`: sample stored values of an attribute. Capped at **5,000 values**, and `prefix` is ignored.
- Segments: `create_custom_segment`, `create_recent_query` + `get_recent_query` (user counts), `start_segment_count` / `poll_segment_count` (reachability).
- Funnels / retention: `run_funnel_analysis`, `run_retention_analysis` (not used for the work below).
- Campaigns: `search_campaigns`, `get_campaign_stats` (**30 days max per call**), click stats. It can also create drafts, but **publishing has to be done in the MoEngage dashboard**.

---

## What it CANNOT do (or only partly)

| Limit | Detail | Workaround |
|---|---|---|
| **No raw events** | `get_user_events` (per-user timeline, 30 days) returns **403 Forbidden** for this connector account. | Ask the MoEngage admin for the `v5/user-profile` permission; or use per-day / per-hour counts. |
| **No "all events" query** | Events must be named; max 10 per query; 778 events in the workspace. | Pick a focused event list (e.g. the 24 rental return-flow events = 3 queries). |
| **2-year history only** | Data starts 16-Nov-2024 and the start moves forward one day every day. | Pull what you need before it ages out; ask MoEngage for a historical export. |
| **Grouping by `user_id` fails** | "One or more selected attributes are no longer available". Filtering by `user_id` works. | Group by `fur_id` or `userid` instead. |
| **`FurID` attribute matches nothing** | `FurID` exists but returns 0 for active users. | Use lowercase `fur_id`. |
| **`user_id` value list looks wrong** | `get_value_suggestions("user_id")` shows only 24-char hex values, though numeric IDs (e.g. "1243606") do filter correctly. | Get ID lists from your own source; don't sample from this list. |
| **No vertical field** | No FURLENCO_RENTAL / UNLMTD attribute on users or events. | Treat `UNLMTD ...` events as UNLMTD; the rest as rental (≈99% of return events came from users with a rental order). |
| **Unique users are per bucket** | `unique_users` per day can't be summed into a monthly user count. | Run a separate query with monthly granularity. |
| **Segment user lists are samples** | `get_recent_query_users` returns a PII-masked sample, not the full list. | Export the full list from the MoEngage dashboard. |
| **No historical bulk export** | S3 / Databricks exports only send data from the day they were switched on (MoEngage docs). | One-time backfill request to your MoEngage account manager or Support. |
| **Server errors on some grouping combos** | Grouping by `user_id` + `userid` together returned a generic system error. | Simplify the grouping and retry. |

---

## Worked example: 100 random users, return events on 1-Jan-2025

- **Sample:** 100 random numeric IDs (seed 20250101) from the stored values of the `userid` attribute.
  - This list is made of MoEngage profiles, so it is biased toward app users: 94 of the 100 opened the app at least once in the 2-year window, and 61 opened the return screen at least once.
- **Queries:**
  - **4 queries for 1 Jan 2025:** 3 batches of 8 rental return events, plus one with `MOE_APP_OPENED`. Each filters on `user_id` OR `userid` in the list and groups by `fur_id` and `userid`, with granularity `e`.
  - **1 query for the whole 2-year window** (app opens and return-screen opens), which gave the 94 and 61 above.
- **Result for 1-Jan-2025:**
  - **1 of 100** users went through the return flow: return screen 1, proceed 1, reason 2, retention pitch 3, scratch card 2, apply offer 1, continue return 1, slot 1, settlement page 1, return-placed page 1, return from buy-out (TTO) screen 1. Also 1 app open.
  - **4 more** only opened the app (1–2 opens each).
  - **95** had no app activity that day.

---

## Event names used for the rental return flow (24)

`1_start`: Return Products Screen Opened · RO Item Auto Selected Displayed (from 29-Jun-2026) · RO Item Deselection Attempted · TTO Pitch Screen Return Item CTA clicked · Relocation Return Confirm Popup Displayed
`2_proceed_reason`: Return Products Proceed Clicked · Return Reason Selected
`3_retention`: Retention Pitch Loaded · Retention Pitch Widgets Loaded · Retention Pitch Widget Clicked · Returns Scratch Card Scratched · Returns Scratch Card CTA Apply offer Clicked · Returns Scratch Card CTA Copy Code Clicked
`4_continue_return`: Returns Scratch Card CTA Returns Products Clicked · Return Slot Selected · Return Settlements Page Opened
`5_return_placed`: Return Success Page Opened
`6_cancel_return`: Return Cancellation Reason Selection Screen Opened · Return Cancellation Enrichment Page Opened · Proceed to Cancel Return Tapped
`7_popup`: Returns PSMT Pop Up Displayed · Returns PSMT Pop Up Clicked · Swap Products Return in Progress Pop up Displayed · Report a Product Issue Product Selection Error Return in Progress

UNLMTD return events (left out of the rental flow): `UNLMTD Return Product Tapped`, `... Confirmed`, `... Warning message Displayed / Dismissed / Plan cancellation CTA tapped`, `UNLMTD Return SFD Selection Screen Opened`, `UNLMTD Return SFD Confirm Tapped`, `UNLMTD Pickup Page Loaded`.

For app opens use **`MOE_APP_OPENED`**. `App Launched` is a tiny custom event (a few hundred a month).
