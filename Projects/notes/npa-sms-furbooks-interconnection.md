# NPA: How SMS and Furbooks Are Interconnected

> This is a read-only analysis. No code changes proposed.

---

## What is NPA in This Domain?

**NPA (Non-Performing Asset)** refers to rental products that have been in the `RENEWAL_OVERDUE` state for too long — i.e., the customer hasn't renewed or returned the product beyond a configurable threshold (default: 2 months in SMS, N cycles in Furbooks).

The core insight: instead of treating all overdue products the same, the system **differentiates them by time elapsed** since they went overdue:

- **ACCRUAL** (first N months/cycles): Full accounting treatment — invoices, revenue recognition, outstandings.
- **PROVISIONAL** (beyond N): Tracking-only cycles — no invoices, no revenue recognition, no double-entry journal entries. Just stored as pending unbilled amounts.

---

## The Interconnection: Where SMS Talks to Furbooks

There is a **single integration point** between SMS and Furbooks for NPA:

```
SMS: ItemStateTransitionProcessor / AttachmentStateTransitionProcessor
         ↓  (NOTIFY_FURBOOKS_OF_RENEWAL_OVERDUE side effect)
Furbooks: POST /api/v1/events   ← FurbooksRenewalOverdueEventRequest
         ↓
RenewalOverdueEventHandler
         ├─→ InvoiceCycleType.ACCRUAL  → full invoice + revenue recognition flow
         └─→ InvoiceCycleType.PROVISIONAL → ProvisionalInvoiceCycleEntity (no invoice, no RR)
```

**The key payload field is `InvoiceCycleType`** — SMS decides whether to tell Furbooks to create an ACCRUAL or PROVISIONAL cycle, and Furbooks acts accordingly.

---

## How SMS Decides ACCRUAL vs PROVISIONAL

`NpaService.determineInvoiceCycleType(RenewableEntity)` in SMS:

```
Priority 1: manually_marked_as_npa == true  →  PROVISIONAL
Priority 2: monthsSinceRenewalOverdue > threshold  →  PROVISIONAL
Default: ACCRUAL
```

`monthsSinceRenewalOverdue` is a calculated field (JPA `@PrePersist`/`@PreUpdate` listener):
```java
ChronoUnit.MONTHS.between(tenureEndDate, renewalOverdueCycleEndDate)
```
Auto-recalculated on every entity save. When a product renews, dates reset and this goes back to 0.

Configuration in SMS:
```properties
npa.enabled=${NPA_ENABLED:true}
npa.threshold_in_months=${NPA_THRESHOLD_IN_MONTHS:2}
```

---

## SMS NPA: Full Flow

```
Product Active (ACTIVE/ACTIVATED)
  ↓ tenure_end_date passes
RenewalOverdueEvent triggered
  ↓ RenewalOverdueEventHandler
State: RENEWAL_OVERDUE
  ↓ JPA @PreUpdate listener
monthsSinceRenewalOverdue = MONTHS.between(tenureEndDate, roEndDate)
currently_npa = manually_marked_as_npa OR (months > threshold)
  ↓ side effect: NOTIFY_FURBOOKS_OF_RENEWAL_OVERDUE
FurbooksRenewalOverdueEventRequest sent with InvoiceCycleType
```

Every subsequent renewal overdue cycle (self-loop on RENEWAL_OVERDUE → RENEWAL_OVERDUE) re-sends the notification, and by that time `monthsSinceRenewalOverdue` has grown, so the `NpaService` may now return PROVISIONAL.

### Manual NPA Marking

Operators can explicitly force PROVISIONAL via:
- `POST /api/v1/products/mark-npa` (NpaMarkingsController in SMS)
- Sets `manually_marked_as_npa = true` on Items, Attachments, Plans
- Audited in `sms.npa_markings` table (entity type, reason, performed by, timestamp)
- Self-loop state transition triggered to sync read models

### SMS Database Changes (Migrations)

| Migration | What |
|-----------|------|
| `V20251211190000` | Adds `months_since_npa` to items, composite_items, bundles, plans, attachments |
| `V20260108164814` | Adds `marked_as_npa` + creates `npa_markings` audit table |
| `V20260108173210` | Adds `marked_as_npa` to plans |
| `V20260217120000` | Renames → `manually_marked_as_npa` |
| `V20260217130000` | Renames + adds `currently_npa BOOLEAN` to all 5 entity tables |

### NPA Propagation in SMS Entity Hierarchy

```
Item / Attachment / Plan  →  currently_npa
         ↓ (propagated up)
CompositeItem.currently_npa = item NPA OR any attachment NPA
         ↓ (propagated up)
Bundle.currently_npa = any child item NPA OR any child composite item NPA
```

This is all done in `RenewableEntityListener` (@EntityListeners JPA).

### Documentation in SMS

- `sms/docs/NPA_IMPLEMENTATION.md` — architecture, config, testing, migration strategy
- `sms/docs/NPA_ENTITYLISTENER_IMPLEMENTATION.md` — JPA listener implementation details

---

## Furbooks NPA: Full Flow

When Furbooks receives `FurbooksRenewalOverdueEventRequest`:

```
RenewalOverdueEventHandler in Furbooks
  ├─→ ACCRUAL entities → InvoiceSchedule → InvoiceCycle → InvoiceEntity → RevenueRecognitionSchedule
  │                       (existing full accounting flow)
  └─→ PROVISIONAL entities → ProvisionalInvoiceCycleEntity
                              state: CREATED
                              No invoice, no revenue recognition, no journal entries
                              Feature-flagged: npa.provisional-cycles.enabled
```

### ProvisionalInvoiceCycleEntity

Tracks:
- `original_amount` — never changes (set at creation)
- `waived_amount` — incremented on waivers
- `paid_amount` — incremented on payment
- `original_monetary_components` — immutable snapshot (GST breakdown at creation)
- `current_monetary_components` — changes with waivers
- `state` — CREATED → PARTIALLY_WAIVED → WAIVED/PAID → CONVERTED/INVALIDATED

### Waiver Flow (Admin Action in Furbooks)

```
POST /api/v1/provisional-invoice-cycle-waivers
  ↓ ProvisionalInvoiceCycleWaiverIssuedEventHandler
Update waived_amount + current_monetary_components
Update state: PARTIALLY_WAIVED or WAIVED (if full)
Create audit record in provisional_invoice_cycle_waivers
Publish Kafka: FURBOOKS__PROVISIONAL_CYCLE_SETTLEMENT_UPDATES
```

### Payment Settlement Flow

When a renewal payment arrives:
```
RENEWAL_PAYMENT event
  ↓
Find matching provisional cycles (by entity ID + type + date range)
  ├─→ Full payment: state = PAID → Convert to InvoiceCycleEntity → state = CONVERTED
  │                  (now enters standard invoice/revenue recognition flow)
  └─→ Non-matching cycles: state = INVALIDATED
      (superseded by new deferral schedules from the renewal)
Publish Kafka: FURBOOKS__PROVISIONAL_CYCLE_SETTLEMENT_UPDATES
```

### Outstanding Amounts (V3 API)

Provisional cycles appear as "unbilled outstanding" in pending outstanding APIs:
```
unbilled_amount = original_amount - waived_amount - paid_amount
```
Shown via `ProvisionalPendingOutstandingBreakupV3` in V3 pending outstanding breakdown.

### Furbooks Database Changes (Migrations)

| Migration | What |
|-----------|------|
| `V2025121100000001` | Creates `provisional_invoice_cycles` table |
| `V2025121100000002` | Creates `provisional_invoice_cycle_waivers` audit table |
| `V2025121100000003` | Adds `source_provisional_cycle_id` to `invoice_cycles` (for CONVERTED link) |
| `V2026010816512525` | Adds `user_id` to provisional_invoice_cycles |

### Feature Flag in Furbooks

```properties
npa.provisional-cycles.enabled=false  # default OFF
```
When disabled, PROVISIONAL entities in the event are logged as warnings and ignored. ACCRUAL entities continue processing normally.

---

## Complete Cross-System NPA Diagram

```
┌───────────────────────────────────────────────────────────────────────┐
│                              SMS                                       │
│                                                                        │
│  Product tenure expires                                                │
│       ↓                                                                │
│  RenewalOverdueEvent → State: RENEWAL_OVERDUE                         │
│       ↓ JPA @PreUpdate                                                 │
│  monthsSinceRenewalOverdue = MONTHS.between(tenureEnd, roEnd)         │
│  currently_npa = manuallyMarked OR (months > threshold)               │
│       ↓                                                                │
│  NpaService.determineInvoiceCycleType()                               │
│    → ACCRUAL (months ≤ 2) or PROVISIONAL (months > 2 or manual)      │
│       ↓                                                                │
│  [Side Effect: NOTIFY_FURBOOKS_OF_RENEWAL_OVERDUE]                    │
│  FurbooksRenewalOverdueEventRequest {                                  │
│    eventName: RENEWAL_OVERDUE,                                         │
│    data.invoiceCycleType: ACCRUAL | PROVISIONAL     ─────────────┐    │
│  }                                                                │    │
└───────────────────────────────────────────────────────────────────┼───┘
                                                                    │
                          HTTP (Feign)                              │
                                                                    ▼
┌───────────────────────────────────────────────────────────────────────┐
│                           FURBOOKS                                     │
│                                                                        │
│  RenewalOverdueEventHandler receives request                          │
│       ├─→ [ACCRUAL entities]                                          │
│       │      InvoiceSchedule → InvoiceCycle → Invoice (PDF)          │
│       │      RevenueRecognitionSchedule → Journal Entries             │
│       │      OutstandingEntity (billed)                               │
│       │                                                               │
│       └─→ [PROVISIONAL entities]  (npa.provisional-cycles.enabled)   │
│              ProvisionalInvoiceCycle { state: CREATED }               │
│              No invoice. No revenue recognition. No journal entries.  │
│              Unbilled outstanding tracked numerically.                │
│                                                                        │
│  Admin issues waiver                                                   │
│  POST /api/v1/provisional-invoice-cycle-waivers                       │
│       → waived_amount++, state: PARTIALLY_WAIVED or WAIVED            │
│       → Kafka: FURBOOKS__PROVISIONAL_CYCLE_SETTLEMENT_UPDATES         │
│                                                                        │
│  Customer makes renewal payment                                        │
│  RENEWAL_PAYMENT event                                                 │
│       → Matching provisional cycles: state PAID → CONVERTED           │
│         (now generates invoice + revenue recognition as normal)        │
│       → Non-matching cycles: state INVALIDATED                        │
│       → Kafka: FURBOOKS__PROVISIONAL_CYCLE_SETTLEMENT_UPDATES         │
└───────────────────────────────────────────────────────────────────────┘
```

---

## Key Files

| File | System | Purpose |
|------|--------|---------|
| `sms/core/.../services/NpaService.java` | SMS | Determines ACCRUAL vs PROVISIONAL |
| `sms/core/.../entities/Item.java` | SMS | Implements NpaMarkable, RenewableEntity |
| `sms/core/.../interfaces/NpaMarkable.java` | SMS | Interface for manually markable entities |
| `sms/core/.../interfaces/RenewableEntity.java` | SMS | Interface with monthsSinceRenewalOverdue calc |
| `sms/core/.../listeners/RenewableEntityListener.java` | SMS | JPA @PreUpdate auto-calculator |
| `sms/core/.../dtos/FurbooksRenewalOverdueEventRequest.java` | SMS | Payload sent to Furbooks (contains InvoiceCycleType) |
| `sms/core/.../processors/ItemStateTransitionProcessor.java` | SMS | Calls NpaService, builds Furbooks request |
| `sms/core/.../controllers/NpaMarkingsController.java` | SMS | Manual NPA marking API |
| `sms/docs/NPA_IMPLEMENTATION.md` | SMS | Architecture doc |
| `sms/docs/NPA_ENTITYLISTENER_IMPLEMENTATION.md` | SMS | JPA listener design doc |
| `furbooks/core/.../entities/ProvisionalInvoiceCycleEntity.java` | Furbooks | Provisional cycle record |
| `furbooks/core/.../entities/ProvisionalInvoiceCycleWaiverEntity.java` | Furbooks | Waiver audit record |
| `furbooks/core/.../enums/InvoiceCycleType.java` | Furbooks | ACCRUAL \| PROVISIONAL |
| `furbooks/core/.../enums/ProvisionalCycleState.java` | Furbooks | State machine |
| `furbooks/core/.../services/ProvisionalInvoiceCycleService.java` | Furbooks | Cycle creation, settlement, unbilled calc |
| `furbooks/core/.../event_handlers/RenewalOverdueEventHandler.java` | Furbooks | Entry point for NPA in Furbooks |
| `furbooks/core/.../event_handlers/ProvisionalInvoiceCycleWaiverIssuedEventHandler.java` | Furbooks | Waiver application |
| `furbooks/core/.../kafka/ProvisionalCycleSettlementKafkaProducer.java` | Furbooks | Publishes settlement events |

---

## Important Notes

1. **Feature Flags are independent**: SMS `npa.enabled` and Furbooks `npa.provisional-cycles.enabled` are separate. Both must be enabled for end-to-end NPA to work.

2. **NPA in SMS is on `main`**; NPA in Furbooks is on `feature/npa` branch (not yet merged as of exploration time).

3. **No Kafka between SMS and Furbooks for NPA** — the integration is a synchronous HTTP call (Feign client).

4. **Furbooks does not call back to SMS** for NPA — it's a one-way notification from SMS to Furbooks.

5. **Conversion on payment**: When a customer finally pays while in PROVISIONAL state, Furbooks converts the provisional cycle to a real InvoiceCycle and runs the full revenue recognition flow retroactively.
