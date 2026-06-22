# Refresh Services Index

Use this skill when the user says:
- "refresh services index"
- "update the services index"
- "sync repos"
- "update furlenco services"
- `/refresh-services-index`

This is the **manual** version of the daily auto-refresh routine (`trig_01F5tBC7YdHS5xmXLjFW83Po`).

---

## Purpose

Produce a **7-day code activity digest** for all 28 tracked services and send it as a Slack DM. The goal is to surface what was actually built, fixed, or changed inside each service — not metadata like description or branch name.

---

## Authoritative repo list — STRICT

Only fetch activity for repos in this list (match by repo name, case-insensitive).

### Core Backend (Java)
`sms`, `furbooks`, `garuda`, `wms-core`, `wmsl`, `lms`, `bifrost`, `palantir`, `portkey`, `refunds`, `delphi`, `gringotts-evolved`, `config-master`, `godX`, `gatekeeper`

### Go Services
`mozart`, `cart`, `accio`, `ollivanders`, `ciago`, `legos`, `segmentation`, `go-plutus`, `Godfather`

### Frontend & BFF
`panem`, `gandalf`, `lenco-unlimited`

### Communications & Notifications
`flash`

---

## What to do

Run these steps in order:

### Step 1 — Fetch merged PRs for each tracked repo (last 7 days)

For each of the 28 repos, call:
```
mcp__github__list_prs(owner="Kieraya", repo="{repo}", state="closed")
```

From the response, keep only PRs where:
- `mergedAt` is within the last 7 days
- `state` is `MERGED` (not just closed/rejected)

For each merged PR, capture: title, author, mergedAt date.

Skip repos where zero PRs were merged in the window.

### Step 2 — Fetch recent commits for active repos (optional enrichment)

For repos that had zero merged PRs but may have had direct commits pushed, call:
```
mcp__github__list_commits(owner="Kieraya", repo="{repo}")
```

Keep commits from the last 7 days. Use commit messages to determine if meaningful work happened (skip merge commits, version bumps, dependency updates unless they're the only activity).

### Step 3 — Classify each change

For every PR title or commit message, classify into one of:
- **New feature** — something new built (keywords: add, new, introduce, implement, build, create)
- **Bug fix** — something fixed (keywords: fix, resolve, correct, patch, handle, revert)
- **Logic change** — existing behaviour modified (keywords: update, change, refactor, modify, improve, rework, migrate)
- **Deleted / removed** — something removed (keywords: remove, delete, drop, clean up, deprecate)
- **Other** — anything that doesn't clearly fit the above

### Step 4 — Send Slack DM

Use Slack MCP:
1. `slack_search_users(query="shyamu.yadav")` → get user ID
2. Build the message. Only include repos that had activity. Group by category. Format:

```
:bar_chart: Weekly service activity — {start_date} to {end_date}
Repos tracked: 28 | Active this week: {N}

*Core Backend (Java)*
*sms* (3 PRs)
  :sparkles: Add renewal grace period logic for UNLMTD plans
  :bug: Fix MTP recalculation on mid-cycle plan change
  :wrench: Refactor item state machine transitions

*furbooks* (1 PR)
  :sparkles: Auto-reconcile invoice cycles on SMS webhook

*Go Services*
*mozart* (2 PRs)
  :sparkles: New checkout flow for B2B orders
  :bug: Fix race condition in cart lock

*Quiet this week (no activity):*
garuda, wms-core, ciago, go-plutus, lenco-unlimited, gatekeeper, ...
```

Emoji guide:
- :sparkles: New feature
- :bug: Bug fix
- :wrench: Logic change / refactor
- :x: Deleted / removed
- :grey_question: Other

3. If zero repos had any activity across all 28:
```
:zzz: No service activity in the last 7 days (all 28 repos quiet)
```

### Done

Report: how many repos had activity, total PRs/commits surfaced, and whether Slack was notified.

---

## Scheduled routine

This same digest runs automatically every day at **midnight IST** via cloud routine:
- ID: `trig_01F5tBC7YdHS5xmXLjFW83Po`
- View/manage: https://claude.ai/code/routines/trig_01F5tBC7YdHS5xmXLjFW83Po
