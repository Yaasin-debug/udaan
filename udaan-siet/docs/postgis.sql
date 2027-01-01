CREATE EXTENSION IF NOT EXISTS postgis; CREATE EXTENSION IF NOT EXISTS pg_trgm;
ALTER TABLE "Opportunity" ADD COLUMN IF NOT EXISTS geo geography(Point,4326);
CREATE INDEX IF NOT EXISTS opp_geo_idx ON "Opportunity" USING GIST(geo);
CREATE INDEX IF NOT EXISTS opp_fts_idx ON "Opportunity" USING GIN (to_tsvector('simple', title||' '||description));
CREATE INDEX IF NOT EXISTS opp_trgm_idx ON "Opportunity" USING GIN (title gin_trgm_ops);
-- Row-level security example
ALTER TABLE "Application" ENABLE ROW LEVEL SECURITY;
