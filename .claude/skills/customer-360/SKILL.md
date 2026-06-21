---
name: customer-360
description: Complete customer lookup across SMS and Furbooks systems. Use when the user wants to look up a customer, trace their full history, see all orders/items/billing/outstandings for a customer, investigate a customer complaint, or answer "what happened to customer X". Triggers on "customer lookup", "customer history", "customer 360", "what happened to", "trace customer", "customer complaint", customer identifier like "FUR-XXXXX" or a phone number or email.
---

# Customer 360 Skill

Builds a complete view of a customer across both SMS and Furbooks. Read `/Users/furlenco/.claude/reference.md` for full schema details.

## Step 1: Identify the Customer

Accept any of: `customer_identifier` (FUR-XXXXX), email, phone, user_id, order display_id.

```sql
-- Find customer by any identifier
SELECT DISTINCT ig.customer_identifier, ig.customer_name, ig.customer_email_id,
    ig.customer_contact_number, ig.user_id, ig.city_id
FROM furbooks_evolve.invoiceable_groups ig
WHERE ig.customer_identifier = '{input}'
   OR ig.customer_email_id = '{input}'
   OR ig.customer_contact_number = '{input}'
   OR ig.user_id = '{input}'
```

## Step 2: Build the 360 View (run these in parallel)

### A. Active Items (SMS)
```sql
SELECT i.id, i.name, i.state, i.tenure_start_date, i.tenure_end_date, i.tenure_in_months,
    json_extract_path_text(i.pricing_details, 'basePrice')::FLOAT AS monthly_rent,
    o.display_id AS order_display_id, o.state AS order_state
FROM order_management_systems_evolve.items i
JOIN order_management_systems_evolve.orders o ON i.order_id = o.id
WHERE json_extract_path_text(o.user_details, 'displayId') = '{customer_identifier}'
ORDER BY i.tenure_start_date DESC
```

### B. Revenue History (Furbooks)
```sql
SELECT DATE_TRUNC('month', rr.to_be_recognised_on) AS month,
    SUM(json_extract_path_text(rr.monetary_components, 'taxableAmount')::FLOAT) AS revenue,
    COUNT(*) AS line_items
FROM furbooks_evolve.revenue_recognitions rr
JOIN furbooks_evolve.invoiceable_groups ig ON rr.invoiceable_group_id = ig.id
WHERE ig.customer_identifier = '{customer_identifier}'
  AND rr.state IN ('PROCESSED', 'FUTURE') AND rr.deleted_at IS NULL
GROUP BY 1 ORDER BY 1 DESC
```

### C. Outstanding Dues
```sql
SELECT o.type, o.total_amount, o.from_date, o.to_date, o.state,
    DATEDIFF('day', o.created_at, CURRENT_DATE) AS days_outstanding
FROM furbooks_evolve.outstandings o
WHERE o.customer_identifier = '{customer_identifier}' AND o.state = 'TO_BE_SETTLED'
ORDER BY days_outstanding DESC
```

### D. Returns & Swaps (SMS)
```sql
SELECT r.display_id, r.state, r.created_at,
    json_extract_path_text(r.user_details, 'displayId') AS customer_id
FROM order_management_systems_evolve.returns r
WHERE json_extract_path_text(r.user_details, 'displayId') = '{customer_identifier}'
ORDER BY r.created_at DESC
```

### E. Refunds
```sql
SELECT r.id, r.state, r.vertical,
    json_extract_path_text(r.monetary_components, 'taxableAmount')::FLOAT AS amount,
    r.completed_at
FROM furbooks_evolve.refunds r
WHERE r.customer_identifier = '{customer_identifier}'
ORDER BY r.created_at DESC
```

## Step 3: Present Summary

Format the output as:
```
## Customer: {name} ({customer_identifier})
- **City**: {city} | **Contact**: {phone} | **Email**: {email}
- **Active Items**: {count} items, {total monthly rent}/month
- **Lifetime Revenue**: ₹{total}
- **Outstanding Dues**: ₹{total} ({count} items, oldest {days} days)
- **Returns**: {count} ({completed}/{cancelled})
- **Refunds**: ₹{total} ({count} refunds)

### Timeline (most recent first)
[Chronological list of key events]
```
