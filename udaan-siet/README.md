# Udaan SIET – Youth Skill Development and Internship Finder
VTU Community/Societal Project. Monorepo, built in stages (see BUILD ORDER).

## Status
- [x] Step 1 Architecture + folder structure (docs/ARCHITECTURE.md)
- [x] Step 2 Database schema, ER diagram, seed (prisma/)
- [x] Step 3 API + ingestion layer (starter: /api/opportunities, adapters, sync job)
- [x] Step 4 Home page starter (apps/web/app/page.tsx)
- [ ] Steps 5-8: remaining pages, portals, i18n/PWA/security, tests, report notes

## Setup
```
cp .env.example .env        # add Supabase/Neon DATABASE_URL
npm install
npx prisma migrate dev --name init
npx prisma db seed
npm run dev                  # http://localhost:3000
npm run sync                 # run sample ingestion job
```
Deploy: Vercel (apps/web) + Supabase (Postgres + PostGIS: `create extension postgis; create extension pg_trgm;`).
Demo credentials: youth@udaan.test / org@udaan.test / admin@udaan.test (password: Demo@12345, created by seed).
