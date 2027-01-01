# Architecture
```
udaan-siet/
├─ apps/web/            Next.js 14 App Router (UI + REST API routes)
│  ├─ app/              pages; app/api/* REST endpoints
│  └─ lib/              db, scam detector, rate limit
├─ services/ingestion/  adapters (NCS, NAPS, PMKVY, AICTE, data.gov.in, SWAYAM, state missions), normalizer, run.ts
├─ prisma/              schema, migrations, seed
├─ docs/                ER diagram, PostGIS SQL, report notes
└─ .github/workflows/   CI
```
Flow: Adapters -> Normalizer (unified schema + dedupe hash + scam flagging) -> PostgreSQL -> REST API -> Next.js UI.
Only official APIs, open data, or CSV import are used. No scraping of commercial job sites. Fallback: seeded data marked isSample=true.
