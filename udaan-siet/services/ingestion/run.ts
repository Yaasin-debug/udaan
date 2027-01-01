import { PrismaClient } from "@prisma/client";
import { createHash } from "crypto";
import { dataGovIn } from "./adapters/dataGovIn";
import { scamScore } from "../../apps/web/lib/scam";
const db = new PrismaClient();
const SAMPLE = [{ externalId: "s1", title: "Sample: Electrician Apprenticeship", description: "Sample data", type: "APPRENTICESHIP", mode: "OFFLINE", stateName: "Karnataka", sourceUrl: "https://apprenticeshipindia.gov.in" }];
async function main() {
  for (const a of [dataGovIn]) {
    const src = await db.dataSource.upsert({ where: { name: a.name }, update: {}, create: { name: a.name, url: a.url, license: a.license } });
    let rows = SAMPLE, sample = true, status: any = "FALLBACK_SAMPLE";
    try { rows = (await a.fetch()) as any; sample = false; status = "OK"; } catch (e) { console.warn(a.name, "->", (e as Error).message); }
    let inserted = 0;
    for (const r of rows) {
      const hash = createHash("sha256").update((r.title + (r.stateName ?? "")).toLowerCase()).digest("hex");
      const s = scamScore(r.title + " " + r.description);
      const state = r.stateName ? await db.state.findUnique({ where: { name: r.stateName } }) : null;
      await db.opportunity.upsert({ where: { dedupeHash: hash }, update: { lastVerifiedAt: new Date() },
        create: { title: r.title, description: r.description, type: r.type as any, mode: r.mode as any, stateId: state?.id, sourceId: src.id, sourceUrl: r.sourceUrl, externalId: r.externalId, isSample: sample, feeFlag: s.feeFlag, scamRisk: s.score, dedupeHash: hash, lastVerifiedAt: new Date() } });
      inserted++;
    }
    await db.dataSource.update({ where: { id: src.id }, data: { lastSyncedAt: new Date(), status } });
    await db.syncLog.create({ data: { sourceId: src.id, inserted, status } });
  }
}
main().finally(() => db.$disconnect());
