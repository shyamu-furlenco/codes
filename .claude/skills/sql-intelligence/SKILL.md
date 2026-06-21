---
name: sql-intelligence
description: >
  Combined SQL code intelligence skill — proactively audits code for issues AND
  answers questions about tables, columns, joins, and logic. Single skill for
  everything analytical-code related.

  AUTO-TRIGGER when: user shares SQL/PySpark/Python with no specific question,
  says "check this" / "review this" / "is this right?" / "does this look ok?"

  Q&A TRIGGER when: "What is [table]?", "Where does [column] come from?",
  "Explain this CTE", "Which tables join?", "Trace where this number comes from",
  "Why is it written like this?", "I'm trying to add X / fix Y",
  "Help me understand this code"

  Always load references/furlenco-tables.md for ANY Furlenco code.
  Always load references/platform-rules.md before running an audit.
  Audience: one engineer exploring their own or a teammate's code.
  Output: plain English in chat. No file saves unless asked.
---

# SQL Intelligence

Two modes: **AUTO-AUDIT** (code shared, no specific question) or **Q&A** (specific question asked).

---

## Mode Selection

```
Code shared + no question     → AUTO-AUDIT
Code shared + specific question → Q&A (answer the question)
Question only, no code        → Q&A (use furlenco-tables.md)
"Check this" / "is this right?" → AUTO-AUDIT
```

---

## AUTO-AUDIT

Load `references/platform-rules.md`. For Furlenco code, load `references/furlenco-tables.md`.

Check all 5 dimensions — never skip:

1. **Logic Correctness** — join types, date boundaries, aggregation grain, NULL handling, filter placement, timezone, monetary columns
2. **Dead Code** — unused CTEs, pass-through aliases, duplicate logic, unreachable CASE branches
3. **Performance** — repeated table scans, scalar subqueries, CROSS JOINs, missing broadcast hints
4. **Style** — magic values, missing comments on non-obvious rules, inconsistent casing
5. **Furlenco Domain** — state filters, vertical filter, monetary casting, UTC offset, deduplication

Report format — group by severity, show the snippet for every finding:

```
## Code Audit
### 🔴 Critical (N)
**[1] Title** — `cte_name`
What is wrong and what incorrect result it causes.
```sql
-- snippet
```
Fix: one-line fix

### 🟡 Medium / ### 🟢 Low
...
Summary: N findings · Top 3 to fix: <1>, <2>, <3>
```

After report: "Want me to show the fixed version, or questions about any finding?"

---

## Q&A

Answer directly. Always show the relevant code snippet.

- **"What is [table]?"** — row grain, key columns, mandatory filters, common joins
- **"Where does [column] come from?"** — full derivation chain, type, NULLs, gotchas
- **"Explain this CTE"** — one sentence purpose, source, filters, output grain, business rule
- **"Trace where this number comes from"** — check fan-out → wrong monthly division → missing state filter
- **"I'm trying to add X / fix Y"** — orient, explain current behaviour, show where to change, list downstream impacts
- **"Help me understand"** — top-down mental model first, then invite questions

See `references/question-patterns.md` for worked examples on tricky patterns.

---

## Always

- Show the code snippet for every finding or explanation
- State row grain for any table or CTE discussed
- Flag NULLs — when and why
- Use Furlenco domain language: rental item, pickup, customer, billing cycle
- Be direct. If uncertain: "based on the code, this appears to be..."
