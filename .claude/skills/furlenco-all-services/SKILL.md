# Furlenco All Services

Use this skill when the user asks about:
- What a service does ("what is mozart?", "what does lms do?")
- Which service owns a domain ("which service handles payments?", "who manages logistics?")
- How two services relate ("how does sms talk to furbooks?")
- What language/stack a service uses
- Where to find a repo on GitHub
- An overview of Furlenco's service landscape

**Trigger phrases**: "what service", "which repo", "furlenco services", "service map", "all services", "what is [service name]", "which service handles", "where is [domain] code"

---

## Index

Full catalog is at: `/Users/furlenco/Documents/codes/.claude/furlenco-services-index.md`

Always read this file before answering. It contains:
- All Kieraya org repos with descriptions, languages, and branch names
- Integration map showing how services connect
- Legacy/deprecated service list
- User's personal repos (shyamu-furlenco)

---

## Quick Reference (memorized)

### The core lifecycle chain
```
sms (subscription state) → furbooks (billing) → gringotts-evolved (payments) → refunds
sms → lms → garuda (logistics: delivery/pickup)
sms → wmsl → wms-core (warehouse)
sms → flash (customer communications)
```

### By domain

| Domain | Service | Lang |
|---|---|---|
| Subscription lifecycle | sms | Java |
| Billing & accounting | furbooks | Java |
| Checkout orchestration | mozart | Go |
| Logistics / delivery | garuda, lms | Java |
| Warehouse | wms-core, wmsl | Java |
| Payments | gringotts-evolved | JS |
| Refunds | refunds | Java |
| Risk | delphi | Java |
| Search / catalog | accio, go-plutus, godX | Go/Java |
| Customer frontend | janus, panem | TypeScript/JS |
| Admin / CMS | gandalf, evolve-chakra | JS |
| Mobile (Android) | agora | Kotlin |
| Mobile (iOS) | Gotham | Swift |
| Communications | flash | Ruby |
| Layout service | legos | Go |
| CLM | orbit | TypeScript |
| AI / reconciliation | accountant, ai-skills | Python |
| Config / infra | furlenco-app-config-master | — |

### GitHub org
All production services: **Kieraya** (https://github.com/Kieraya)
User's personal/data repos: **shyamu-furlenco** (https://github.com/shyamu-furlenco)

---

## How to Answer

1. Read `furlenco-services-index.md` for the current catalog
2. Answer with: what the service does, its language, its GitHub link, and how it connects to other services if relevant
3. For "which service handles X" questions — use the integration map in the index
4. For "how do two services connect" — check if there's a direct Kafka event flow (SMS → Furbooks pattern) or a synchronous REST call (SMS → LMS)
